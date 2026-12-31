"""Reconstruct the sample and a shared Wikipedia paragraph collection offline."""
import argparse
import hashlib
import html
from collections import Counter
from urllib.parse import parse_qs, urlsplit

from nq_pilot import digest, normalized, read
from . import CACHE, OUT, QUOTAS, fingerprint, freeze, norm, require

REVISION = "e8103d566bef4154c2c12b17c6095ec5275840cc"
SHARDS = [
    "b919537b9fb8bd4a2cfa3dd4e80d330efd699bae29f0b5d82dd52107949c71bb",
    "5563dcb73c204dc6e35cf74db9c6f66357eb7e546e4f5cbe4bbb6f625574f8db",
    "6eef9059390bd60620d304d666851e696420b1910f2121d31ebd8f9812d7cdd7",
    "e103d41d9821dda8edd5d2f1ee709953a1720d4aaeac08d0c3debfc598b429fb",
    "bcfb9bb030f08a999043f1cc68480e48ae7daccc813a0766a1db1ca00e35ac32",
    "4c82530fa32d129db257f12b1ffdd9f4db208083b701e4937ec5e0221d47e465",
]
COLUMNS = ["id", "question.text", "document.title", "document.url", "document.tokens.token",
           "document.tokens.is_html", "annotations", "long_answer_candidates"]


def rows(n):
    import pyarrow.parquet as pq
    for i in range(1, n + 1):
        file = CACHE / f"dev{i:02}.parquet"
        with file.open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == SHARDS[i-1], f"Wrong shard {i}")
        for batch in pq.ParquetFile(file).iter_batches(batch_size=8, columns=COLUMNS):
            yield from batch.to_pylist()
        print(f"Scanned shard {i}", flush=True)


def paragraphs(row, excluded):
    doc = row["document"]
    tok, flags = (doc["tokens"][k] for k in ("token", "is_html"))
    c = row["long_answer_candidates"]
    section, cursor, panel = 0, 0, {}
    for k, start in enumerate(c["start_token"]):
        if not c["top_level"][k] or tok[start] != "<P>":
            continue
        for j in range(cursor, start):
            if tok[j] == "<H2>" and tok[j+1].casefold() != "contents":
                section += 1
        cursor = start
        end = c["end_token"][k]
        plain = [tok[j] for j in range(start, end) if not flags[j]]
        if 16 <= len(plain) <= 180:
            body = " ".join(plain)
            if normalized(body) not in excluded:
                panel[k] = dict(body=body, section=section, tokens=[start, end])
    return panel


def classify(ann, panel):
    loc = [x["candidate_index"] for x in ann["long_answer"]]
    short = [x["text"] for x in ann["short_answers"]]
    if len(loc) != 5 or len(short) != 5 or ann["yes_no_answer"] != [-1]*5:
        return "annotation_type", None
    if all(k < 0 for k in loc) and not any(short):
        return "null", dict(answer=None, locations=[], votes=[])
    if any(len(s) > 1 for s in short):
        return "multi_span", None
    votes = [(norm(s[0]), k) for s, k in zip(short, loc) if s and norm(s[0])]
    counts = Counter(x for x, _ in votes).most_common()
    if not counts or counts[0][1] < 2 or (len(counts) > 1 and counts[1][1] == counts[0][1]):
        return "no_unique_consensus", None
    winner, n = counts[0]
    support = Counter(k for x, k in votes if x == winner and k >= 0)
    locations = sorted(k for k, count in support.items() if count >= 2)
    if not any(k in panel for k in locations):
        return "no_paragraph", None
    return ("clear" if n >= 3 else "lower"), dict(
        answer=next(s[0] for s in short if s and norm(s[0]) == winner),
        locations=locations, votes=votes)


def near(a, b):
    return len(a & b) >= 0.85 * len(a | b)


