"""Summarise `kaggle datasets metadata/files` dumps: licence, size, file count, newest file date, and whether R (EXP019) already uses it."""
import json, os, re, sys

M = sys.argv[1]
OUT = sys.argv[2]
R = json.load(open(sys.argv[3]))["dataset_sources"]
R_SET = {s.replace("/", "__") for s in R}
rows = {}
for d in sorted(os.listdir(M)):
    meta = json.load(open(f"{M}/{d}/dataset-metadata.json")).get("info", {})
    files, total, newest = [], 0, ""
    for line in open(f"{M}/{d}/files.txt").read().splitlines():
        m = re.match(r"^(\S.*?)\s{2,}(\d+)\s+(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", line)
        if m:
            files.append({"name": m.group(1).strip(), "bytes": int(m.group(2)), "created": m.group(3)})
            total += int(m.group(2))
            newest = max(newest, m.group(3))
    rows[d.replace("__", "/")] = {
        "license": [l.get("name") for l in meta.get("licenses", [])], "title": meta.get("title"),
        "subtitle": meta.get("subtitle"), "n_files": len(files), "total_bytes": total, "newest_file": newest,
        "used_by_r": d in R_SET, "datasetId": meta.get("datasetId"), "files": files,
    }
json.dump(rows, open(OUT, "w"), indent=1, sort_keys=True)
for k, v in rows.items():
    print(f"{k:70s} {v['total_bytes']/1e9:7.2f} GB {v['n_files']:4d} files newest {v['newest_file'][:10]} R={'Y' if v['used_by_r'] else '-'} lic={v['license']}")
print("total GB", sum(v["total_bytes"] for v in rows.values()) / 1e9)
