"""Series 3.2. Pick five passages from a fixed twenty."""
from nq_200 import ROOT

OUT = ROOT / "results/nq_rerank"
CACHE = ROOT / "run/rerank"
PANELS = ("old", "fresh", "reserve")
ARMS = ("baseline", "dense", "bm25", "fusion", "sentence", "blend", "learned")
