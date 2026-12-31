"""Build the small auditable panel from a pinned Natural Questions shard."""

import argparse
import hashlib
import html
from bisect import bisect_right
from collections import Counter
from pathlib import Path

from . import RESULTS, contains, digest, normalized, render, save

SHARD = "6566a5b9ac5dbe569f77cd7e565908a4194b538353d5dcd6243d7ea15e8e29fa"
QUOTAS = {"repeat": 10, "split": 5, "strong": 5}
COLUMNS = ["id", "question.text", "document.title", "document.url", "document.tokens",
           "annotations", "long_answer_candidates"]


def paragraphs(row):
    doc, candidates = row["document"], row["long_answer_candidates"]
    tokens = doc["tokens"]["token"]
    markup = doc["tokens"]["is_html"]
    headings = [(-1, "Lead")]
    for i, token in enumerate(tokens):
        if token == "<H2>":
            end = tokens.index("</H2>", i + 1)
            title = " ".join(t for j, t in enumerate(tokens[i + 1:end], i + 1)
                             if not markup[j])
            if title.casefold() != "contents":
                headings.append((i, title))
    starts = [i for i, _ in headings]
    passages = {}
    for k, start in enumerate(candidates["start_token"]):
        if not candidates["top_level"][k] or tokens[start] != "<P>":
            continue
        end = candidates["end_token"][k]
        text = " ".join(tokens[j] for j in range(start, end) if not markup[j])
        if not 16 <= len(text.split()) <= 110:
            continue
        section = bisect_right(starts, start) - 1
        passages[k] = dict(text=text, section=section, heading=headings[section][1],
                           tokens=[start, end], candidate=k)
    return passages


def sample(row):
    ann = row["annotations"]
    short = ann["short_answers"][0]
    votes = [a["candidate_index"] for a in ann["long_answer"]]
    if len(votes) != 5 or len(short["text"]) != 1 or votes[0] < 0:
        return
    q, answer = row["question"]["text"], short["text"][0]
    if not normalized(answer) or len(answer.split()) > 8 or contains(q, answer):
        return
    pool = paragraphs(row)
    if votes[0] not in pool:
        return
    source = pool.pop(votes[0])
    if not contains(source["text"], answer):
        return
    span = [short["start_token"][0], short["end_token"][0]]
    if not source["tokens"][0] <= span[0] < span[1] <= source["tokens"][1]:
        raise ValueError("Short span outside its original paragraph")
    alternatives = sorted(pool.values(), key=lambda p: (
        not contains(p["text"], answer), abs(p["tokens"][0] - source["tokens"][0]),
        p["candidate"]))
    adjacent = next((p for p in alternatives if abs(p["section"] - source["section"]) == 1), None)
    if not adjacent or len(alternatives) < 2:
        return
    third = next(p for p in alternatives if p != adjacent)
    panel = [source, adjacent, third]
    if len({normalized(p["text"]) for p in panel}) != 3 or any(
            contains(p["text"], q) for p in panel):
        return
    group = "strong" if votes[1:].count(votes[0]) >= 3 else "split"
    if any(contains(p["text"], answer) for p in panel[1:]):
        group = "repeat"

    doc = row["document"]
    case = dict(question=q, answer=answer, title=doc["title"], passages={})
    key = dict(id=row["id"], url=html.unescape(doc["url"]).replace("org//w/", "org/w/"),
               group=group, short_tokens=span, votes=votes, locators={})
    for p, role in zip(panel, ["original", "adjacent", "third"]):
        text = p.pop("text")
        code = digest(f"nq-v1|{row['id']}|{p['candidate']}")[:8]
        case["passages"][code] = text
        key["locators"][code] = dict(**p, role=role, sha256=digest(text))
    return case, key


def build(path):
    import pyarrow.parquet as pq

    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHARD:
            raise ValueError("Wrong Natural Questions validation shard")
    counts = Counter()
    inputs, refs = {}, {}
    titles, questions = set(), set()
    for batch in pq.ParquetFile(path).iter_batches(batch_size=8, columns=COLUMNS):
        for row in batch.to_pylist():
            pair = sample(row)
            if not pair:
                continue
            case, ref = pair
            group = ref["group"]
            title, question = normalized(case["title"]), normalized(case["question"])
            if counts[group] >= QUOTAS[group] or title in titles or question in questions:
                continue
            counts[group] += 1
            titles.add(title)
            questions.add(question)
            code = digest("case|" + row["id"])[:8]
            inputs[code], refs[code] = pair
            if counts == QUOTAS:
                if len(inputs) != sum(QUOTAS.values()):
                    raise ValueError("Duplicate case ID")
                return {"inputs.json": inputs, "references.json": refs}
    raise ValueError(f"Not enough qualifying rows: {counts}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("shard", type=Path)
    ap.add_argument("--out", type=Path, help="Write a new panel instead of verifying")
    args = ap.parse_args()
    for name, obj in build(args.shard).items():
        if args.out:
            save(args.out / name, obj)
        elif (RESULTS / name).read_text(encoding="utf8") != render(obj):
            raise ValueError(f"{name} differs from the source rebuild")
        print(name, len(obj), digest(render(obj)))


if __name__ == "__main__":
    main()
