# B4: MSG GLACIER forward-model scorer

Script: experiments/exp015/scripts/b4_glacier_score.py (`--pairs --obs --out [--batch --workers --ce-mode]`).

Checkpoint: /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/models/msg_glacier/best.ckpt
SHA256: 5a47cecca707d3abd5a49c7dbac99d100aa2a586d5d4f848f1e8e35140d7db11 (MassSpecGym-trained, not NIST)

## Invocation
- Python: EXP009 env `CASMI_Experiment_001/.uv-analogue/bin/python` with
  PYTHONPATH=<exp009>/compat:<exp009>:/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/deps
  (ms-pred source is added by the script from CASMI_Experiment_009/sources/ms-pred/src; torch_scatter/pygmtools
  replaced by exp009 compat shims). Example sbatch: tmp/b4_test/run.slurm under the exp015 data dir.
- Per unique (RDKit-canonical SMILES, adduct): GraphormerFeatDataset entries at CE 10, 20, 40 eV, instrument "Orbitrap";
  `JointModel.predict_inten_frag_batch_sparse(sparse_k=200)` gives up to 200 (m/z, intensity) peaks (m/z already includes the adduct).
  Same call path as exp009 glacier_runtime._predict. Collision energy conditions the model.
- Score per (qid,key): mean over the qid's supported observed spectra of entropy_sim(prep(pred), prep(obs), tol=0.02);
  per spectrum, `--ce-mode max` (default, as exp009) takes the best of the 3 CE predictions; `nearest` uses the nearest CE bin if ce_ev is finite.
- Candidates failing RDKit parse / >100 heavy atoms / elements outside ms-pred VALID_ATOM_NUM get score NaN, n_scored 0.

## Supported adducts (script restricts to positive mode)
[M+H]+, [M+Na]+, [M+K]+, [M+NH4]+ (=[M+H3N+H]+, [M+NH3+H]+), [M-H2O+H]+ (=[M+H-H2O]+), [M]+, [M+H-2H2O]+, [M+H-NH3]+, [M+H-CH2O2]+ (+ "1+" spellings).
The ms-pred embedding also has negative slots ([M-H]- etc.) but MassSpecGym is positive-only, so they are skipped (counted in n_obs, not n_scored).
Observed spectra with other adducts are skipped.

## Test (tmp/b4_test): 20 MassSpecGym *test-fold* [M+H]+ spectra, true + 5 same-formula decoys
True ranked above decoy 94% of pairs (chance 50%), top-1 17/20 (chance 17%); mean rank 1.3 of 6.
Throughput: ~38 (smiles,adduct) predictions/s (3 CEs each) incl. model load on small job; ~29 pairs/s end to end; peak GPU 0.33 GiB.
Caveat: tiny sample; throughput measured on a small batch only.
