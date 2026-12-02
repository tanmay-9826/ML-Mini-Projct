"""Generate the clearly-labelled synthetic starter interaction data."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cinematch.data import generate_demo_interactions

if __name__ == "__main__":
    output = ROOT / "data" / "sample_ratings.csv"
    frame = generate_demo_interactions()
    frame.to_csv(output, index=False)
    print(f"Wrote {len(frame):,} synthetic demo interactions to {output}")
