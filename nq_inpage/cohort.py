"""Select fresh NQ rows from the v2 quota ledger and freeze only their pages."""
import argparse
import hashlib
import html
from collections import Counter
from pathlib import Path

from nq_200 import fingerprint, freeze, load, require
from nq_200.build import COLUMNS, REVISION, near, paragraphs
from nq_final import OUT as FINAL
from nq_final.cohort import (DEV, SECOND, THIRD, SEED as FINAL_SEED, SHARDS,
                             classify, previous as through_quote)
from nq_generation.cohort import check_locations, collection, revision
from nq_pilot import digest, normalized

from . import CACHE, OUT

SEED = "nq-inpage-v1"
CORPUS_SEED = "nq-inpage-pages-v1"
QUOTAS = {"answer": 160, "null": 40}


def previous(second, third, fourth, final):
    """Verify all historical indexes, including sources that were never displayed."""
    pages, questions, texts, revisions, ids = through_quote(second, third, fourth)
    meta = load(FINAL / "index.json")
    require(meta["prior_corpus_sha256"] == {
        p.name: load(p / "index.json")["corpus_sha256"] for p in (SECOND, THIRD, DEV)}
        and meta["pilot_sha256"] == load(DEV / "index.json")["pilot_sha256"],
        "Inconsistent historical indexes")
    require(meta["split"] == "train" and meta["revision"] == REVISION
            and meta["seed"] == FINAL_SEED and meta["shard_numbers"] == list(range(len(SHARDS)))
            and list(zip(meta["shard_bytes"], meta["shards"], strict=True)) == list(SHARDS),
            "Inconsistent v2 inputs")
    corpus = load(final.resolve())
    queries, refs, ledger = (load(FINAL / f"{name}.json") for name in ("queries", "key", "excluded"))
    require(fingerprint(corpus) == meta["corpus_sha256"], "Wrong full v2 corpus")
    require(fingerprint(queries) == meta["queries_sha256"] and fingerprint(refs) == meta["key_sha256"]
            and fingerprint(ledger) == meta["exclusions_sha256"] and queries.keys() == refs.keys(),
            "Wrong v2 sample or exclusions")
    check_locations(corpus, refs)
    questions.update(normalized(q) for q in queries.values())
    for p in corpus.values():
        texts.add(normalized(p["body"]))
        for loc in p["locators"]:
            pages.add(normalized(loc["title"]))
            revisions.add(revision(loc["url"]))
            ids.add(loc["id"])
    require(len(questions) == 1120 and None not in revisions and
            all(r["id"] in ids and normalized(r["title"]) in pages and revision(r["url"]) in revisions
                for r in refs.values()), "Incomplete historical sample")
    return (pages, questions, texts, revisions, ids), meta, ledger


def sources(root):
    """Check all four pinned files before reading any rows."""
    paths = []
    for i, (size, sha) in enumerate(SHARDS):
        path = root / f"train{i:02}.parquet"
        with path.open("rb") as f:
            require(path.stat().st_size == size and hashlib.file_digest(f, "sha256").hexdigest() == sha,
                    f"Wrong training shard {i}")
        paths.append(path)
    return paths


def reserve(root, ledger, ids, excluded):
    """Skip decoding long token arrays for rows excluded by the ledger or ID."""
    import pyarrow.parquet as pq

    seen = set()
    for path in sources(root):
        for batch in pq.ParquetFile(path).iter_batches(batch_size=8, columns=COLUMNS):
            for i, row_id in enumerate(batch.column("id").to_pylist()):
                code = digest(SEED + "|" + row_id)
                prior = digest(FINAL_SEED + "|" + row_id)
                require(prior not in seen, "Repeated NQ ID")
                seen.add(prior)
                if ledger.get(prior) != "quota":
                    excluded[code] = "not_v2_quota"
                elif row_id in ids:
                    excluded[code] = "prior_source"
                else:
                    yield code, batch.slice(i, 1).to_pylist()[0]
        print(f"Scanned {path.name}", flush=True)
    require(ledger.keys() <= seen, "Incomplete v2 quota scan")


def candidate(row, pages, questions, texts, revisions):
    """Recheck annotation eligibility after filtering the full historical collection."""
    doc, q = row["document"], row["question"]["text"]
    page = normalized(doc["title"])
    url = html.unescape(doc["url"]).replace("org//w/", "org/w/")
    oldid = revision(url)
    if not page or oldid is None or not normalized(q):
        return "unresolved", None
    if page in pages or oldid in revisions:
        return "prior_source", None
    if normalized(q) in questions:
        return "prior_question", None
    panel = paragraphs(row, texts)
    if not panel:
        return "empty", None
    group, target = classify(row, panel)
    if not target:
        return group, None
    return group, dict(id=row["id"], page=page, title=doc["title"], url=url, panel=panel,
                       question=q, group=group, **target)


