"""Deterministic selection on observations. No answer key or model access."""
from collections import defaultdict
import json
from math import isfinite
import re

from nq_200 import load, require
from nq_final import OUT as V2, SEARCH
from nq_generation.cohort import revision
from nq_pilot import digest
from nq_search import sha
from nq_search.replay import ordered, replay, RERANK, TOP, PROTOCOL
from search import fuse, ranked
from . import OUT

PANELS = ("old", "fresh")
ARMS = ("baseline", "page", "global", "fusion")
CHUNK = 2048


def compact(path, data, write):
    """One stable JSON line per query or passage. Preserve floating-point observations."""
    lines = [json.dumps(k)+":"+json.dumps(v, sort_keys=True, separators=(",", ":"), allow_nan=False)
             for k, v in sorted(data.items())]
    body = "{\n"+",\n".join(lines)+"\n}\n"
    if write and not path.exists():
        with path.open("x", encoding="utf8") as f:
            f.write(body)
    require(path.read_text(encoding="utf8") == body, f"Drift in {path.name}")


def source(panel):
    require(panel in PANELS, "Unknown panel")
    folder = V2 if panel == "old" else OUT
    metadata = load(folder / "index.json")
    require(sha(folder / "queries.json") == metadata["queries_sha256"], "Changed queries")
    return metadata, load(folder / "queries.json")


def catalog_entry(pid, doc):
    first = doc["locators"][0]
    page = revision(first["url"])
    length = len(doc["body"].split())
    require(page and doc["title"] == first["title"] and pid == digest(doc["body"])[:20] and
            16 <= length <= 180 and first["candidate"] >= 0, "Invalid displayed passage")
    return [int(page), first["candidate"], length]


def pages(catalog):
    result = defaultdict(set)
    seen = set()
    for pid, (page, position, length) in catalog.items():
        require(re.fullmatch("[a-f0-9]{20}", pid) and
                all(type(v) is int for v in (page, position, length)) and
                page > 0 and position >= 0 and 16 <= length <= 180 and
                (page, position) not in seen, "Invalid locator or repeated position")
        result[page].add(pid)
        seen.add((page, position))
    return dict(result)


def catalog_for(panel):
    catalog = load(OUT / "old-catalog.json")
    require(len(catalog) == load(V2 / "index.json")["paragraphs"], "Incomplete background")
    if panel == "fresh":
        additions = load(OUT / "fresh-catalog.json")
        require(len(additions) == load(OUT / "index.json")["paragraphs"] and
                not catalog.keys() & additions.keys() and
                pages(catalog).keys().isdisjoint(pages(additions)), "Overlapping indexes")
        catalog.update(additions)
    return catalog


def initial(first, ce, catalog, grouped):
    require(len(first) == len(set(first)) == RERANK and all(p in catalog for p in first),
            "Incomplete or duplicate initial candidates")
    displayed = ranked({p: ce[p] for p in first})[:TOP]
    local = set().union(*(grouped[catalog[p][0]] for p in displayed))
    return displayed, local


def rankings(row, catalog, grouped):
    """Expand from the observable top five only. Return full order for diagnostics."""
    dense, ce, lexical = row["dense"], row["ce"], row["lexical"]
    require(len(dense) >= RERANK and set(row) == {"dense", "ce", "lexical"}, "Observation schema")
    require(all(type(x) in (float, int) and isfinite(x) for x in ce.values()), "Invalid logits")
    ids = ordered(dense, len(dense))
    first = ids[:RERANK]
    baseline, local = initial(first, ce, catalog, grouped)
    extra = local.difference(first)
    require(len(ids) == RERANK + len(extra) and set(ids) <= catalog.keys(), "Unmatched global work")
    require(ce.keys() == set(ids) | local, "Wrong reranker scope")
    require(set(lexical) == local and len(lexical) == len(local), "Incomplete local BM25 order")
    scope = set(first) | local
    by_score = ranked(ce)
    result = {"baseline": baseline, "page": [p for p in by_score if p in scope],
              "global": ranked({p: ce[p] for p in ids}),
              "fusion": fuse([p for p in by_score if p in local], lexical, k=60)}
    arms = {name: order[:TOP] for name, order in result.items()}
    require(all(len(seq) == len(set(seq)) == TOP for seq in arms.values()), "Invalid display width")
    require(set(arms["page"]) <= set(baseline) | extra, "An old losing score was promoted")
    return arms, result["page"], len(extra)


def historical():
    frozen = replay("final")["dense_ce"]
    observations = load(SEARCH / "final-candidates.json")
    return observations, frozen


def bindings(panel):
    meta, _ = source(panel)
    return dict(panel=panel, population=meta["queries_sha256"], background=load(V2/"index.json")["corpus_sha256"],
                corpus=meta["corpus_sha256"], protocol=PROTOCOL, chunk=CHUNK,
                source_run=sha(SEARCH/"final-run.json"), catalog=sha(OUT/f"{panel}-catalog.json"),
                observations=sha(OUT/f"{panel}-observations.json"))
