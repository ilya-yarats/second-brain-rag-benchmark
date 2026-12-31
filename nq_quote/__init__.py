"""Fourth Natural Questions experiment. Shared local paths."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/nq_quote"
CACHE = ROOT / "run/q4"
