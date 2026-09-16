#!/usr/bin/env python3
"""Read-only server inventory; never prints credential contents or env dumps."""
import argparse
import datetime as dt
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def command(args):
    if not shutil.which(args[0]):
        return {"available": False}
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=15)
        # Deliberately omit arbitrary stderr; credentials are never command args.
        return {"available": True, "returncode": result.returncode,
                "stdout": result.stdout.strip()[:12000]}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": True, "error_type": type(exc).__name__}


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="manifests/preflight.json")
    args = parser.parse_args()
    usage = shutil.disk_usage(Path.cwd())
    try:
        physical_gib = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30
    except (ValueError, OSError, AttributeError):
        physical_gib = None
    config_dir = Path(os.environ.get("KAGGLE_CONFIG_DIR", str(Path.home() / ".kaggle")))
    report = {
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "python": sys.version,
        "platform": platform.platform(),
        "logical_cpus_visible": os.cpu_count(),
        "physical_ram_gib_visible": physical_gib,
        "disk_total_gib": usage.total / 2**30,
        "disk_free_gib": usage.free / 2**30,
        "credential_presence_only": {
            "KAGGLE_API_TOKEN": bool(os.environ.get("KAGGLE_API_TOKEN")),
            "legacy_env_pair": bool(os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY")),
            "legacy_file": (config_dir / "kaggle.json").is_file(),
            "access_token_file": (config_dir / "access_token").is_file(),
        },
        "scheduler_env_presence_only": {
            name: bool(os.environ.get(name))
            for name in ("SLURM_JOB_ID", "PBS_JOBID", "LSB_JOBID", "CUDA_VISIBLE_DEVICES")
        },
        "git_head": command(["git", "rev-parse", "HEAD"]),
        "gpu_inventory": command(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"]),
        "notes": [
            "Visible resources are not authorization or a scheduler allocation.",
            "Credential presence does not establish validity or competition enrollment.",
            "OAuth credentials may exist even if these presence checks are false.",
            "The agent must inspect current Git changes separately before editing.",
        ],
    }
    atomic_json(args.output, report)
    print(json.dumps({"saved": args.output, "free_disk_gib": round(usage.free / 2**30, 2)}))


if __name__ == "__main__":
    main()