def choose(records, questions, excluded):
    """Take up to each cap in hash order. Never replace a missing stratum."""
    selected, titles, revisions = {}, set(), set()
    prior = [set(q.split()) for q in questions]
    for group, quota in QUOTAS.items():
        count = 0
        for code, r in sorted(records.items()):
            if r["group"] != group:
                continue
            terms, oldid = set(normalized(r["question"]).split()), revision(r["url"])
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
    return selected


def overlaps(history, queries, corpus):
    pages, questions, texts, revisions, ids = history
    locs = [loc for p in corpus.values() for loc in p["locators"]]
    prior = [set(q.split()) for q in questions]
    fresh = [set(normalized(q).split()) for q in queries.values()]
    return dict(titles=len(pages.intersection(normalized(loc["title"]) for loc in locs)),
                oldids=len(revisions.intersection(revision(loc["url"]) for loc in locs)),
                ids=len(ids.intersection(loc["id"] for loc in locs)),
                bodies=len(texts.intersection(normalized(p["body"]) for p in corpus.values())),
                questions=sum(any(near(q, old) for old in prior) for q in fresh))


def build(second, third, fourth, final, shards):
    history, meta, ledger = previous(second, third, fourth, final)
    pages, questions, texts, revisions, ids = history
    records, excluded = {}, {}
    for code, row in reserve(shards, ledger, ids, excluded):
        reason, item = candidate(row, pages, questions, texts, revisions)
        if item is None:
            excluded[code] = reason
        else:
            records[code] = item
    selected = choose(records, questions, excluded)
    require(len(selected) + len(excluded) == meta["rows"] and not selected.keys() & excluded.keys(),
            "Unaccounted rows")
    chosen = {r["page"]: (digest(CORPUS_SEED + "|" + r["id"]), r) for r in selected.values()}
    corpus = collection(chosen)
    fields = ("id", "url", "group", "title", "locations", "answer", "votes")
    refs = {k[:16]: {f: r[f] for f in fields} for k, r in selected.items()}
    queries = {k[:16]: r["question"] for k, r in selected.items()}
    require(len(chosen) == len(refs) == len(selected), "Page or key collision")
    check_locations(corpus, refs)
    visible = {p["locators"][0]["id"] for p in corpus.values()}
    require(visible == {r["id"] for r in refs.values()}, "Missing or unexpected displayed page")
    overlap = overlaps(history, queries, corpus)
    require(not any(overlap.values()), "Historical overlap")
    index = dict(seed=SEED, corpus_seed=CORPUS_SEED, split="train", revision=REVISION,
                 shard_numbers=meta["shard_numbers"], shards=meta["shards"], shard_bytes=meta["shard_bytes"],
                 rows=meta["rows"], v2_quota=meta["excluded"]["quota"],
                 v2_exclusions_sha256=meta["exclusions_sha256"], quotas=QUOTAS,
                 articles=len(chosen), article_oldids=sorted(revision(r["url"]) for r in refs.values()),
                 prior_counts=dict(titles=len(pages), questions=len(questions), bodies=len(texts),
                                   oldids=len(revisions), ids=len(ids)), overlap=overlap,
                 paragraphs=len(corpus), locators=sum(len(p["locators"]) for p in corpus.values()),
                 eligible=Counter(r["group"] for r in records.values()), excluded=Counter(excluded.values()),
                 selected=Counter(r["group"] for r in selected.values()),
                 prior_corpus_sha256={**meta["prior_corpus_sha256"], FINAL.name: meta["corpus_sha256"]},
                 pilot_sha256=meta["pilot_sha256"], corpus_sha256=fingerprint(corpus),
                 queries_sha256=fingerprint(queries), key_sha256=fingerprint(refs),
                 exclusions_sha256=fingerprint(excluded))
    return {"queries.json": queries, "key.json": refs, "excluded.json": excluded,
            "index.json": index}, corpus


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--prior-corpus", type=Path, required=True, help="Full nq_200 corpus.json")
    ap.add_argument("--generation-corpus", type=Path, required=True, help="Full nq_generation corpus.json")
    ap.add_argument("--quote-corpus", type=Path, required=True, help="Full nq_quote corpus.json")
    ap.add_argument("--final-corpus", type=Path, required=True, help="Full nq_final corpus.json")
    ap.add_argument("--shards", type=Path, required=True, help="Directory with train00–03.parquet")
    ap.add_argument("--write", action="store_true", help="Create missing artifacts only")
    args = ap.parse_args()
    data, corpus = build(args.prior_corpus, args.generation_corpus, args.quote_corpus,
                         args.final_corpus, args.shards)
    for name, obj in data.items():
        freeze(OUT / name, obj, args.write)
    freeze(CACHE / "new.json", corpus, args.write)
    print({k: v for k, v in data["index.json"].items() if k != "article_oldids"})


if __name__ == "__main__":
    main()
