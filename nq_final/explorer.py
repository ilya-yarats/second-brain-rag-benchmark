"""Build or byte-check the portable Russian case report from frozen decisions."""
import argparse
import base64
import hashlib
import json
from collections import Counter
from pathlib import Path

from nq_200 import load, norm, require
from nq_200.score import location
from nq_generation.cohort import revision
from nq_pilot import digest

from . import ARMS, METHODS, OUT, SEARCH
from .cohort import QUOTAS

TEMPLATE = Path(__file__).with_name("explorer_template.html")
FIELDS = ("answer", "pid", "source", "status", "full", "verdict", "hit", "delivered",
          "exact", "accepted", "benefit", "harm", "unclear")
CHECKED = {"check", "combined"}


def article(record):
    """Only a numeric revision ID may enter a link, never the input URL."""
    oldid = revision(record["url"])
    require(oldid and oldid.isascii(), "Invalid Wikipedia revision")
    return dict(title=record["title"], oldid=oldid)


def decision(row, ref, docs):
    """Keep blocked proposals inspectable, without giving them delivery credit."""
    item = {key: row[key] for key in FIELDS}
    if row["arm"] not in CHECKED:
        item["verdict"] = None  # A shared verifier run did not gate this arm.
    pid, sent = item["pid"], item["delivered"]
    require(sent is (item["status"] == "delivered"), "Inconsistent delivery")
    require(type(item["hit"]) is bool and (not item["accepted"] or item["hit"]),
            "Inconsistent retrieval credit")
    if pid is None:
        require(not sent and item["status"] in {"unknown", "broken", "malformed"}
                and all(item[k] is None for k in ("answer", "source", "full", "verdict")),
                "Invalid unanswered case")
    else:
        require(pid in docs and item["answer"] and type(item["source"]) is int
                and 1 <= item["source"] <= 5 and item["full"] in {"S", "N", "U"},
                "Missing or invalid citation")
        if row["arm"] in CHECKED:
            status = {"S": "delivered", "N": "unsupported", "U": "ambiguous",
                      "invalid": "invalid_verdict"}
            require(item["status"] == status.get(item["verdict"]), "Inconsistent verdict")
        else:
            require(sent, "Unexpected gate on unverified proposal")
    exact = bool(sent and ref["answer"] and norm(item["answer"]) == norm(ref["answer"]))
    accepted = sent and location(docs[pid], ref)
    expected = dict(exact=exact, accepted=accepted, benefit=exact and item["full"] == "S",
                    harm=sent and item["full"] == "N", unclear=sent and item["full"] == "U")
    require(all(item[k] is v for k, v in expected.items()), "Inconsistent delivery credit")
    return item


def cases(questions, key, rows, docs, arms=ARMS):
    """Join only main decisions and the first displayed locator. Ignore raw logs."""
    require(questions.keys() == key.keys(), "Missing reference")
    positions = {}
    for pid, doc in docs.items():
        loc = doc["locators"][0]
        positions[loc["url"], loc["candidate"]] = pid
    data, chosen = {}, set()
    for k, question in sorted(questions.items()):
        ref = key[k]
        require(ref["group"] in QUOTAS and
                (ref["group"] == "answer") == bool(ref["answer"]) == bool(ref["locations"]),
                "Invalid reference group")
        source = dict(article(ref), answer=ref["answer"], locations=ref["locations"],
                      group=ref["group"], pid=None)
        if ref["locations"]:
            source["pid"] = positions.get((ref["url"], ref["locations"][0]))
            if source["pid"]:
                chosen.add(source["pid"])
        data[k] = dict(k=k, question=question, ref=source, rows={})
    for row in rows:
        if row["kind"] == "empty":
            continue
        k, arm = row["k"], row["arm"]
        require(row["kind"] == "main" and k in data and arm in arms
                and arm not in data[k]["rows"], "Duplicate or unknown result")
        item = decision(row, key[k], docs)
        data[k]["rows"][arm] = item
        if item["pid"]:
            chosen.add(item["pid"])
    passages = {}
    for pid in sorted(chosen):
        doc = docs[pid]
        loc = doc["locators"][0]
        require(digest(doc["body"])[:20] == pid and doc["title"] == loc["title"]
                and type(loc["candidate"]) is int and loc["candidate"] >= 0,
                "Displayed source drift")
        passages[pid] = dict(article(loc), body=doc["body"], candidate=loc["candidate"])
    require(all(set(x["rows"]) == set(arms) for x in data.values()), "Incomplete comparison")
    return dict(cases=list(data.values()), passages=passages, arms=arms)


def render(data):
    # Script data is raw text in HTML. Escape '<' even in seemingly inert JSON.
    raw = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"), sort_keys=True)
    template = TEMPLATE.read_text(encoding="utf8")
    script = template.split("<script>")[1].split("</script>")[0].encode()
    signature = base64.b64encode(hashlib.sha256(script).digest()).decode()
    return template.replace("__SCRIPT_HASH__", signature).replace("__DATA__", raw.replace("<", r"\u003c"))


def report():
    key = load(OUT / "key.json")
    require(Counter(x["group"] for x in key.values()) == QUOTAS, "Wrong explorer cohort")
    metrics = load(OUT / "metrics.json")
    selected = metrics["selected"]
    require(selected in METHODS and selected != "bm25", "Invalid selected alternative")
    data = cases(load(OUT / "queries.json"), key, load(OUT / "decisions.json"),
                 load(SEARCH / "final-evidence.json"))
    for arm in ARMS:
        panel = [case["rows"][arm] for case in data["cases"]]
        stats = metrics["arms"][arm]["main"]
        expected = dict(delivered=stats["delivered"], harm=stats["support"]["N"],
                        unclear=stats["support"]["U"], benefit=stats["benefit"],
                        accepted=stats["accepted"])
        require(all(sum(row[k] for row in panel) == v for k, v in expected.items()),
                f"Explorer totals drift: {arm}")
    return render(dict(data, selected=selected))


def verify(path, html, write=False):
    body = html.encode("utf8")
    if write and not path.exists():
        with path.open("xb") as f:
            f.write(body)
    require(path.read_bytes() == body, f"Artifact drift: {path.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Create the report only if missing")
    args = parser.parse_args()
    path = OUT / "explorer.ru.html"
    verify(path, report(), args.write)
    print(f"{path.name}: {sum(QUOTAS.values())} questions × {len(ARMS)} arms verified")
