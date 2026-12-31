"""Series 2 final comparison and offline replay."""
from nq_200 import ROOT
OUT = ROOT / "results/nq_final"
CACHE = ROOT / "run/v2"
SEARCH = ROOT / "results/nq_search"
DEV = ROOT / "results/nq_quote"
METHODS = ("bm25", "dense", "hybrid", "bm25_ce", "dense_ce", "hybrid_ce")
ARMS = ("baseline", "search", "check", "combined")
