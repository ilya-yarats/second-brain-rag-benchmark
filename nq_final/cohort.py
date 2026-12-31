"""Build or verify the held-out NQ cohort without any retrieval or inference."""
import argparse
import hashlib
import html
from collections import Counter
from pathlib import Path

from nq_200 import OUT as SECOND, fingerprint, freeze, load, norm, require
from nq_200.build import COLUMNS, REVISION, near, paragraphs
from nq_generation import OUT as THIRD
from nq_generation.cohort import check_locations, collection, revision
from nq_pilot import digest, normalized, read
from nq_quote.cohort import previous as through_third

from . import CACHE, DEV, OUT

SEED = "nq-final-v1"
CORPUS_SEED = "nq-final-corpus-v1"
QUOTAS = {"answer": 400, "null": 100}
ARTICLES = 1868
# Bytes and LFS SHA-256 for consecutive train-xxxxx-of-00287 files starting at 0.
SHARDS = (
    (192114191, "54d085c361f96b3f0cf13f1192d99bb332942e747ccc629bf96240a10e4fee76"),
    (201691635, "29beca00a05d3e2007cccfed5edc8b673854d35d1ff7c8e74b4662be5b7caa6a"),
    (196833589, "add1d78a9fdb0e6b86511a08805a330c490b94a9f2438ae86de5fababb2408ef"),
    (191004488, "d0487ae061a3b9bb5a9290723a952033cff1bf41fb70bb92bf027fe8aae531ba"),
)


def sources():
    """Check every shard before parsing the first record."""
    files = []
    for i, (size, sha) in enumerate(SHARDS):
        path = CACHE / f"train{i:02}.parquet"
        with path.open("rb") as f:
            require(path.stat().st_size == size and hashlib.file_digest(f, "sha256").hexdigest() == sha,
                    f"Wrong training shard {i}")
        files.append(path)
    return files


def rows():
    import pyarrow.parquet as pq

    for path in sources():
        for batch in pq.ParquetFile(path).iter_batches(batch_size=8, columns=COLUMNS):
            yield from batch.to_pylist()
        print(f"Scanned {path.name}", flush=True)


def previous(second, third, fourth):
    """Reject partial historical collections, including top-five-only exports."""
    pages, questions, texts, revisions, ids = through_third(second, third)
    meta = load(DEV / "index.json")
    require(meta["pilot_sha256"] == {n: fingerprint(read(n)) for n in ("inputs.json", "references.json")},
            "Wrong pilot sample")
    require(meta["prior_corpus_sha256"] == {
        p.name: load(p / "index.json")["corpus_sha256"] for p in (SECOND, THIRD)},
        "Inconsistent historical indexes")
    old = load(fourth.resolve())
    queries, key = load(DEV / "queries.json"), load(DEV / "key.json")
    require(fingerprint(old) == meta["corpus_sha256"], "Wrong experiment 4 corpus")
    require(fingerprint(queries) == meta["queries_sha256"] and fingerprint(key) == meta["key_sha256"],
            "Wrong experiment 4 sample")
    check_locations(old, key)
    questions.update(normalized(q) for q in queries.values())
    for p in old.values():
        texts.add(normalized(p["body"]))
        for loc in p["locators"]:
            pages.add(normalized(loc["title"]))
            revisions.add(revision(loc["url"]))
            ids.add(loc["id"])
    require(None not in revisions and all(r["id"] in ids and normalized(r["title"]) in pages
            and revision(r["url"]) in revisions for r in key.values()), "Missing prior page")
    return pages, questions, texts, revisions, ids


def classify(row, panel):
    """A single NQ annotation per training row. Long-only is not a null."""
    ann = row["annotations"]
    if any(len(v) != 1 for v in ann.values()) or ann["yes_no_answer"] != [-1]:
        return "annotation_type", None
    long = ann["long_answer"][0]
    k = long["candidate_index"]
    short = ann["short_answers"][0]
    answers = short["text"]
    require(all(len(v) == len(answers) for v in short.values()), "Mismatched short spans")
    if k == -1 and not answers:
        require(all(v == -1 for v in long.values()), "Inconsistent null annotation")
        return "null", dict(answer=None, locations=[], votes=[])
    if not answers:
        return "long_only", None
    if len(answers) != 1:
        return "multi_span", None
    if k not in panel:
        return "no_paragraph", None
    start, end = panel[k]["tokens"]
    a, b = short["start_token"][0], short["end_token"][0]
    require([long["start_token"], long["end_token"]] == [start, end] and start <= a < b <= end,
            "Invalid NQ span coordinates")
    tokens = row["document"]["tokens"]
    text = " ".join(tokens["token"][i] for i in range(a, b) if not tokens["is_html"][i])
    answer = norm(answers[0])
    if not answer or answer != norm(text):
        return "span_text", None
    return "answer", dict(answer=answers[0], locations=[k], votes=[[answer, k]])


