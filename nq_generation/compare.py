"""Compare the two offline development runs independently of the scored split."""
import json
import re
from statistics import median

from nq_200 import load, require
from nq_200.score import percentiles
from . import OUT
from .design import development_inputs
from .device import sha


def compare(left, right):
    require(left["messages"] == right["messages"] == sha(development_inputs()) and
            left["packages"] == right["packages"], "Different prompts or software")
    result = {}
    for model in ("reader", "reader3"):
        measurements = [dev["runs"][model] for dev in (left, right)]
        require(all(len(r) == 3 for r in measurements), "Expected three repetitions")
        rows = measurements[0] + measurements[1]
        require(all(len(r["ms"]) == 12 and abs(sum(r["ms"])-r["batch_ms"]) < 0.001
                    and min(r["ms"]) > 0 and r["peak"] > 0 for r in rows), "Bad timing")
        same = {f: len({r[f] for r in rows}) == 1 for f in ("rendered", "tokens", "raw")}
        summary = {}
        for label, series in zip(("mac13", "mac16"), measurements):
            summary[label] = dict(batch_ms=median(r["batch_ms"] for r in series),
                                  peak=max(r["peak"] for r in series),
                                  calls=percentiles([t for r in series for t in r["ms"]]))
        reduction = 1 - summary["mac16"]["batch_ms"]/summary["mac13"]["batch_ms"]
        result[model] = dict(same=same, reduction=reduction, **summary)

    def swap(dev):
        def used(key):
            return float(re.search(r"used\s*=\s*(\d+\.\d+)M", dev[key])[1])
        return round(used("swap_after") - used("swap_before"), 2)

    return dict(measurements=result, swap_change_mib=[swap(left), swap(right)],
                timing_gate=all(all(v["same"].values()) and v["reduction"] >= .20
                                for v in result.values()))


if __name__ == "__main__":
    print(json.dumps(compare(load(OUT / "mac13.json"), load(OUT / "mac16.json")), indent=2))
