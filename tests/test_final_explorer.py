import base64
import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from nq_200 import load
from nq_200.score import location
from nq_final import DEV
from nq_final.explorer import article, cases, render, verify


class Explorer(unittest.TestCase):
    """Exercise the report on the real BM25 and gated runs from study 4."""

    @classmethod
    def setUpClass(cls):
        cls.questions, cls.key, cls.docs, results, parsed, ranks = [
            load(DEV / (name + ".json")) for name in
            ("queries", "key", "passages", "outcomes", "parsed-7b", "ranking")]
        for ref in cls.key.values():
            ref["group"] = "answer" if ref["answer"] else "null"
        cls.arms = ("baseline", "check")
        cls.rows = []
        for r in results:
            if r["kind"] != "main" or r["model"] != "7b" or r["arm"] not in ("base", "check"):
                continue
            k = r["k"]
            proposal = parsed["main/base/" + k]
            cls.rows.append(dict(r, arm="baseline" if r["arm"] == "base" else "check",
                                 answer=proposal["answer"], pid=proposal["pid"],
                                 source=proposal["source"],
                                 hit=any(location(cls.docs[p], cls.key[k]) for p in ranks[k])))
        cls.data = cases(cls.questions, cls.key, cls.rows, cls.docs, cls.arms)

    def test_frozen_outcomes_and_citations(self):
        self.assertEqual(len(self.data["cases"]), 200)
        for arm, expected in (("baseline", (117, 9, 31, 40, 74)), ("check", (93, 4, 24, 34, 65))):
            rows = [x["rows"][arm] for x in self.data["cases"]]
            fields = ("delivered", "harm", "unclear", "benefit", "accepted")
            self.assertEqual(tuple(sum(r[f] for r in rows) for f in fields), expected)
        prevented = 0
        for x in self.data["cases"]:
            a, b = (x["rows"][arm] for arm in self.arms)
            self.assertIsNone(a["verdict"])
            if a["harm"] and not b["harm"]:
                prevented += 1
                self.assertFalse(b["delivered"] or b["accepted"] or b["exact"])
                self.assertEqual(b["full"], "N")
                self.assertEqual((a["answer"], a["pid"]), (b["answer"], b["pid"]))
            if a["pid"]:
                source = self.data["passages"][a["pid"]]
                original = self.docs[a["pid"]]
                self.assertEqual(source["body"], original["body"])
                self.assertEqual(source["candidate"], original["locators"][0]["candidate"])
        self.assertEqual(prevented, 5)

    def test_controls_order_duplicates_and_omissions(self):
        with_controls = [dict(kind="empty")] + self.rows[::-1]
        result = cases(self.questions, self.key, with_controls, self.docs, self.arms)
        self.assertEqual(render(result), render(self.data))
        for rows in (self.rows[:-1], self.rows + self.rows[:1]):
            with self.assertRaises(ValueError):
                cases(self.questions, self.key, rows, self.docs, self.arms)
        bad = next(r for r in self.rows if r["accepted"])
        with self.assertRaisesRegex(ValueError, "delivery credit"):
            cases(self.questions, self.key, [dict(bad, accepted=False)], self.docs, self.arms)

    def test_untrusted_text_is_inert_and_script_is_pinned(self):
        payload = '</sCrIpT><img src=x onerror="alert(1)"> & __DATA__'
        page = render(dict(self.data, text=payload))
        raw = page.split('id="data">')[1].split("</script>")[0]
        self.assertNotIn("<", raw)
        self.assertEqual(json.loads(raw)["text"], payload)
        script = page.split("<script>")[1].split("</script>")[0]
        signature = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.assertIn("script-src 'sha256-" + signature + "'", page)
        for unsafe in ("innerHTML", "document.write", "eval(", "fetch(", "<script src"):
            self.assertNotIn(unsafe, page)

    def test_revision_links_and_missing_only_write(self):
        base = "https://en.wikipedia.org/w/index.php?oldid="
        for url in ("javascript:alert(1)", base + "1X", base + "1&oldid=2",
                    base.replace(".org", ".org.evil.invalid") + "3"):
            with self.assertRaisesRegex(ValueError, "revision"):
                article(dict(url=url, title=""))
        self.assertEqual(article(dict(url=base+"73", title="A")), dict(title="A", oldid="73"))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.html"
            body = render(self.data)
            with self.assertRaises(FileNotFoundError):
                verify(path, body)
            verify(path, body, True)
            verify(path, body)
            with self.assertRaisesRegex(ValueError, "drift"):
                verify(path, body.replace("\n", "\r\n"), True)
            self.assertEqual(path.read_bytes(), body.encode("utf8"))
