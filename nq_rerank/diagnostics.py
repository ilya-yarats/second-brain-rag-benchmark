"""Post-hoc comparison between the two contenders. Does not select a method."""
from collections import Counter

from nq_200 import load
from nq_inpage.paired import compare
from nq_inpage.score import position
from nq_search.replay import TOP

from . import OUT
from .score import manifest, negative_overlap


def contrast(training, rows, docs):
    groups = negative_overlap(training, rows, docs)
    ranks = {a: {k: position(rows[k]["target"], rows[k]["arms"][a][:TOP]) for k in groups}
             for a in ("baseline", "fusion", "learned")}
    paired = compare(ranks["fusion"], ranks["learned"])
    breakdown = {}
    same_article = Counter()

    def revision(pid):
        return docs[pid]["locators"][0]["url"]

    for k, name in groups.items():
        counts = breakdown.setdefault(name, Counter())
        counts["n"] += 1
        before = bool(ranks["baseline"][k])
        counts["baseline"] += before
        for arm in ("fusion", "learned"):
            after = bool(ranks[arm][k])
            counts[arm] += after
            counts[arm+"_gain"] += after and not before
            counts[arm+"_loss"] += before and not after
            if after and not before:
                row = rows[k]
                original = {revision(p) for p in row["arms"]["baseline"][:TOP]}
                same_article[arm] += revision(row["target"]) in original
    return dict(learned_vs_fusion=paired, by_exposure=breakdown, gains_on_visible_page=same_article)


if __name__ == "__main__":
    manifest(False)
    training = load(OUT / "old-decisions.json")
    passages = load(OUT / "passages.json")
    for split in ("fresh", "reserve"):
        print(split, contrast(training, load(OUT / f"{split}-decisions.json"), passages))