def choose(records, questions, excluded):
    """Use one title and revision per query, enforcing overlap across strata."""
    selected, titles, revisions = {}, set(), set()
    prior = [set(q.split()) for q in questions]
    for group, quota in QUOTAS.items():
        count = 0
        for code, r in sorted(records.items()):
            if r["group"] != group:
                continue
            terms = set(normalized(r["question"]).split())
            oldid = revision(r["url"])
            if count == quota:
                excluded[code] = "quota"
            elif r["page"] in titles or oldid in revisions:
                excluded[code] = "same_page"
            elif any(near(terms, old) for old in prior):
                excluded[code] = "duplicate"
            else:
                selected[code] = r
                titles.add(r["page"])
                revisions.add(oldid)
                prior.append(terms)
                count += 1
        require(count == quota, f"Quota {group}: {count}/{quota}")
    return selected


def articles(selected, pool):
    """Include each selected revision, then fill by an independent hash."""
    def order(item):
        return digest(CORPUS_SEED + "|" + item["id"])

    chosen = {r["page"]: (order(r), r) for r in selected.values()}
    revisions = {revision(r["url"]) for r in selected.values()}
    for r in sorted(pool, key=order):
        if len(chosen) == ARTICLES:
            break
        oldid = revision(r["url"])
        if r["page"] not in chosen and oldid not in revisions:
            chosen[r["page"]] = (order(r), r)
            revisions.add(oldid)
    require(len(chosen) == len(revisions) == ARTICLES, "Insufficient distinct pages")
    return chosen


def build(second, third, fourth):
    pages, questions, texts, revisions, ids = previous(second, third, fourth)
    excluded, pool, records = {}, [], {}
    total = 0
    for row in rows():
        total += 1
        code = digest(SEED + "|" + row["id"])
        doc, q = row["document"], row["question"]["text"]
        page = normalized(doc["title"])
        url = html.unescape(doc["url"]).replace("org//w/", "org/w/")
        oldid = revision(url)
        if not page or oldid is None or not normalized(q):
            excluded[code] = "unresolved"
        elif row["id"] in ids or page in pages or oldid in revisions:
            excluded[code] = "prior_source"
        elif normalized(q) in questions:
            excluded[code] = "prior_question"
        else:
            panel = paragraphs(row, texts)
            if not panel:
                excluded[code] = "empty"
                continue
            item = dict(id=row["id"], page=page, title=doc["title"], url=url, panel=panel)
            pool.append(item)
            group, target = classify(row, panel)
            if target:
                records[code] = dict(**item, question=q, group=group, **target)
            else:
                excluded[code] = group

    selected = choose(records, questions, excluded)
    require(len(selected) + len(excluded) == total and not selected.keys() & excluded.keys(),
            "Unaccounted rows")
    chosen = articles(selected, pool)
    corpus = collection(chosen)
    fields = ("id", "url", "group", "title", "locations", "answer", "votes")
    refs = {k[:16]: {f: r[f] for f in fields} for k, r in selected.items()}
    queries = {k[:16]: r["question"] for k, r in selected.items()}
    require(Counter(r["group"] for r in refs.values()) == QUOTAS, "Wrong quotas")
    check_locations(corpus, refs)
    index = dict(seed=SEED, corpus_seed=CORPUS_SEED, split="train", revision=REVISION,
                 shard_numbers=list(range(len(SHARDS))), shards=[sha for _, sha in SHARDS],
                 shard_bytes=[size for size, _ in SHARDS], rows=total,
                 articles=len(chosen), article_oldids=sorted(revision(r["url"]) for _, r in chosen.values()),
                 prior_counts=dict(titles=len(pages), questions=len(questions), bodies=len(texts),
                                   oldids=len(revisions), ids=len(ids)),
                 paragraphs=len(corpus), locators=sum(len(p["locators"]) for p in corpus.values()),
                 eligible=Counter(r["group"] for r in records.values()), excluded=Counter(excluded.values()),
                 prior_corpus_sha256={p.name: load(p / "index.json")["corpus_sha256"]
                                      for p in (SECOND, THIRD, DEV)},
                 pilot_sha256=load(DEV / "index.json")["pilot_sha256"],
                 corpus_sha256=fingerprint(corpus), queries_sha256=fingerprint(queries),
                 key_sha256=fingerprint(refs), exclusions_sha256=fingerprint(excluded))
    return {"queries.json": queries, "key.json": refs, "excluded.json": excluded,
            "index.json": index}, corpus


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--prior-corpus", type=Path, required=True, help="Full nq_200 corpus.json")
    ap.add_argument("--generation-corpus", type=Path, required=True, help="Full nq_generation corpus.json")
    ap.add_argument("--quote-corpus", type=Path, required=True, help="Full nq_quote corpus.json")
    ap.add_argument("--write", action="store_true", help="Create missing files only")
    args = ap.parse_args()
    data, corpus = build(args.prior_corpus, args.generation_corpus, args.quote_corpus)
    freeze(CACHE / "corpus.json", corpus, args.write)
    for name, obj in data.items():
        freeze(OUT / name, obj, args.write)
    print({k: v for k, v in data["index.json"].items() if k != "article_oldids"})


if __name__ == "__main__":
    main()
