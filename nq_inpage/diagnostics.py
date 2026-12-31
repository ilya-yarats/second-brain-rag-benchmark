"""Post-hoc limits of adding candidates without changing any existing scores."""
from collections import Counter

from nq_200 import load, require
from nq_final import SEARCH
from nq_final.power import exact
from search import ranked
from . import OUT
from .protocol import PANELS, RERANK, TOP
from .score import position


def diagnose(panel):
    obs = load(OUT / f"{panel}-observations.json")
    rows = load(OUT / f"{panel}-decisions.json")
    metrics = load(OUT / f"{panel}-metrics.json")
    buckets, new = Counter(), []
    for key, row in rows.items():
        target = row["target"]
        if target is None:
            continue
        record = obs[key]
        initial = ranked({p: record["ce"][p] for p, _ in record["dense"][:RERANK]})
        require(initial[:TOP] == row["arms"]["baseline"], "Initial order drift")
        rank = position(target, initial)
        if rank and rank <= TOP:
            continue
        stage = row["stage"]
        if stage == "outside":
            require(rank is None and row["expanded_rank"], "Expected a new candidate")
            new.append(row["expanded_rank"])
        elif rank:
            require(row["expanded_rank"] >= rank, "Previously scored passage moved up")
        bucket = "unscored" if rank is None else "6-10" if rank <= 10 else "11-20"
        buckets[stage, bucket] += 1
    hits = metrics["arms"]["baseline"]["hits"]
    require(hits + buckets.total() == metrics["n"] and
            hits + len(new) == metrics["ceiling"], "Opportunity count drift")
    return dict(misses=dict(sorted(buckets.items())),
                initially_scored=hits + sum(n for (_, b), n in buckets.items() if b != "unscored"),
                new_ranks=sorted(new), best_case_p=exact(len(new), 0))


def historical_sensitivity():
    """Test reusing older logits for extra pairs once scored in other v2 arms."""
    old = load(SEARCH / "final-candidates.json")
    extra, changed, maximum = 0, 0, 0.
    for key, row in load(OUT / "old-observations.json").items():
        scores, prior = row["ce"], dict(old[key]["ce"])
        first = {p for p, _ in row["dense"][:RERANK]}
        require(all(scores[p] == prior[p] for p in first), "Initial logit drift")
        shared = (scores.keys() & prior.keys()) - first
        extra += len(shared)
        for p in shared:
            changed += scores[p] != prior[p]
            maximum = max(maximum, abs(scores[p] - prior[p]))
        alternative = {p: prior.get(p, value) for p, value in scores.items()}
        require(ranked(scores) == ranked(alternative), "Candidate order changed")
    return extra, changed, maximum


if __name__ == "__main__":
    for split in PANELS:
        print(split, diagnose(split))
    print("Repeated historical pairs, changed logits, largest change", historical_sensitivity())
