"""Poll the competition submissions until any watched submission leaves PENDING/RUNNING; print one line per watched ref and exit (a single notification)."""
import json, sys, time
from kaggle.api.kaggle_api_extended import KaggleApi

refs = {int(a.split(":")[0]): a.split(":")[1] for a in sys.argv[1:]}
api = KaggleApi(); api.authenticate()
t0 = time.time()
while True:
    rows = {}
    for it in api.competition_submissions("enveda-CASMI26-molecule-id-mass-spectra", page_size=40):
        d = json.loads(str(it)) if not isinstance(it, dict) else it
        rows[d["ref"]] = d
    done = {r: rows[r] for r in refs if r in rows and rows[r]["status"] not in ("PENDING", "RUNNING")}
    if done or time.time() - t0 > 6 * 3600:
        for r, name in refs.items():
            d = rows.get(r, {})
            print(time.strftime("%H:%M UTC", time.gmtime()), name, r, d.get("status"), d.get("publicScore"), d.get("totalBytes"), d.get("errorDescription"))
        break
    time.sleep(240)
