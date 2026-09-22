import importlib.util
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "verify_exp003_submission_parity.py"
SPEC = importlib.util.spec_from_file_location("exp003_submission_parity", SCRIPT)
assert SPEC and SPEC.loader
parity = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(parity)


def test_parity_requires_order_and_full_rank_equivalence(tmp_path) -> None:
    local = tmp_path / "local.csv"; kaggle = tmp_path / "kaggle.csv"
    local.write_text("molecule_id,smiles\na,a;b\nb,c\n")
    kaggle.write_text("molecule_id,smiles\na,a;b\nb,c\n")
    assert parity.compare(local, kaggle)["ranked_smiles_exact"]
    kaggle.write_text("molecule_id,smiles\na,b;a\nb,c\n")
    assert not parity.compare(local, kaggle)["ranked_smiles_exact"]
