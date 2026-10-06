import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np, pandas as pd, pytest
from casmi_harness.identity import official_key
from casmi_harness.adducts import mz_from_neutral
from rdkit import Chem
from rdkit.Chem import Descriptors, rdMolDescriptors

SMI = ["CCO", "CCCO", "CC(C)O", "CCCCO", "CC(=O)O", "CCC(=O)O", "c1ccccc1O", "c1ccccc1N", "CC(N)C(=O)O", "OC(=O)CCC(N)C(=O)O",
       "c1ccc2ccccc2c1", "CC(=O)Oc1ccccc1C(=O)O", "OC1CCCCC1", "CC(C)Cc1ccc(C(C)C(=O)O)cc1", "Cn1cnc2c1c(=O)n(C)c(=O)n2C", "OCC1OC(O)C(O)C(O)C1O",
       "c1ccc2[nH]ccc2c1", "CCN(CC)CC", "NC(=O)c1ccccn1", "CC1=CC(=O)c2ccccc2C1=O", "COc1ccc(CC=C)cc1O", "CCCCCCCC(=O)O", "OC(=O)c1ccccc1O", "CC(C)=CCO",
       "OC(=O)C=Cc1ccccc1", "c1ccc(cc1)C(=O)c1ccccc1", "CC12CCC3C(CCc4cc(O)ccc34)C1CCC2O", "Oc1ccc2ccccc2c1", "CCOC(=O)C", "NCCc1ccc(O)cc1",
       "CC(=O)NC1=CC=C(O)C=C1", "OC(=O)CC(O)(CC(O)=O)C(O)=O", "C1CCC(CC1)NC1CCCCC1", "CN1CCC[C@H]1c1cccnc1", "COC(=O)c1ccccc1", "O=C1CCCCC1", "CC(C)(C)c1ccccc1",
       "c1ccc(Cc2ccccc2)cc1", "OC(=O)c1ccncc1", "CCCCN"]

@pytest.fixture(autouse=True)
def _wide_query_mass(monkeypatch):
    from casmi_harness import design
    monkeypatch.setattr(design, "QUERY_MASS", (0.0, 5000.0))

@pytest.fixture(scope="session")
def fx(tmp_path_factory):
    d = tmp_path_factory.mktemp("fx"); rng = np.random.default_rng(0)
    rows, mz_flat, in_flat, off = [], [], [], [0]
    st_rows, uni_rows = [], []
    for i, s in enumerate(SMI):
        mol = Chem.MolFromSmiles(s); M = Descriptors.ExactMolWt(mol); key = official_key(s)
        stripped = Chem.MolToSmiles(mol, isomericSmiles=False)
        st_rows.append(dict(key=key, smiles=stripped, formula=rdMolDescriptors.CalcMolFormula(mol), mass=M, n_frag=1, np_like=True, np_db_member=True,
            fold_scaffold=i % 5, fold_key=i % 5, twin=None, n_query_spectra=6, n_query_sources=3, query_source=["train/gnps", "train/massbank", "train/enveda-np-examples"][i % 3],
            query_sources="", panel="HOST" if i % 2 == 0 else "EXT", first_cid=1000.0 + i * 10, in_coconut_2021=i < 20, in_coconut_2022=i < 20, in_lotus_2022=False, in_npatlas=False,
            npatlas_year=np.nan, in_coconut_2026=True, np_likeness=1.0, scaffold="", has_timstof=False, is_np_examples=False, n_spectra=6, sources=""))
        uni_rows.append(dict(key=key, smiles=stripped, formula=st_rows[-1]["formula"], mass=M, n_frag=1, charge=0, first_cid=1000.0 + i * 10, n_cids=1, pmid=i, patent=0, sid=1,
            in_pubchem=True, in_coconut_2026=True, in_coconut_2022=i < 20, in_coconut_2021=i < 20, in_lotus_2022=False, in_npatlas=False, npatlas_year=np.nan, in_pubchemlite=False,
            has_spectra=True, n_spectra=6))
        base_mz = np.sort(rng.uniform(15, M + 1, 12)); base_it = rng.uniform(0.1, 1, 12)
        for dcy in range(6):
            d_ = dict(uni_rows[-1]); d_.update(key=("DECOY%02d%06d" % (dcy, i))[:14].ljust(14, "X"), mass=M * (1 + (dcy - 3) * 1e-6), has_spectra=False, n_spectra=0, pmid=0, in_coconut_2026=False, smiles="C")
            uni_rows.append(d_)
        for src in ["train/gnps", "train/massbank", "train/enveda-np-examples"]:
            for k in range(2):
                n = 12; mz = base_mz + rng.normal(0, 0.001, n); it = base_it * rng.uniform(0.9, 1.0, n)
                rows.append(dict(spec_id=f"{i}:{src}:{k}", source=src, official_key=key, formula="", neutral_mass=M, polarity=1, adduct="[M+H]+", instrument_class="QTOF",
                    precursor_mz=mz_from_neutral(M, "[M+H]+"), ce_ev=30.0, adduct_err_ppm=0.0, adduct_alt="", flag_adduct_bad=False, flag_isf=False, flag_dup_conflict=False,
                    peak_hash=f"h{i}{src}{k}", shipped_key14=key))
                mz_flat.append(mz); in_flat.append(it); off.append(off[-1] + n)
    pdir = d / "packed"; pdir.mkdir()
    pd.DataFrame(rows).to_parquet(pdir / "meta.parquet")
    np.save(pdir / "mz.npy", np.concatenate(mz_flat)); np.save(pdir / "inten.npy", np.concatenate(in_flat).astype(np.float32)); np.save(pdir / "off.npy", np.array(off))
    uni = pd.DataFrame(uni_rows).sort_values("mass").reset_index(drop=True); uni.to_parquet(d / "universe.parquet")
    pd.DataFrame(st_rows).to_parquet(d / "structures.parquet")
    from casmi_harness.packed import Packed
    from casmi_harness.universe import Universe
    from casmi_harness.dataset import Dataset
    ds = Dataset(Packed(str(pdir)), Universe(str(d / "universe.parquet")), str(d / "structures.parquet"))
    return dict(ds=ds, dir=d)
