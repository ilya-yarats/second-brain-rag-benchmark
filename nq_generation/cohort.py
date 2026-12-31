"""Freeze or replay the third NQ sample and its question-only BM25 rankings."""
import argparse
import hashlib
import html
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from nq_200 import QUOTAS, fingerprint, freeze, load, require
from nq_200.build import COLUMNS, REVISION, SHARDS, choose, classify, paragraphs
from nq_200.retrieve import retrieve
from nq_pilot import contains, digest, normalized, read

from . import CACHE, OUT

SEED = "nq-generation-v1"
FILES = (3, 4)


def rows():
    """Stop on any wrong digest before parsing either shard."""
    import pyarrow.parquet as pq

    sources = [CACHE / f"dev{i:02}.parquet" for i in FILES]
    for i, path in zip(FILES, sources):
        with path.open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == SHARDS[i - 1],
                    f"Wrong validation shard {i}")
    for path in sources:
        for batch in pq.ParquetFile(path).iter_batches(batch_size=8, columns=COLUMNS):
            yield from batch.to_pylist()
        print(f"Scanned {path.name}", flush=True)


def revision(url):
    parts = urlsplit(url)
    ids = parse_qs(parts.query).get("oldid", [])
    if (parts.scheme == "https" and parts.netloc == "en.wikipedia.org" and
            parts.path == "/w/index.php" and len(ids) == 1 and ids[0].isdigit()):
        return ids[0]


def previous(path):
    """Check the full previous search collection, including non-retrieved pages."""
    pilot, refs = read("inputs.json"), read("references.json")
    meta = load("index.json")
    old = load(path.resolve())
    queries, key = load("queries.json"), load("key.json")
    require(fingerprint(old) == meta["corpus_sha256"], "Wrong previous corpus")
    require(fingerprint(queries) == meta["queries_sha256"] and
            fingerprint(key) == meta["key_sha256"], "Wrong previous sample")
    pages = {normalized(c["title"]) for c in pilot.values()}
    questions = {normalized(c["question"]) for c in pilot.values()}
    texts = {normalized(t) for c in pilot.values() for t in c["passages"].values()}
    revisions = {revision(r["url"]) for r in refs.values()}
    ids = {r["id"] for r in refs.values()}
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


def collection(articles):
    """Keep every locator for equal bodies. Only the first is a displayed source."""
    corpus = {}
    for _, row in sorted(articles.values()):
        for k, p in row["panel"].items():
            pid = digest(p["body"])[:20]
            doc = corpus.setdefault(pid, dict(body=p["body"], title=row["title"], locators=[]))
            require(doc["body"] == p["body"], "Paragraph hash collision")
            doc["locators"].append(dict(url=row["url"], candidate=k, title=row["title"],
                                        section=p["section"], tokens=p["tokens"], id=row["id"]))
    return corpus


def check_locations(corpus, refs):
    visible = set()
    for p in corpus.values():
        loc = p["locators"][0]
        require(loc["title"] == p["title"], "Wrong displayed article")
        visible.add((loc["id"], loc["url"], loc["candidate"]))
    for r in refs.values():
        require(bool(r["locations"]) == bool(r["answer"]) == (r["group"] != "null"),
                "Inconsistent reference")
        for k in r["locations"]:
            require((r["id"], r["url"], k) in visible, "Accepted location lost in deduplication")


def build(prior_corpus):
    pages, questions, texts, revisions, ids = previous(prior_corpus)
    excluded, articles, records = {}, {}, {}
    total = 0
    for row in rows():
        total += 1
        code = digest(SEED + "|" + row["id"])
        doc, q = row["document"], row["question"]["text"]
        page = normalized(doc["title"])
        url = html.unescape(doc["url"]).replace("org//w/", "org/w/")
        oldid = revision(url)
        if not page or oldid is None:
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
            if page not in articles or code < articles[page][0]:
                articles[page] = (code, item)
            group, target = classify(row["annotations"], panel)
            if target:
                records[code] = dict(**item, question=q, group=group, **target)
            else:
                excluded[code] = group
    selected, flagged = choose(records, questions, excluded)
    require(len(selected) + len(excluded) == total and not selected.keys() & excluded.keys(),
            "Unaccounted rows")
    for code, item in selected.items():
        articles[item["page"]] = (code, item)
    require(len({revision(r["url"]) for _, r in articles.values()}) == len(articles),
            "Duplicate revision")
    corpus = collection(articles)
    fields = ("id", "url", "group", "title", "locations", "answer", "votes")
    refs = {k[:16]: {f: r[f] for f in fields} for k, r in selected.items()}
    # A second two-vote location may be a table or another non-indexable
    # candidate. Keep the full votes but credit only eligible paragraphs.
    unindexable = {}
    for code, row in selected.items():
        missing = sorted(set(row["locations"]) - row["panel"].keys())
        if missing:
            unindexable[code[:16]] = missing
            refs[code[:16]]["locations"] = [k for k in row["locations"] if k in row["panel"]]
    queries = {k[:16]: r["question"] for k, r in selected.items()}
    require(Counter(r["group"] for r in refs.values()) == QUOTAS, "Wrong quotas")
    check_locations(corpus, refs)
    index = dict(seed=SEED, shards=[SHARDS[i - 1] for i in FILES], shard_numbers=list(FILES),
                 revision=REVISION, rows=total, articles=len(articles), paragraphs=len(corpus),
                 locators=sum(len(p["locators"]) for p in corpus.values()),
                 eligible=Counter(r["group"] for r in records.values()),
                 excluded=Counter(excluded.values()), flagged=flagged,
                 unindexable_locations=unindexable,
                 prior_corpus_sha256=load("index.json")["corpus_sha256"],
                 corpus_sha256=fingerprint(corpus), key_sha256=fingerprint(refs),
                 queries_sha256=fingerprint(queries), exclusions_sha256=fingerprint(excluded))
    return {"index.json": index, "key.json": refs, "queries.json": queries,
            "excluded.json": excluded}, corpus


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--prior-corpus", type=Path, required=True,
                    help="Experiment 2 corpus.json from nq_200.build")
    ap.add_argument("--write", action="store_true", help="Create missing files only")
    args = ap.parse_args()
    data, corpus = build(args.prior_corpus)
    print(data["index.json"], flush=True)
    freeze(CACHE / "corpus.json", corpus, args.write)
    queries = data["queries.json"]
    data.update(retrieve(queries, corpus))
    for name in ("ranking", "passages"):
        data["index.json"][name + "_sha256"] = fingerprint(data[name + ".json"])
    for name, obj in data.items():
        freeze(OUT / name, obj, args.write)
    print("Full question echoes in top five", sum(
        any(contains(corpus[p]["body"], q) for p in data["ranking.json"][k])
        for k, q in queries.items()))


if __name__ == "__main__":
    main()
