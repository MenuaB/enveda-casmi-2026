#!/usr/bin/env python3
"""Structure universe v1: one row per official key. Needs pubchem_keys/, np_keys/, np_src_rows.parquet, spectra_v1/keymap + shards."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))
import duckdb
from casmi_harness import paths
A, E = paths.ART, paths.EXT
PROV = os.environ.get("PROVISIONAL") == "1"   # development universe from whatever PubChem chunks exist; counts skipped
OUT = paths.UNIVERSE + ("_prov" if PROV else ""); os.makedirs(OUT, exist_ok=True)
con = duckdb.connect(A + "/tmp/universe.duckdb"); con.execute("PRAGMA threads=%s; PRAGMA memory_limit='200GB'; PRAGMA temp_directory='%s/tmp/duck'" % (os.environ.get("SLURM_CPUS_PER_TASK", 32), A))
t0 = time.time()
def log(m): print(f"[{time.time()-t0:6.0f}s] {m}", flush=True)
def tsv(f, cols):
    return f"read_csv('{f}', delim='\t', header=false, columns={cols}, quote='', escape='', parallel=true)"
con.execute(f"CREATE OR REPLACE TABLE pc AS SELECT cid, key, smiles, formula, mass, n_frag, charge FROM read_parquet('{A}/pubchem_keys/*.parquet') WHERE key IS NOT NULL"); log("pc loaded")
print(con.execute("select count(*), count(distinct key) from pc").fetchall(), flush=True)
if PROV:
    for t_ in ("c_pmid", "c_pat", "c_sid"): con.execute(f"CREATE OR REPLACE TABLE {t_} AS SELECT 0::BIGINT cid, 0::BIGINT n WHERE false")
    con.execute("CREATE OR REPLACE TABLE c_date AS SELECT 0::BIGINT cid, NULL::DATE d WHERE false")
else:
  con.execute(f"CREATE OR REPLACE TABLE c_pmid AS SELECT cid, count(distinct pmid) n FROM {tsv(E+'/pubchem_CID-PMID/CID-PMID.gz', \"{'cid':'BIGINT','pmid':'BIGINT','c':'BIGINT'}\")} GROUP BY cid"); log("pmid")
  con.execute(f"CREATE OR REPLACE TABLE c_pat AS SELECT cid, count(distinct pid) n FROM {tsv(E+'/pubchem_CID-Patent/CID-Patent.gz', \"{'cid':'BIGINT','pid':'VARCHAR'}\")} GROUP BY cid"); log("patent")
  con.execute(f"CREATE OR REPLACE TABLE c_sid AS SELECT cid, count(distinct sid) n FROM {tsv(E+'/pubchem_CID-SID/CID-SID.gz', \"{'cid':'BIGINT','sid':'BIGINT','c':'VARCHAR'}\")} GROUP BY cid"); log("sid")
  con.execute(f"CREATE OR REPLACE TABLE c_date AS SELECT cid, try_cast(d as DATE) d FROM {tsv(E+'/pubchem_CID-Date/CID-Date.gz', \"{'cid':'BIGINT','d':'VARCHAR'}\")}"); log("date")
con.execute("""CREATE OR REPLACE TABLE pcu AS
 SELECT key, arg_min(smiles, cid) smiles, arg_min(formula, cid) formula, arg_min(mass, cid) mass, arg_min(n_frag, cid) n_frag, arg_min(charge, cid) charge,
        min(cid) first_cid, count(*) n_cids,
        sum(coalesce(p.n,0)) pmid, sum(coalesce(t.n,0)) patent, sum(coalesce(s.n,0)) sid
 FROM pc LEFT JOIN c_pmid p USING(cid) LEFT JOIN c_pat t USING(cid) LEFT JOIN c_sid s USING(cid) GROUP BY key"""); log("pubchem aggregated")
con.execute("CREATE OR REPLACE TABLE pcu2 AS SELECT pcu.*, d first_date FROM pcu LEFT JOIN c_date ON c_date.cid = pcu.first_cid"); log("dates joined")
# NP sources
con.execute(f"""CREATE OR REPLACE TABLE npk AS SELECT cid uidx, key, smiles stripped, formula, mass, n_frag, charge FROM read_parquet('{A}/np_keys/*.parquet') WHERE key IS NOT NULL""")
con.execute(f"""CREATE OR REPLACE TABLE npf AS SELECT k.key,
   bool_or(r.src='coconut_2026') in_coconut_2026, bool_or(r.src='coconut_2022') in_coconut_2022, bool_or(r.src='coconut_2021') in_coconut_2021,
   bool_or(r.src='lotus_2022') in_lotus_2022, bool_or(r.src='npatlas') in_npatlas, min(CASE WHEN r.src='npatlas' THEN r.year END) npatlas_year,
   bool_or(r.src='pubchemlite') in_pubchemlite
 FROM read_parquet('{A}/np_src_rows.parquet') r JOIN npk k ON r.uidx = k.uidx GROUP BY k.key""")
con.execute("CREATE OR REPLACE TABLE npu AS SELECT key, any_value(stripped) smiles, any_value(formula) formula, any_value(mass) mass, any_value(n_frag) n_frag, any_value(charge) charge FROM npk GROUP BY key"); log("np sources")
# spectra-store structures
con.execute(f"""CREATE OR REPLACE TABLE spk AS SELECT official_key key, any_value(smiles) smiles, any_value(formula) formula, any_value(neutral_mass) mass, count(*) n_spectra
   FROM read_parquet('{paths.SPECTRA}/*.parquet') WHERE official_key IS NOT NULL AND filename NOT LIKE '%keymap%' GROUP BY official_key""", ) if False else None
con.execute(f"""CREATE OR REPLACE TABLE spk AS SELECT official_key key, any_value(smiles) smiles, any_value(formula) formula, any_value(neutral_mass) mass, count(*) n_spectra
   FROM read_parquet(['{paths.SPECTRA}/train_*.parquet','{paths.SPECTRA}/massbank.parquet'] ) WHERE official_key IS NOT NULL GROUP BY official_key"""); log("spectra keys")
con.execute("""CREATE OR REPLACE TABLE uni AS
 WITH allk AS (SELECT key FROM pcu2 UNION SELECT key FROM npu UNION SELECT key FROM spk)
 SELECT a.key,
   coalesce(p.smiles, n.smiles, s.smiles) smiles, coalesce(p.formula, n.formula, s.formula) formula, coalesce(p.mass, n.mass, s.mass) mass,
   coalesce(p.n_frag, n.n_frag, 1) n_frag, coalesce(p.charge, n.charge, 0) charge,
   p.first_cid, p.first_date, coalesce(p.n_cids,0) n_cids, coalesce(p.pmid,0) pmid, coalesce(p.patent,0) patent, coalesce(p.sid,0) sid,
   p.key IS NOT NULL in_pubchem,
   coalesce(f.in_coconut_2026,false) in_coconut_2026, coalesce(f.in_coconut_2022,false) in_coconut_2022, coalesce(f.in_coconut_2021,false) in_coconut_2021,
   coalesce(f.in_lotus_2022,false) in_lotus_2022, coalesce(f.in_npatlas,false) in_npatlas, f.npatlas_year, coalesce(f.in_pubchemlite,false) in_pubchemlite,
   s.key IS NOT NULL has_spectra, coalesce(s.n_spectra,0) n_spectra
 FROM allk a LEFT JOIN pcu2 p USING(key) LEFT JOIN npu n USING(key) LEFT JOIN npf f USING(key) LEFT JOIN spk s USING(key)
 WHERE coalesce(p.mass, n.mass, s.mass) BETWEEN 100 AND 1300 ORDER BY mass""")
log("universe built")
con.execute(f"COPY uni TO '{OUT}/universe.parquet' (FORMAT parquet, COMPRESSION zstd, ROW_GROUP_SIZE 1000000)")
print(con.execute("select count(*), sum(in_pubchem::int), sum(in_coconut_2026::int), sum(in_lotus_2022::int), sum(in_npatlas::int), sum(in_pubchemlite::int), sum(has_spectra::int), sum((not in_pubchem)::int) from uni").fetchall())
log("written")
