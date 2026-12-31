"""Recover unused NQ questions on background articles in the frozen v2 index."""
import argparse
import html
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple

from nq_200 import fingerprint, freeze, load, require
from nq_200.build import COLUMNS, REVISION, near, paragraphs
from nq_final.cohort import classify
from nq_generation.cohort import check_locations, revision
from nq_inpage.cohort import DEV, FINAL, FINAL_SEED, OUT as INPAGE, SECOND, SHARDS, THIRD, sources
from nq_pilot import digest, normalized, read

from . import OUT

SEED = "nq-rerank-v1"
QUOTAS = {"answer": 200, "null": 40}


class History(NamedTuple):
    ids: set
    titles: set
    revisions: set
    questions: set
    hashes: dict


def history():
    """All prior questions and their own sources, including page-specific nulls."""
    pilot, refs = read("inputs.json"), read("references.json")
    hashes = {"nq_pilot": {"inputs.json": fingerprint(pilot), "references.json": fingerprint(refs)}}
    require(hashes["nq_pilot"] == load(FINAL / "index.json")["pilot_sha256"]
            and pilot.keys() == refs.keys(), "Wrong pilot")
    ids = {r["id"] for r in refs.values()}
    titles = {normalized(r["title"]) for r in pilot.values()}
    revisions = {revision(r["url"]) for r in refs.values()}
    questions = {normalized(r["question"]) for r in pilot.values()}
    for folder in SECOND, THIRD, DEV, FINAL, INPAGE:
        index, queries, key = (load(folder / f"{name}.json") for name in ("index", "queries", "key"))
        hashes[folder.name] = {name: fingerprint(data) for name, data in
                               (("queries_sha256", queries), ("key_sha256", key))}
        require(queries.keys() == key.keys() and all(index[k] == v for k, v in hashes[folder.name].items()),
                "Prior question or reference drift")
        ids.update(r["id"] for r in key.values())
        titles.update(normalized(r["title"]) for r in key.values())
        revisions.update(revision(r["url"]) for r in key.values())
        questions.update(normalized(q) for q in queries.values())
    require(len(questions) == len(ids) == len(titles) == len(revisions) == 1320
            and None not in revisions, "Incomplete history")
    return History(ids, titles, revisions, questions, hashes)


def visible(corpus):
    """Only first locators participate in source credit, including for repeated text."""
    pages = defaultdict(dict)
    for pid, doc in corpus.items():
        loc = doc["locators"][0]
        page, number = pages[loc["id"]], loc["candidate"]
        require(pid == digest(doc["body"])[:20] and doc["title"] == loc["title"]
                and number not in page, "Invalid visible paragraph")
        page[number] = (loc, doc["body"])
    return pages


def reserve(root, ledger, pages, excluded):
    import pyarrow.parquet as pq

    seen = set()
    for path in sources(root):
        for batch in pq.ParquetFile(path).iter_batches(batch_size=8, columns=COLUMNS):
            for i, row_id in enumerate(batch.column("id").to_pylist()):
                prior = digest(FINAL_SEED + "|" + row_id)
                code = digest(SEED + "|" + row_id)
                require(prior not in seen, "Repeated NQ ID")
                seen.add(prior)
                if ledger.get(prior) != "quota":
                    excluded[code] = "not_v2_quota"
                elif row_id not in pages:
                    excluded[code] = "not_visible"
                else:
                    yield code, batch.slice(i, 1).to_pylist()[0]
        print(f"Scanned {path.name}", flush=True)
    require(ledger.keys() <= seen, "Incomplete historical ledger")


