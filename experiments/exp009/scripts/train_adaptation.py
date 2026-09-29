"""Bounded GLACIER contrastive adaptation on the frozen competition split."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import types
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import torch
from rdkit import Chem
from torch.utils.data import DataLoader

from casmi_exp009 import pygmtools_compat, torch_scatter_compat

ROOT = Path(__file__).resolve().parents[3]
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009")
SOURCE = PRIVATE / "sources/ms-pred"
DATA = PRIVATE / "adaptation/upstream"
CHECKPOINT = PRIVATE / "models/msg_glacier/best.ckpt"
OUTPUT = PRIVATE / "adaptation/training"
sys.modules.setdefault("torch_scatter", torch_scatter_compat)
sys.modules.setdefault("pygmtools", pygmtools_compat)
sys.modules.setdefault("rdkit.Chem.Draw", types.ModuleType("rdkit.Chem.Draw"))
sys.path.insert(0, str(SOURCE / "src"))

import pytorch_lightning as pl  # noqa: E402
import ms_pred.common as common  # noqa: E402
from ms_pred.glacier.dataset import IntenContrDataset, TreeProcessor  # noqa: E402
from ms_pred.glacier.joint_model import JointModel  # noqa: E402
from ms_pred.glacier.predict_smis_joint import _batch_to_device  # noqa: E402
from ms_pred.magma.fragmentation import FragmentEngine  # noqa: E402
from pytorch_lightning.callbacks import EarlyStopping, ModelCheckpoint, Timer  # noqa: E402


class FixedCandidateDataset(IntenContrDataset):
    def __init__(self, *args, decoys_by_identity: dict[str, list[str]], **kwargs):
        self.decoys_by_identity = decoys_by_identity
        super().__init__(*args, **kwargs)

    def generate_decoys(self, smiles):
        molecule = Chem.MolFromSmiles(smiles)
        identity = Chem.MolToInchiKey(molecule)[:14] if molecule is not None else ""
        return list(self.decoys_by_identity.get(identity, ()))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def make_dataset(frame, magma_path, magma_map, processor, decoys):
    return FixedCandidateDataset(
        frame,
        magma_h5=magma_path,
        magma_map=magma_map,
        root_encode="graphormer",
        embed_elem_group=True,
        tree_processor=processor,
        datatype="HDF5",
        num_workers=0,
        num_decoys=5,
        all_decoy_nums=5,
        fix_decoys=True,
        decoys_by_identity=decoys,
    )


def restore_trainable_parameters(model, trainable_names: set[str]) -> None:
    """Undo the freeze performed by the checkpoint prediction helper."""
    for name, parameter in model.named_parameters():
        parameter.requires_grad_(name in trainable_names)
    restored = {name for name, parameter in model.named_parameters() if parameter.requires_grad}
    if restored != trainable_names:
        raise RuntimeError("Failed to restore the checkpoint's trainable parameter set")


def filter_fragmentable_decoys(decoys_by_identity: dict[str, list[str]]):
    """Remove decoys unsupported by the upstream fixed-width bond representation."""
    compatible: dict[str, bool] = {}
    filtered: dict[str, list[str]] = {}
    removed = 0
    for identity, smiles_values in decoys_by_identity.items():
        kept = []
        for smiles in smiles_values:
            if smiles not in compatible:
                try:
                    FragmentEngine(
                        mol_str=smiles,
                        mol_str_type="smiles",
                        mol_str_canonicalized=True,
                    )
                    compatible[smiles] = True
                except (IndexError, ValueError):
                    compatible[smiles] = False
            if compatible[smiles]:
                kept.append(smiles)
            else:
                removed += 1
        filtered[identity] = kept
    audit = {
        "unique_decoys_checked": len(compatible),
        "decoy_assignments_removed": removed,
        "identities_without_decoys_after_filter": sum(not values for values in filtered.values()),
    }
    return filtered, audit


def main() -> None:
    pl.seed_everything(41, workers=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    labels = pd.read_csv(DATA / "labels.tsv", sep="\t")
    split = pd.read_csv(DATA / "splits/split.tsv", sep="\t")
    fold = dict(split[["spec", "fold_0"]].values)
    train_frame = labels[labels.spec.map(fold) == "train"].copy()
    val_frame = labels[labels.spec.map(fold) == "val"].copy()
    fixed = json.loads((PRIVATE / "adaptation/fixed_negatives.json").read_text())
    decoys, fragmentability_audit = filter_fragmentable_decoys(fixed["decoys"])
    magma_path = DATA / "magma_outputs/magma_tree_with_inten.hdf5"
    magma_h5 = common.HDF5Dataset(magma_path)
    magma_map = {Path(name).stem: name for name in magma_h5.get_all_names()}
    magma_h5.close()
    model = JointModel.load_from_checkpoint(CHECKPOINT, map_location="cpu")
    trainable_names = {name for name, parameter in model.named_parameters() if parameter.requires_grad}
    if not trainable_names:
        raise RuntimeError("Warm-start checkpoint has no trainable parameters")
    model.lr = 1e-5
    model.step = 0
    processor = TreeProcessor(
        pe_embed_k=model.pe_embed_k,
        root_encode="graphormer",
        embed_elem_group=model.embed_elem_group,
        multi_hop_max_dist=model.multi_hop_max_dist,
    )
    train_data = make_dataset(train_frame, magma_path, magma_map, processor, decoys)
    val_data = make_dataset(val_frame, magma_path, magma_map, processor, decoys)
    assert train_data.spec_names and val_data.spec_names
    loader_args = dict(
        batch_size=4,
        num_workers=4,
        collate_fn=train_data.get_collate_fn(),
        persistent_workers=True,
        multiprocessing_context="fork",
    )
    train_loader = DataLoader(train_data, shuffle=True, **loader_args)
    val_loader = DataLoader(val_data, shuffle=False, **loader_args)

    # Required pre-fit forward equivalence: compare two independent loads on one
    # frozen target batch before either model sees an optimizer.
    batch = next(iter(val_loader))["targ"]
    batch = _batch_to_device(batch, "cuda:0")
    reference = JointModel.load_from_checkpoint(CHECKPOINT, map_location="cuda:0").eval()
    candidate = model.to("cuda:0").eval()
    with torch.inference_mode():
        expected = reference.predict_inten_frag_batch_sparse(batch, sparse_k=32)
        observed = candidate.predict_inten_frag_batch_sparse(batch, sparse_k=32)
    for key in ("masses", "intens", "counts"):
        assert torch.equal(torch.as_tensor(expected[key]), torch.as_tensor(observed[key])), key
    del reference, expected, observed, batch
    torch.cuda.empty_cache()
    restore_trainable_parameters(model, trainable_names)
    model.train()

    every_epoch = ModelCheckpoint(
        dirpath=OUTPUT / "epochs", filename="epoch-{epoch:02d}",
        save_top_k=-1, every_n_epochs=1, save_on_train_epoch_end=True,
    )
    best = ModelCheckpoint(
        dirpath=OUTPUT / "best", filename="best", monitor="val_loss",
        mode="min", save_top_k=1, save_last=True,
    )
    trainer = pl.Trainer(
        accelerator="gpu",
        devices=1,
        max_epochs=10,
        accumulate_grad_batches=4,
        gradient_clip_val=5,
        gradient_clip_algorithm="value",
        callbacks=[every_epoch, best, EarlyStopping("val_loss", patience=3, mode="min"),
                   Timer(duration="00:05:45:00", interval="step")],
        default_root_dir=OUTPUT,
        logger=False,
        enable_progress_bar=True,
        num_sanity_val_steps=0,
        deterministic=True,
    )
    started = time.perf_counter()
    trainer.fit(model, train_loader, val_loader)
    elapsed = time.perf_counter() - started
    best_path = Path(best.best_model_path)
    if not best_path.exists():
        raise RuntimeError("Training ended without a best validation checkpoint")
    if sha256(best_path) == sha256(CHECKPOINT):
        raise RuntimeError("Adapted checkpoint is byte-identical to G")
    receipt = {
        "completed_utc": datetime.now(timezone.utc).isoformat(),
        "slurm_job_id": os.environ.get("SLURM_JOB_ID"),
        "source_checkpoint_sha256": sha256(CHECKPOINT),
        "best_checkpoint": str(best_path),
        "best_checkpoint_sha256": sha256(best_path),
        "best_val_loss": float(best.best_model_score),
        "epochs_completed": trainer.current_epoch,
        "wall_seconds": elapsed,
        "train_rows_available": len(train_frame),
        "validation_rows_available": len(val_frame),
        "train_trees": len(train_data),
        "validation_trees": len(val_data),
        "learning_rate": 1e-5,
        "microbatch": 4,
        "gradient_accumulation": 4,
        "effective_batch": 16,
        "trainable_parameters": sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad),
        "negative_audit": fixed["audit"],
        "fragmentability_audit": fragmentability_audit,
        "torch": torch.__version__,
        "gpu": torch.cuda.get_device_name(0),
    }
    (OUTPUT / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
