"""EXP028 A2: assets manifest (hash, source, licence, eligibility, use). Harness venv; re-runnable; hashes are computed, not copied.   -> manifests/assets_manifest.json"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F401,F403

CK = D28 / "assets/frigid_ckpt"
EXT = DATA / "external_v2"


def git_sha(p):
    try:
        return subprocess.run(["git", "-C", str(p), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:
        return None


def entry(path, source, licence, eligibility, used_for, nc=False, hash_it=True, extra=None):
    p = Path(path)
    e = {"path": str(p), "exists": p.exists(), "source": source, "licence": licence, "non_commercial": nc, "eligibility": eligibility, "used_for": used_for}
    if p.exists() and p.is_file():
        e["bytes"] = p.stat().st_size
        if hash_it:
            e["sha256"] = sha256(p)
    if extra:
        e.update(extra)
    return e


def main():
    A = {}
    A["frigid_code"] = entry(EXT / "code/FRIGID/LICENSE/license_code.txt", "https://github.com/coleygroup/frigid (local clone; README names the Zenodo release)", "Apache-2.0 (README)",
                             "open, public training code (scripts/train.py + configs)", "decoder, MIST encoder code, benchmark", hash_it=True, extra={"git_head": git_sha(EXT / "code/FRIGID")})
    A["zenodo_19685145_tarball"] = entry(D28 / "assets/zenodo_19685145/frigid_pretrained_checkpoints.tar.gz", "https://zenodo.org/records/19685145 (created 2026-04-21)", "CC-BY-NC-4.0 (Zenodo metadata)",
                                         "open (NC allowed since the host's Oct 17 statement) + public training code => G-A allowed (DECISIONS 1)", "source of DLM.ckpt / mist_*.pt / iceberg_*.ckpt", nc=True,
                                         extra={"md5_expected": "1059c193b5f3dd7034079076e943389b"})
    for f, use in (("DLM.ckpt", "G-A decoder (FRIGID-base, 520,000 steps), starting point of G-B"), ("mist_msg.pt", "A6a sanity run only (released MIST-MSG); never used for G1"),
                   ("mist_canopus.pt", "not used"), ("checkpoints/iceberg/iceberg_msg_model1.ckpt", "optional B5 only (MassSpecGym-trained ICEBERG)"),
                   ("checkpoints/iceberg/iceberg_msg_model2.ckpt", "optional B5 only"), ("checkpoints/iceberg/iceberg_canopus_model1.ckpt", "not used"),
                   ("checkpoints/iceberg/iceberg_canopus_model2.ckpt", "not used")):
        A[f] = entry(CK / f, "Zenodo 19685145", "CC-BY-NC-4.0", "see tarball", use, nc=True)
    A["dlm_inference.ckpt"] = entry(D28 / "assets/dlm_inference.ckpt", "stripped copy of DLM.ckpt (optimizer / loop state removed; state_dict tensor hash 59cbb5c21efbc671 before and after)",
                                    "CC-BY-NC-4.0", "derived", "Kaggle stage asset (G-A)", nc=True)
    snap = DATA / "CASMI_Experiment_028/hf_home/hub/models--datamol-io--safe-gpt/snapshots/3d5fa0988383e898d5ac5db7cd52bf715bc37061"
    A["safe_gpt_tokenizer"] = entry(snap / "tokenizer.json", "https://huggingface.co/datamol-io/safe-gpt @ 3d5fa0988383e898d5ac5db7cd52bf715bc37061", "Apache-2.0 (model card)", "open", "SAFE tokenizer of the decoder")
    A["safe_gpt_dataset"] = {"source": "https://huggingface.co/datasets/datamol-io/safe-gpt", "licence": "Apache-2.0 (dataset card)", "used_for": "FRIGID-base pretraining corpus only (not downloaded here)",
                             "note": "pretraining structures cannot be checked against the evaluation identities (DECISIONS 1)"}
    A["massspecgym_1_5"] = entry(MSG_TSV, "external_v2/massspecgym (MassSpecGym 1.5)", "code MIT; data per its card (host-permitted, CI-020)", "host: MassSpecGym and permissive models trained on it are allowed",
                                 "MIST-ours training (train fold), G-MSG (test fold), token model (A6a)")
    A["train_parquet"] = entry(TRAIN_PARQUET, "competition data (release-9423f90ec08b941a)", "competition data; host: treat as open source", "fine", "MIST-ours training spectra, G-HOLD, decoder-corpus structures")
    A["packed_meta"] = entry(PACKED_META, "EXP015 harness derived table", "ours", "fine", "official keys / harmonised adducts / flags per train row")
    A["harness_structures"] = entry(STRUCTS, "EXP015 harness derived table", "ours", "fine", "folds, structure SMILES")
    A["exp027_proxy_sets"] = {"path": str(PROXY27), "source": "EXP027 Part Q (ours)", "licence": "ours", "used_for": "G-ABS, G-NPX (read-only copies in evalsets/)",
                              "sha256": {f: sha256(PROXY27 / f) for f in ("cat2abs/test.parquet", "cat2abs/labels.parquet", "npx/test.parquet", "npx/labels.parquet", "exclusion_keys.json")}}
    A["coconut_2026"] = entry(EXT / "coconut_latest/coconut_csv-10-2026.zip", "https://coconut.naturalproducts.net (2026-10 release)", "CC0", "explicitly allowed", "decoder corpus via the EXP015 universe flags")
    A["lotus"] = entry(EXT / "lotus_frozen/validated_referenced_structure_organism_pairs.tsv.gz", "LOTUS frozen release", "CC0", "fine", "decoder corpus via the universe flags")
    A["npatlas"] = entry(EXT / "npatlas/NPAtlas_download.tsv", "https://www.npatlas.org", "CC BY 4.0", "fine (attribution)", "decoder corpus via the universe flags")
    A["universe_v1"] = entry(A15 / "universe_v1/universe.parquet", "EXP015 universe (PubChem CC0, COCONUT 2026, LOTUS, NPAtlas, PubChemLite)", "CC0 / CC BY", "fine; PubChem and COCONUT explicitly allowed",
                             "decoder corpus (np / pubchemlite / rand sources), novelty filter at the stage")
    A["python_environment"] = json.loads((MAN / "env.json").read_text()) if (MAN / "env.json").exists() else "see env.json"
    A["not_used"] = ["v4g bundle", "FPNet logits", "ranker features", "sanpier checkpoint", "NIST data or weights", "SIRIUS / CSI:FingerID", "METLIN", "HMDB", "DSSTox", "DiffMS weights", "visible test IDs / structures"]
    A["flags"] = {"non_commercial": [k for k, v in A.items() if isinstance(v, dict) and v.get("non_commercial")]}
    write_json(MAN / "assets_manifest.json", A)
    print(json.dumps(A["flags"]), "entries", len(A))


if __name__ == "__main__":
    main()
