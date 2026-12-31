"""Seven fixed-pool rankers. The only labels used here are from the old training set."""
import argparse
from math import exp, fsum, isfinite, sqrt

from nq_200 import freeze, load, require
from nq_inpage.protocol import catalog_for, CHUNK
from nq_search.rank import lexical
from nq_search.replay import PROTOCOL, RERANK, ordered
from nq_sentence.bounds import spans
from search import Index, ranked, words

from . import ARMS, OUT
from .data import targets, check_inputs
from .observe import questions, pool

FEATURES = ("paragraph", "cosine", "bm25", "sentence", "title_recall", "body_recall",
            "length", "number")
NUMERIC = ("when", "what year", "how many", "how much", "how old")


def standardize(rows):
    columns = list(zip(*rows.values(), strict=True))
    means = [fsum(x)/len(x) for x in columns]
    scales = [sqrt(fsum((v-m)**2 for v in col)/len(col)) if min(col) != max(col) else 0.
              for m, col in zip(means, columns)]
    return {p: tuple((v-m)/s if s else 0. for v, m, s in zip(x, means, scales))
            for p, x in rows.items()}


def features(question, row, logits, docs):
    ids = ordered(row["dense"], RERANK)
    ce, cosine = row["ce"], dict(row["dense"])
    require(ce.keys() == logits.keys() == cosine.keys(), "Missing or extra candidate")
    index = Index({p: dict(title="", body=docs[p]["body"], links=[]) for p in ids})
    bm25 = dict(lexical(index, question))
    tokens = words(question)
    numeric = (" ".join(tokens) + " ").startswith(tuple(s + " " for s in NUMERIC))
    terms = set(tokens)
    require(terms, "Empty question")
    raw = {}
    for p in ids:
        body, title = docs[p]["body"], docs[p]["title"]
        values = logits[p]
        require(len(values) == len(spans(body)) > 0 and
                all(type(v) in (int, float) and isfinite(v) for v in [ce[p], *values]),
                "Invalid sentence scores")
        require(len(values) != 1 or values[0] == ce[p], "Single span score drift")
        body_tokens = words(body)
        raw[p] = (ce[p], cosine[p], bm25[p], max(values),
                  len(terms.intersection(words(title)))/len(terms),
                  len(terms.intersection(body_tokens))/len(terms), len(body_tokens),
                  int(numeric and any(c.isdigit() for c in body)))
    return raw


def panel_features(panel, docs):
    qs, records = questions(panel), pool(panel)
    sentence = load(OUT / f"{panel}-sentences.json")
    run = load(OUT / f"{panel}-run.json")
    require(qs.keys() == records.keys() == sentence.keys() and run["protocol"] == PROTOCOL
            and run["chunk"] == CHUNK and run["panel"] == panel, "Invalid observation set")
    lengths = [len(s) for row in sentence.values() for s in row.values()]
    timing = run["timing"]
    require(lengths.count(1) == timing["reused"] and sum(lengths) == timing["reused"] + timing["pairs"]
            and (panel != "reserve" or timing["baseline"]["pairs"] == RERANK * len(qs)),
            "Invalid score counts")
    return {k: features(qs[k], records[k], sentence[k], docs) for k in sorted(qs)}


def dot(a, b):
    return fsum(x*y for x, y in zip(a, b, strict=True))


def orders(raw, weights):
    ce, cosine, lexical_order, peak = [
        ranked({p: v[i] for p, v in raw.items()}) for i in range(4)]
    group = [{p: 1/(60+i) for i, p in enumerate(order, 1)}
             for order in (ce, cosine, lexical_order)]
    fusion = ranked({p: fsum(r[p] for r in group) for p in raw})
    blend = ranked({p: (v[0]+v[3])/2 for p, v in raw.items()})
    learned = ranked({p: dot(weights, x) for p, x in standardize(raw).items()})
    result = dict(zip(ARMS, (ce, cosine, lexical_order, fusion, peak, blend, learned), strict=True))
    require(all(len(order) == RERANK and set(order) == raw.keys() for order in result.values()),
            "Invalid permutation")
    return result


def fit(rows, gold):
    """Minimize pairwise logistic loss, with one equally sized block per query."""
    require(rows.keys() == gold.keys(), "Training keys differ")
    pairs = []
    for k in sorted(rows):
        ref = gold[k]
        if ref not in rows[k]:
            continue
        x = standardize(rows[k])
        require(len(x) == RERANK, "Partial training query")
        pairs.extend(tuple(a-b for a, b in zip(x[ref], x[p], strict=True))
                     for p in sorted(x) if p != ref)
    require(pairs, "No training pairs")
    weights = [0.] * len(FEATURES)
    for _ in range(120):
        gradient = [0.] * len(weights)
        for diff in pairs:
            prob = 1 / (1 + exp(dot(diff, weights)))
            for i, value in enumerate(diff):
                gradient[i] -= prob * value
        weights = [w - 0.25*(g/len(pairs) + 0.05*w) for w, g in zip(weights, gradient)]
    return dict(queries=len(pairs)//(RERANK-1), pairs=len(pairs), features=list(FEATURES),
                weights=[round(w, 9) for w in weights])


def train(training, write=False):
    _, gold = targets("old", catalog_for("old"))
    model = fit(training, gold)
    require(model["queries"] == 378, "Training set drift")
    freeze(OUT / "model.json", model, write)
    return model


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    check_inputs()
    rows = panel_features("old", load(OUT / "passages.json"))
    print(train(rows, parser.parse_args().write))