def candidate(row, page, prior):
    doc, question = row["document"], row["question"]["text"]
    title = normalized(doc["title"])
    url = html.unescape(doc["url"]).replace("org//w/", "org/w/")
    oldid = revision(url)
    if row["id"] in prior.ids or title in prior.titles or oldid in prior.revisions:
        return "prior_source", None
    require(title and oldid and normalized(question) and page, "Unresolved source")
    original = paragraphs(row, set())
    for k, (loc, body) in page.items():
        indexed = dict(body=body, section=loc["section"], tokens=loc["tokens"])
        require(loc["id"] == row["id"] and loc["title"] == doc["title"] and loc["url"] == url
                and loc["candidate"] == k and original.get(k) == indexed, "Source mismatch")
    group, target = classify(row, {k: original[k] for k in page})
    if not target:
        return group, None
    return group, dict(id=row["id"], title=doc["title"], url=url,
                       question=question, group=group, **target)


def choose(records, questions, excluded):
    selected, titles, revisions = {}, set(), set()
    prior = [set(q.split()) for q in questions]
    for group, quota in QUOTAS.items():
        count = 0
        for code, row in sorted(records.items()):
            if row["group"] != group:
                continue
            title, oldid = normalized(row["title"]), revision(row["url"])
            terms = set(normalized(row["question"]).split())
            if count == quota:
                excluded[code] = "quota"
            elif title in titles or oldid in revisions:
                excluded[code] = "same_page"
            elif any(near(terms, earlier) for earlier in prior):
                excluded[code] = "duplicate"
            else:
                selected[code] = row
                titles.add(title)
                revisions.add(oldid)
                prior.append(terms)
                count += 1
    return selected


def build(root):
    prior = history()
    meta, ledger = (load(FINAL / f"{name}.json") for name in ("index", "excluded"))
    require(meta["split"] == "train" and meta["revision"] == REVISION and meta["seed"] == FINAL_SEED
            and meta["shard_numbers"] == list(range(len(SHARDS)))
            and list(zip(meta["shard_bytes"], meta["shards"], strict=True)) == list(SHARDS)
            and fingerprint(ledger) == meta["exclusions_sha256"], "Wrong v2 inputs")
    corpus = load(root.resolve() / "corpus.json")
    require(fingerprint(corpus) == meta["corpus_sha256"] and len(corpus) == 46708, "Wrong v2 corpus")
    pages = visible(corpus)
    records, excluded = {}, {}
    for code, row in reserve(root, ledger, pages, excluded):
        reason, item = candidate(row, pages[row["id"]], prior)
        if item is None:
            excluded[code] = reason
        else:
            records[code] = item
    selected = choose(records, prior.questions, excluded)
    queries = {code[:16]: r["question"] for code, r in selected.items()}
    key = {code[:16]: {k: v for k, v in r.items() if k != "question"} for code, r in selected.items()}
    require(len(queries) == len(selected) and len(selected) + len(excluded) == meta["rows"]
            and not selected.keys() & excluded.keys(), "Unaccounted row or key collision")
    check_locations(corpus, key)
    index = {k: meta[k] for k in ("split", "revision", "shard_numbers", "shards", "shard_bytes",
                                   "rows", "paragraphs", "corpus_sha256")}
    index.update(seed=SEED, quotas=QUOTAS, prior_questions=len(prior.questions), prior_sha256=prior.hashes,
                 v2_exclusions_sha256=meta["exclusions_sha256"], v2_quota=meta["excluded"]["quota"],
                 visible_articles=len(pages), articles=len(key),
                 article_oldids=sorted(revision(r["url"]) for r in key.values()),
                 eligible=Counter(r["group"] for r in records.values()), excluded=Counter(excluded.values()),
                 selected=Counter(r["group"] for r in key.values()), queries_sha256=fingerprint(queries),
                 key_sha256=fingerprint(key), exclusions_sha256=fingerprint(excluded))
    return {"queries.json": queries, "key.json": key, "index.json": index, "excluded.json": excluded}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v2", type=Path, required=True, help="Local v2 corpus and four NQ training shards")
    parser.add_argument("--write", action="store_true", help="Create missing files only")
    args = parser.parse_args()
    data = build(args.v2)
    for name, obj in data.items():
        freeze(OUT / name, obj, args.write)
    for field in ("eligible", "excluded", "selected"):
        print(field, data["index.json"][field])
