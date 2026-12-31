"""Check the strict protocol, hidden-label boundary, controls and replay."""
from copy import deepcopy
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from nq_200 import load, fingerprint
from nq_200.run import proposal
from nq_200.score import location
from nq_generation import OLD, OUT
from nq_generation.audit import inspection, observations
from nq_generation.compare import compare
from nq_generation.design import inputs, requests, main_panels, STAGES
from nq_generation.prompts import prompt, parse
from nq_generation.score import transition, tally, evidence_rows


class Format(unittest.TestCase):
    def test_text(self):
        valid = {1, 3, 5}
        self.assertEqual(parse(" 53 B [3] ", "text", valid), ("answer", "53 B", 3))
        self.assertEqual(parse("UNKNOWN", "text", valid)[0], "unknown")
        self.assertEqual(parse(" [1] test", "text", valid)[0], "malformed")
        self.assertEqual(parse(" [1] test", "text", valid, True), ("answer", "test", 1))
        self.assertEqual(parse("test [1]", "text", valid, True), ("answer", "test", 1))
        for raw in ("", "[1]", "[3] UNKNOWN", "test [1] [1]", "a\n[3]",
                    "[3] a\rb", "a\r[3]", "UNKNOWN because [3]", "a [3] extra"):
            self.assertEqual(parse(raw, "text", valid, True)[0], "malformed", raw)
        for raw in ("a [10]", "a [2]", "[0] a", "a [01]"):
            self.assertEqual(parse(raw, "text", valid, True)[0], "broken", raw)
        self.assertEqual(parse("a [1]", "text", [])[0], "broken")
        self.assertEqual(parse("unknown", "span", [])[0], "malformed")
        self.assertEqual(parse("three", "span", []), ("answer", "three", None))

    def test_json(self):
        for raw in ('{}', "null", "[]", "UNKNOWN", '{"source":true,"answer":"a"}',
                    '{"answer":1,"source":1}', '{"answer":"a","source":1.0}',
                    '{"answer":"a","source":1,"extra":0}', '{"answer":"x","source":null}',
                    '{"source":2,"answer":null}', '{"source":1,"answer":"x","answer":"x"}',
                    '{"answer":"x","source":1} more', '{"answer":"  ","source":1}',
                    '{"answer":"UNKNOWN","source":1}', '{"answer":"\\udfff","source":1}'):
            self.assertEqual(parse(raw, "json", [1])[0], "malformed", raw)
        self.assertEqual(parse('{\n"source":null,"answer":null}', "json", [])[0], "unknown")
        self.assertEqual(parse('{"answer":"a","source":1}', "json", [])[0], "broken")
        self.assertEqual(parse('{"source":1,"answer":"🎯"}', "json", [1]), ("answer", "🎯", 1))

    def test_extra_never_scored(self):
        for raw, form, result in (("[1] x", "text", "prefix"),
                                  ("x [1]\nMore", "text", "first_line"),
                                  ('{"answer":2002,"source":1}', "json", "numeric"),
                                  ('{"answer":"x","source":1} more', "json", "object"),
                                  ('```json\n{"answer":"x","source":1}\n```', "json", "fence"),
                                  ('{"answer":true,"source":1}', "json", None)):
            self.assertEqual(inspection(raw, form, {1})[0], result)
        q, ranks, docs = inputs(OUT)
        key = load(OUT / "key.json")
        k = next(k for k in q if key[k]["answer"])
        record = dict(status="malformed", candidate=key[k]["answer"], extra="prefix",
                      pid=ranks[k][0], code="id", stop="length")
        r, = evidence_rows({OUT: {}}, {"reader/main/text-original/"+k: record},
                           {"id": dict(consensus="S")})
        self.assertTrue(r["extra_exact"])
        self.assertFalse(r["benefit"] or r["exact"] or r["harm"] or r["citation"])
        self.assertEqual(tally([r])["delivered"], 0)
        self.assertEqual(tally([r])["truncated"], 1)


