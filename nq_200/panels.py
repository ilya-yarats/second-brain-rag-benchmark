"""Make adjacent-section controls and shuffle blind evidence packets."""
import argparse
import json
from collections import defaultdict

from . import CACHE, OUT, fingerprint, freeze, load, require
from .retrieve import check_inputs
from .run import check_results, generation_inputs, jobs, verification_inputs


def neighbors(docs, cases):
    articles = defaultdict(list)
    for pid, doc in docs.items():
        for loc in doc["locators"]:
            articles[loc["url"]].append((pid, loc))
    result = {}
    for k in sorted(cases)[:20]:
        _, _, original, cited = cases[k]
        loc = cited["locators"][0]
        nearby = [(abs(l["tokens"][0] - loc["tokens"][0]), l["candidate"], pid, l)
                  for pid, l in articles[loc["url"]]
                  if pid != original and abs(l["section"] - loc["section"]) == 1]
        if nearby:
            _, _, pid, alt = min(nearby)
            result[k] = dict(pid=pid, doc=dict(body=docs[pid]["body"], title=alt["title"],
                                              locators=[alt]))
    return result


def blinded(inputs):
    panel, mapping = {}, {}
    for k, msg in inputs.items():
        body = json.loads(msg[1]["content"])
        code = fingerprint(["blind-nq200", body])[:12]
        require(code not in panel or panel[code] == body, "Blind key collision")
        panel[code], mapping[k] = body, code
    return panel, mapping


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    check_results(load("generation.json"), generation_inputs(), "reader")
    _, corpus = check_inputs()
    controls = neighbors(corpus, jobs())
    freeze(OUT / "neighbors.json", controls, args.write)
    packet, _ = blinded(verification_inputs())
    freeze(CACHE / "blind.json", packet, args.write)
    print(f"{len(jobs())} eligible, {len(controls)} adjacent, {len(packet)} blind readings per pass")
