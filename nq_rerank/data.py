"""Verify the fixed pools, bind source locations and measure headroom before ranking."""
import argparse
from pathlib import Path

from nq_200 import load, require, freeze
from nq_final import OUT as V2
from nq_final.power import exact
from nq_generation.cohort import revision
from nq_inpage import OUT as PREVIOUS
from nq_inpage.protocol import catalog_for, catalog_entry, compact
from nq_inpage.retrieve import corpus
from nq_search import sha
from nq_search.replay import TOP
from search import ranked

from . import OUT, PANELS
from .observe import pool, questions

FOLDERS = {"old": V2, "fresh": PREVIOUS, "reserve": OUT}
PREVIOUS_HASH = "db9ba5650aedd0f7813450ca14976a4e98ee1c3fffb35c963e3d0d49090eca99"
INDEX_HASH = "c32c682c4df2070da5f1fd7402f1dfa92dee79f49011fc4faec1846a78f90a78"


def check_inputs():
    require(sha(PREVIOUS / "manifest.json") == PREVIOUS_HASH, "Changed 3.1 manifest")
    for name, expected in load(PREVIOUS / "manifest.json").items():
        require(sha(PREVIOUS.parent / name) == expected, "Changed source " + name)
    require(sha(OUT / "index.json") == INDEX_HASH, "Changed 3.2 sample")
    require(sha(OUT / "excluded.json") == load(OUT / "index.json")["exclusions_sha256"],
            "Changed exclusion ledger")


def targets(panel, catalog):
    folder = FOLDERS[panel]
    require(sha(folder / "key.json") == load(folder / "index.json")["key_sha256"],
            "Reference drift")
    by_location = {(rev, num): p for p, (rev, num, _) in catalog.items()}
    refs = load(folder / "key.json")
    result = {}
    for k, ref in refs.items():
        if ref["group"] == "null":
            require(not ref["locations"] and not ref["answer"], "Invalid null")
            result[k] = None
        else:
            require(ref["group"] == "answer" and len(ref["locations"]) == 1 and ref["answer"],
                    "Expected one reference")
            result[k] = by_location[int(revision(ref["url"])), ref["locations"][0]]
    return refs, result


def check_record(panel, records, refs, gold, catalog):
    require(questions(panel).keys() == refs.keys() == records.keys(), "Misaligned queries")
    earlier = load(PREVIOUS / f"{panel}-decisions.json") if panel != "reserve" else None
    hits = reachable = 0
    for k, row in records.items():
        require(row["ce"].keys() <= catalog.keys(), "Off-index passage")
        first = ranked(row["ce"])[:TOP]
        if earlier:
            require(earlier[k]["arms"]["baseline"] == first and earlier[k]["target"] == gold[k],
                    "Original results changed")
        hits += gold[k] in first
        reachable += gold[k] in row["ce"]
    return dict(total=len(records), n=sum(p is not None for p in gold.values()),
                hits=hits, reachable=reachable, opportunities=reachable-hits,
                best_case_p=exact(reachable-hits, 0))


def prepare(root=None, write=False):
    check_inputs()
    require(not write or root, "Writing evidence requires original indexes")
    catalog = catalog_for("fresh")
    old = catalog_for("old")
    path = OUT / "passages.json"
    docs = corpus("fresh", root) if root else load(path)
    used, stats = set(), {}
    for panel in PANELS:
        index = catalog if panel == "fresh" else old
        refs, gold = targets(panel, index)
        records = pool(panel)
        stats[panel] = check_record(panel, records, refs, gold, index)
        used.update(p for row in records.values() for p in row["ce"])
        for k, p in gold.items():
            if p is not None:
                used.add(p)
                loc = docs[p]["locators"][0]
                require(all(loc[f] == refs[k][f] for f in ("id", "title", "url"))
                        and [loc["candidate"]] == refs[k]["locations"], "Incorrect source")
    require(all(catalog_entry(p, docs[p]) == catalog[p] for p in used), "Passage mismatch")
    evidence = {p: docs[p] for p in used}
    compact(path, evidence, write)
    freeze(OUT / "baseline.json", stats, write)
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v2", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    print(prepare(args.v2.resolve() if args.v2 else None, args.write))