class Protocol(unittest.TestCase):
    def test_inference_inputs_are_key_free(self):
        q, ranks, docs = inputs(OUT)
        packets, mapping = requests("reader")
        with patch("nq_generation.design.load", side_effect=AssertionError("key read")):
            for k, _, pairs in main_panels(q, ranks):
                self.assertEqual([p for n, p in pairs], ranks[k])
                self.assertEqual(prompt(q[k], docs, pairs), proposal(q[k], ranks[k], docs))
                for cell in ("text-original", "text-explicit", "json-original",
                             "json-explicit", "schema-original"):
                    entry = mapping[f"main/{cell}/{k}"]
                    view = packets[entry["uid"]]
                    form, policy = cell.split("-")
                    self.assertEqual(view, dict(grammar=form == "schema", messages=prompt(
                        q[k], docs, pairs, "json" if form == "schema" else form, policy)))
                    self.assertEqual(entry["displayed"], pairs)

    def test_order_and_removal(self):
        old, maps = requests("diagnostic")
        self.assertEqual((len(old), len(maps)), (470, 520))
        for k, row in load(OLD / "pairs.json").items():
            if not row["reference_rank"]:
                continue
            panels = {name: maps[f"old/{name}/{k}"]["displayed"]
                      for name in ("five", "alone", "first", "last", "span")}
            self.assertEqual(panels["five"], panels["span"])
            self.assertEqual(panels["first"][1:], panels["last"][:-1])
            self.assertEqual(panels["alone"], panels["last"][-1:])
            self.assertEqual(panels["alone"], panels["first"][:1])
        docs, refs = load(OUT/"passages.json"), load(OUT/"key.json")
        _, maps = requests("reader")
        for name, v in maps.items():
            kind, arm, k = name.split("/")
            if kind == "empty":
                self.assertFalse(v["displayed"])
            if kind == "remove":
                before = maps[f"intact/{arm}/{k}"]["displayed"]
                self.assertLess(len(v["displayed"]), len(before))
                self.assertEqual(v["displayed"], [(i, p) for i, p in before
                                                  if not location(docs[p], refs[k])])

    def test_removed_hits_and_uncited_spans(self):
        fresh = load(OUT/"key.json")
        k = next(k for k, ref in fresh.items() if ref["answer"])
        old = load(OLD/"key.json")
        j = next(k for k, ref in old.items() if ref["answer"])
        empty = dict(status="unknown", candidate=None, extra=None, pid=None, code=None, stop="stop")
        decisions = {f"reader/{kind}/text-original/{k}": empty for kind in ("empty", "remove", "intact")}
        decisions[f"diagnostic/old/span/{j}"] = dict(empty, status="answer", candidate=old[j]["answer"])
        hits = {OUT: {k: (1, "id")}, OLD: {j: (1, "id")}}
        e, r, i, span = evidence_rows(hits, decisions, {"id": dict(consensus="S")})
        self.assertEqual(tally([e, r])["hits"], 0)
        self.assertEqual(tally([e, r])["refused_confirmed"], 0)
        self.assertEqual(tally([i])["refused_confirmed"], 1)
        self.assertEqual(tally([span])["exact"], 1)
        self.assertIsNone(tally([span])["support"])
        self.assertIsNone(tally([span])["benefit"])

    def test_design_lock(self):
        locked = load(OUT/"design.json")
        for stage in STAGES:
            packets, mapping = requests(stage)
            self.assertEqual(fingerprint(packets), locked[stage]["inputs"])
            self.assertEqual(fingerprint(mapping), locked[stage]["mapping"])
        with self.assertRaisesRegex(ValueError, "Request drift"):
            observations(stage, {}, mapping)
        with self.assertRaisesRegex(ValueError, "Unpaired"):
            transition({"x": {}}, {})

    def test_timing_gate_requires_matching_output(self):
        a = load(OUT/"mac13.json")
        b = deepcopy(a)
        self.assertFalse(compare(a, b)["timing_gate"])
        for model in b["runs"].values():
            for run in model:
                run["ms"] = [x/2 for x in run["ms"]]
                run["batch_ms"] /= 2
        self.assertTrue(compare(a, b)["timing_gate"])
        b["runs"]["reader"][0]["tokens"] = "different"
        self.assertFalse(compare(a, b)["timing_gate"])


class Resume(unittest.TestCase):
    def test_resume_completed_batches_only(self):
        from nq_generation import infer
        from types import SimpleNamespace
        from unittest.mock import Mock
        modules = {name: Mock() for name in ("mlx", "mlx.core", "mlx_lm")}
        modules["mlx_lm"].load.return_value = (None, SimpleNamespace(
            encode=lambda *args, **kwargs: [1], bos_token=None))
        requests0 = {str(i): {"messages": str(i), "grammar": False} for i in range(7)}
        with tempfile.TemporaryDirectory() as tmp, \
             patch.dict("sys.modules", modules), patch.dict("os.environ", {}), \
             patch.object(infer.models, "prepare"), patch.object(infer, "version", return_value="1"), \
             patch.object(infer.assets, "render_prompt", side_effect=lambda t, m, f: m):
            root = Path(tmp)
            for name, data in (("device-input", ["a", "b"]), ("reader", requests0),
                               ("design", {"reader": {"inputs": infer.digest(requests0)}})):
                (root / f"{name}.json").write_text(json.dumps(data))
            def sample(m, t, batch):
                if len(batch) == 1 and fail:
                    raise InterruptedError()
                return dict(elapsed_ms=3, results={p["uid"]: {"rendered": p["hash"]} for p in batch})
            def run():
                with patch.object(infer, "decode", side_effect=sample) as decode:
                    infer.run(root, root, root/"result", "reader")
                    return decode.call_count
            fail = True
            with self.assertRaises(InterruptedError):
                run()
            fail = False
            self.assertEqual(run(), 2)  # warm-up and last batch
            self.assertEqual(run(), 1)  # warm-up only
            path = root / "result/reader.jsonl"
            lines = list(map(json.loads, path.read_text().splitlines()))
            lines[1]["results"].pop("0")
            path.write_text("".join(json.dumps(v)+"\n" for v in lines))
            with self.assertRaisesRegex(ValueError, "Checkpoint input"):
                run()
            path.write_bytes(path.read_bytes().rstrip(b"\n"))
            with self.assertRaisesRegex(ValueError, "Incomplete checkpoint"):
                run()
            path.write_text("{}\n")
            with self.assertRaisesRegex(ValueError, "Checkpoint configuration"):
                run()
