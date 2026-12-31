"""Exercise quote boundaries and run integrity without a model or saved runs."""
import json
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from nq_200 import fingerprint
from nq_generation.prompts import prompt
from nq_quote import audit, infer, protocol, replay


class Decisions(unittest.TestCase):
    def test_answer_and_abstention(self):
        for arm in ("base", "ask"):
            obj = dict(answer=" 90 min ", source=3)
            quote = " 90 min. " if arm == "ask" else None
            if quote is not None:
                obj["quote"] = quote
            raw = json.dumps(obj)
            self.assertEqual(protocol.proposal(raw, arm, {1, 3}), ("answer", "90 min", 3, quote))
            for visible in (set(), {1, 2, 4, 5}):
                self.assertEqual(protocol.proposal(raw, arm, visible), ("broken", None, None, None))
            abstain = json.dumps(dict.fromkeys(obj))
            self.assertEqual(protocol.proposal(abstain, arm, set()), ("unknown", None, None, None))

    def test_no_repairs_or_partial_nulls(self):
        obj = dict(answer="x", source=1, quote="x")
        invalid = ["null", "[]", "UNKNOWN", json.dumps(obj) + " extra",
                   '{"answer":"x","source":1,"quote":"x","quote":"y"}',
                   '{"answer":"x","source":1}', '{"answer":null,"source":null}']
        for field, values in (("source", (True, 1.0, "1")), ("answer", ("UNKNOWN", "", 1)),
                              ("quote", ("", " \t", 1, [], "\ud800")), ("extra", (None,))):
            invalid.extend(json.dumps({**obj, field: v}) for v in values)
        for mask in range(1, 7):
            invalid.append(json.dumps({k: None if mask & (1 << i) else v
                                       for i, (k, v) in enumerate(obj.items())}))
        malformed = ("malformed", None, None, None)
        for raw in invalid:
            self.assertEqual(protocol.proposal(raw, "ask", {1}), malformed, raw)
        self.assertEqual(protocol.proposal(json.dumps(obj), "base", {1})[0], "malformed")

    def test_codepoint_offsets_first_exact_occurrence(self):
        quote = " “Café”  90\u00a0min. "
        body = "🙂漢" + quote + quote
        self.assertEqual(protocol.match(quote, body), [2, 2 + len(quote)])
        for changed in (None, quote.lower(), quote.replace("é", "e\u0301"),
                        quote.replace("”", '"'), quote.replace("  ", " "),
                        quote.replace("\u00a0", " "), quote.replace(".", "!")):
            self.assertIsNone(protocol.match(changed, body))


class Requests(unittest.TestCase):
    def test_blind_paired_panels_and_controls(self):
        questions = {f"k{i}": f"Question {i}?" for i in range(200)}
        docs = {str(i): dict(title="Page", body=f"Section {i}",
                             locators=[dict(title="Page", url="hidden-url", candidate=i)])
                for i in range(1, 6)}
        ranks = {k: list(docs) for k in questions}
        key = {k: dict(group="clear", url="hidden-url", locations=[2], answer="hidden-answer")
               for k in questions}
        full = list(enumerate(docs, 1))
        panels = dict(main=full, intact=full, empty=[], remove=full[:1] + full[2:])
        for model, policy in (("3b", "explicit"), ("7b", "original")):
            with patch.object(protocol, "inputs", return_value=(questions, ranks, docs)), \
                 patch.object(protocol, "load", return_value=key):
                jobs, index = protocol.generation(model)
            counts = Counter(name.rsplit("/", 1)[0] for name in index)
            self.assertEqual(counts, {kind + "/" + arm: 200 if kind == "main" else 20
                                      for kind in panels for arm in ("base", "ask")})
            for name, row in index.items():
                kind, arm, k = name.split("/")
                panel = panels[kind]
                self.assertEqual(row["visible"], panel)
                base = prompt(questions[k], docs, panel, "json", policy, kind != "main")
                msg = jobs[row["uid"]]
                self.assertEqual(msg[1:], base[1:])
                if arm == "base":
                    self.assertEqual(msg, base)
                else:
                    self.assertIn('"quote"', msg[0]["content"])
                    self.assertIn("all three fields as null", msg[0]["content"])
            with patch.object(protocol, "inputs", return_value=(questions, ranks, docs)), \
                 patch.object(protocol, "load", side_effect=AssertionError("Key access")), \
                 patch.object(protocol, "freeze") as save, patch("builtins.print"):
                protocol.preparation("gen" + model[0], jobs, index, False)
            packet = save.call_args.args[1]
            self.assertEqual(set(packet), {"lock", "warm", "jobs"})
            self.assertEqual(packet["jobs"], jobs)
            self.assertNotIn("hidden-", json.dumps(packet))
            self.assertNotIn("main/base/", json.dumps(packet))

    def test_cross_reader_and_blind_audit(self):
        q = {"k": "How long?"}
        docs = {"p": dict(title="Duration", body="A: 90  min. B: 5 min."),
                "other": dict(title="Other", body="90 days.")}
        answer = dict(answer="90 min", source=3)
        proposals = {"main/base/k": answer, "main/ask/k": dict(answer, quote="90  min."),
                     "intact/ask/k": dict(answer, quote="90 min."),
                     "remove/ask/k": dict(answer, quote="90 days."),
                     "empty/ask/k": dict.fromkeys(("answer", "source", "quote"))}
        visible = [(1, "other"), (3, "p")]
        index = {k: dict(uid=str(i), visible=[] if k.startswith("empty") else visible)
                 for i, k in enumerate(proposals)}
        output = {index[k]["uid"]: dict(raw=json.dumps(obj)) for k, obj in proposals.items()}
        for model, reader, judge in (("3b", "reader3", "g3-7b"), ("7b", "g3-7b", "reader3")):
            self.assertEqual(protocol.MODELS["gen" + model[0]], reader)
            self.assertEqual(protocol.MODELS["verify" + model[0]], judge)
            with patch.object(protocol, "inputs", return_value=(q, {}, docs)), \
                 patch.object(protocol, "load", side_effect=AssertionError("Key access")):
                jobs, links, parsed = protocol.verification(model, index, output)
            self.assertEqual(set(links), {"main/base/k", "main/ask/k"})
            self.assertEqual(len(jobs), 2)
            for name, evidence in (("main/base/k", docs["p"]["body"]), ("main/ask/k", "90  min.")):
                self.assertEqual(json.loads(jobs[links[name]][1]["content"]),
                                 dict(question=q["k"], proposed_answer="90 min",
                                      article="Duration", paragraph=evidence))
            self.assertEqual(parsed["main/ask/k"]["offsets"], [3, 11])
            self.assertTrue(parsed["intact/ask/k"]["whitespace_only"])
            self.assertFalse(parsed["remove/ask/k"]["whitespace_only"])
            cards, mapping = audit.cards_for(parsed, q, docs)
            self.assertEqual(len(cards), 2)
            self.assertNotIn("empty/ask/k", mapping)
            for name in ("intact/ask/k", "remove/ask/k", "main/base/k"):
                self.assertEqual(mapping[name], {"paragraph": mapping["main/ask/k"]["paragraph"]})
            for scope, evidence in (("paragraph", docs["p"]["body"]), ("excerpt", "90  min.")):
                expected = dict(question=q["k"], answer="90 min", article="Duration",
                                evidence=evidence)
                self.assertEqual(cards[mapping["main/ask/k"][scope]], expected)
            parsed["main/ask/k"]["offsets"] = [0, 8]
            with self.assertRaisesRegex(ValueError, "Quote locator mismatch"):
                audit.cards_for(parsed, q, docs)

    def test_whole_body_quote_uses_one_blind_card(self):
        q = {"k": "How long?"}
        docs = {"p": dict(title="Duration", body="90 min.")}
        row = dict(status="answer", pid="p", answer="90 min", offsets=[0, 7], quote="90 min.")
        cards, mapping = audit.cards_for({"main/ask/k": row}, q, docs)
        code, = cards
        self.assertEqual(mapping["main/ask/k"], {"paragraph": code, "excerpt": code})


