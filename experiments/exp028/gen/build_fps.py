"""EXP028 B1 data: packed Morgan fingerprints (radius 2, 4096 bits) of prep/identities.parquet -> prep/fingerprints_packed.npy (FRIGID venv)."""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mist_data as MD
ident = pd.read_parquet(MD.D28 / "prep/identities.parquet")
bad = MD.build_fingerprints(ident, MD.D28 / "prep/fingerprints_packed.npy")
print("identities", len(ident), "bad", len(bad), flush=True)
if bad:
    pd.Series(bad).to_csv(MD.D28 / "prep/fingerprints_bad.csv", index=False)
