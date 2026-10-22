"""EXP023: the visible-fixture dump for the fast-commit fixtures: R + engines + analogues of the dump run on the visible fixture (no labels, nothing hidden, never used as predictions: the stage output on it
only becomes the fast-path fixture CSVs, exactly as in EXP022). Writes DEV/visible/{test.parquet, sample_submission.csv, dump.pkl}."""
import pickle
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_common as C  # noqa: E402
import finalize_dev_dump as F  # noqa: E402

root = C.D23 / "runs/inputs_visible/competition"
out = C.DEV / "visible"
out.mkdir(parents=True, exist_ok=True)
shutil.copyfile(root / "test.parquet", out / "test.parquet")
shutil.copyfile(root / "sample_submission.csv", out / "sample_submission.csv")
pickle.dump(F.load_run_dump("obsVis"), open(out / "dump.pkl", "wb"))
print("visible dump written", out)