class Integrity(unittest.TestCase):
    def test_resume_only_complete_matching_batches(self):
        cfg = dict(stage="gen3")
        batches = [[dict(uid="a", hash="A")], [dict(uid="b", hash="B")]]
        block = dict(results={"a": dict(rendered="A")})
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "resume.jsonl"
            self.assertEqual(infer.restore(path, cfg, batches), [])
            header = path.read_text()
            self.assertEqual(json.loads(header), cfg)
            whole = header + json.dumps(block) + "\n"
            path.write_text(whole)
            self.assertEqual(infer.restore(path, cfg, batches), [block])
            for raw, error in ((whole.rstrip(), "Torn"), ("{}\n", "Different"),
                               (whole * 2, "Different"),
                               (whole.replace('"A"', '"X"'), "Changed batch"),
                               (header + '{"results":{}}\n', "Changed batch"),
                               (whole + json.dumps(block) + "\n", "Changed batch")):
                path.write_text(raw)
                with self.assertRaisesRegex(ValueError, error):
                    infer.restore(path, cfg, batches)
                self.assertEqual(path.read_text(), raw)

    def test_complete_stage_rejects_drift(self):
        packet = {"a": "first", "b": "second"}
        index = {"view1": "a", "view2": "b"}
        lock = dict(model="reader3", limit=128, batch=6, inputs=fingerprint(packet),
                    mapping=fingerprint(index), calls=2, assignments=2)
        config = dict(stage="gen3", lock=lock, seed=0, decoding="greedy",
                      weights=list(replay.models.REVISIONS["reader3"]),
                      rendered=fingerprint([("a", "A"), ("b", "B")]))
        a = dict(prompt_n=1, ms=1, raw="x", ids=[7], stop="stop", rendered="A")
        b = dict(a, rendered="B")

        def block(**rows):
            return dict(results=rows, elapsed_ms=2, peak_bytes=3)

        def check(blocks, cfg=config):
            with patch.object(replay, "read_run", return_value=(cfg, blocks, False)), \
                 patch.object(replay, "freeze"):
                return replay.verify_stage("gen3", packet, index)

        good = [block(a=a, b=b)]
        self.assertEqual(check(good), {"a": a, "b": b})
        with self.assertRaisesRegex(ValueError, "configuration drift"):
            check(good, dict(config, seed=1))
        for blocks, error in (([block(a=a)], "Incomplete stage"),
                              (good + [block(b=b)], "duplicate result"),
                              ([block(a=a, c=b)], "Unknown"),
                              ([block(a=a), block(b=b)], "Changed batching"),
                              ([block(a=a, b=dict(b, rendered="X"))], "Changed template"),
                              ([block(a=a, b=dict(b, stop="length"))], "Bad output"),
                              ([block(a=a, b=dict(b, ids=[True]))], "Bad output")):
            with self.assertRaisesRegex(ValueError, error):
                check(blocks)