def choose(records, pilot_queries, excluded):
    selected, used = {}, set()
    prior = [(q, set(q.split())) for q in sorted(pilot_queries)]
    flagged = []
    for group, size in QUOTAS.items():
        accepted = 0
        for key, row in sorted(records.items()):
            if row["group"] != group:
                continue
            q = normalized(row["question"])
            terms = set(q.split())
            dup = next((old for old, tokens in prior if near(terms, tokens)), None)
            if accepted == size:
                excluded[key] = "quota"
            elif row["page"] in used:
                excluded[key] = "same_title"
            elif dup is not None:
                excluded[key] = "duplicate"
                flagged.append([q, dup])
            else:
                selected[key] = row
                used.add(row["page"])
                prior.append((q, terms))
                accepted += 1
        if accepted != size:
            raise ValueError(f"Quota {group}: {accepted}/{size}. Add next pinned shard before inference.")
    return selected, flagged


def build(n):
    require(2 <= n <= 6, "Use shards 01 and 02 first")
    pilot, ref = read("inputs.json"), read("references.json")
    pages = {normalized(c["title"]) for c in pilot.values()}
    questions = {normalized(c["question"]) for c in pilot.values()}
    texts = {normalized(t) for c in pilot.values() for t in c["passages"].values()}
    revisions = {r["url"].split("oldid=")[-1] for r in ref.values()}
    ids = {r["id"] for r in ref.values()}
    exclusions, articles, records = {}, {}, {}
    total = 0
    for row in rows(n):
        total += 1
        key = digest("nq200-v1|" + row["id"])
        doc, q = row["document"], row["question"]["text"]
        title = doc["title"]
        page = normalized(title)
        url = html.unescape(doc["url"]).replace("org//w/", "org/w/")
        parsed = urlsplit(url)
        oldid = parse_qs(parsed.query).get("oldid", [""])[0]
        if (page in pages or oldid in revisions or row["id"] in ids or
                parsed.netloc != "en.wikipedia.org" or not oldid.isdigit()):
            exclusions[key] = "pilot_or_unresolved"
            continue
        panel = paragraphs(row, texts)
        if not panel:
            exclusions[key] = "empty"
            continue
        item = dict(id=row["id"], page=page, title=title, url=url, panel=panel)
        if page not in articles or key < articles[page][0]:
            articles[page] = (key, item)
        group, target = classify(row["annotations"], panel)
        if not target or normalized(q) in questions:
            exclusions[key] = group if not target else "pilot_query"
        else:
            records[key] = dict(**item, question=q, group=group, **target)
    selected, flagged = choose(records, questions, exclusions)
    require(len(selected) + len(exclusions) == total, "Unaccounted records")
    for key, item in selected.items():
        articles[item["page"]] = (key, item)
    corpus = {}
    for _, row in sorted(articles.values()):
        for k, p in row["panel"].items():
            pid = digest(p["body"])[:20]
            doc = corpus.setdefault(pid, dict(body=p["body"], title=row["title"], locators=[]))
            require(doc["body"] == p["body"], "Paragraph hash collision")
            doc["locators"].append(dict(url=row["url"], candidate=k, title=row["title"],
                                        section=p["section"], tokens=p["tokens"], id=row["id"]))
    keyfile = {k[:16]: {f: r[f] for f in ("id", "url", "group", "title", "locations",
                                             "answer", "votes")} for k, r in selected.items()}
    queries = {k[:16]: r["question"] for k, r in selected.items()}
    require(len(queries) == 200 and len({normalized(q) for q in queries.values()}) == 200,
            "Duplicate query")
    index = dict(shards=SHARDS[:n], revision=REVISION, rows=total, articles=len(articles),
                 paragraphs=len(corpus), locators=sum(len(p["locators"]) for p in corpus.values()),
                 eligible=Counter(r["group"] for r in records.values()), excluded=Counter(exclusions.values()),
                 flagged=flagged, corpus_sha256=fingerprint(corpus), key_sha256=fingerprint(keyfile),
                 queries_sha256=fingerprint(queries), exclusions_sha256=fingerprint(exclusions))
    return {"index.json": index, "key.json": keyfile, "queries.json": queries,
            "excluded.json": exclusions}, corpus


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--shards", type=int, default=2)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    results, docs = build(args.shards)
    for name, data in results.items():
        freeze(OUT / name, data, args.write)
    freeze(CACHE / "corpus.json", docs, args.write)
    print(results["index.json"])
