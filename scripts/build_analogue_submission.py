"""Build one public-leaderboard submission from the pinned raw fingerprint scorer.

This consumes only the official test interface, validated P0 candidates, and the
pinned public fingerprint checkpoint.  Test labels are never read (they are not
released).  The output is an ignored run artifact; its hash and command are
recorded in the stage-style submission manifest by the caller.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from casmi_exp001.analogue import _features, _logits, _model, _pool, _rank
from casmi_exp001.adducts import AdductError, neutral_mass_from_precursor_mz
from casmi_exp001.util import sha256_file


def paths(root: Path) -> tuple[Path, Path]:
    data=json.loads((root/'manifests/data_manifest.json').read_text())
    test=sample=None
    for row in data['records']:
        if row['role']=='dummy_test_interface_only': test=Path(row['path'])
        if row['role']=='submission_interface_only': sample=Path(row['path'])
    if not test or not sample: raise RuntimeError('Validated test/sample interface paths missing')
    return test,sample

def p0_smiles(root: Path) -> dict[str,str]:
    splits=json.loads((root/'manifests/splits_manifest.json').read_text())
    table=pq.read_table(splits['p0_source_snapshot'],columns=['identity','canonical_tautomer_smiles'])
    result={}
    for row in table.to_pylist():
        if row['canonical_tautomer_smiles'] and row['identity'] not in result:
            result[str(row['identity'])]=str(row['canonical_tautomer_smiles'])
    return result

def main() -> int:
    ap=argparse.ArgumentParser(); ap.add_argument('--root',type=Path,required=True); ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args(); root=args.root.resolve(); test_path,sample_path=paths(root)
    test=pq.read_table(test_path).to_pandas(); sample=pd.read_csv(sample_path)
    if set(sample.columns)!={'molecule_id','smiles'} or sample.molecule_id.duplicated().any(): raise RuntimeError('Unexpected sample submission contract')
    pool,asset_hashes=_pool(root); model,device,model_info=_model(root,pool.nbits)
    rows=[]
    for number,row in enumerate(test.itertuples(index=False)):
        rows.append({'identity':f'{row.molecule_id}::{number}','query_source':'__official_test__','precursor_mz':row.precursor_mz,'adduct':row.adduct,'ms2_mzs':row.ms2_mzs,'ms2_normalized_intensities':row.ms2_normalized_intensities,'collision_energy_ev':row.collision_energy_ev,'ionization_mode':row.ionization_mode,'instrument_type':row.instrument_type,'molecule_id':str(row.molecule_id)})
    logits=_logits(model,device,rows); smiles=p0_smiles(root); predictions={}; diagnostics=[]
    for molecule,group in pd.DataFrame(rows).groupby('molecule_id',sort=False):
        group_rows=group.to_dict('records'); vector=np.mean([logits[r['identity']] for r in group_rows],axis=0)
        supported=[]
        for row in group_rows:
            try:
                neutral_mass_from_precursor_mz(float(row['precursor_mz']),row['adduct']); supported.append(row)
            except (AdductError,TypeError,ValueError): pass
        if supported:
            row=supported[0]; feature_row={**row,'identity':str(molecule)}
            features,identities,diagnostic=_features(feature_row,vector,pool,{})
            ranked=_rank(features[:,0] if len(features) else np.empty(0),identities)
            values=[smiles[x] for x in ranked if x in smiles]
        else:
            diagnostic={'mass_status':'no_supported_adduct','window_candidates':0}; values=[]
        # Preserve exactly 25 positional slots. CCO is valid syntax only for unavailable slots.
        values=(values+['CCO']*25)[:25]
        predictions[str(molecule)]=';'.join(values)
        diagnostics.append({'molecule_id':str(molecule),'n_spectra':len(group_rows),**diagnostic,'n_nonfallback':sum(x!='CCO' for x in values)})
    submission=sample[['molecule_id']].copy(); submission['smiles']=submission.molecule_id.map(predictions)
    if submission.smiles.isna().any() or len(submission)!=len(sample) or submission.molecule_id.duplicated().any(): raise RuntimeError('Submission alignment failure')
    if not (submission.smiles.str.split(';').map(len)==25).all(): raise RuntimeError('Submission must provide exactly 25 slots')
    args.output.parent.mkdir(parents=True,exist_ok=True); submission.to_csv(args.output,index=False)
    manifest={'scope':'one raw pretrained fingerprint submission; no test labels, no local test score, no reranker','test_rows':len(test),'test_molecules':len(submission),'output':str(args.output),'output_sha256':sha256_file(args.output),'assets_sha256':asset_hashes,'model':model_info,'diagnostics':{'unsupported_molecule_masses':sum(x['n_nonfallback']==0 for x in diagnostics),'minimum_nonfallback':min(x['n_nonfallback'] for x in diagnostics),'maximum_nonfallback':max(x['n_nonfallback'] for x in diagnostics)}}
    manifest_path=args.output.with_suffix('.manifest.json'); manifest_path.write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n'); print(json.dumps(manifest,sort_keys=True)); return 0
if __name__=='__main__': raise SystemExit(main())
