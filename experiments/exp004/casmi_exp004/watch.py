"""Tiny persistent Slurm watcher: persist state changes, never infer success from queue exit."""
from __future__ import annotations
import argparse, json, subprocess, time
from pathlib import Path

from .core import atomic_json

def command(*args: str) -> str:
    return subprocess.run(args, text=True, capture_output=True, check=False).stdout.strip()

def main() -> None:
    parser=argparse.ArgumentParser(); parser.add_argument("--job", required=True); parser.add_argument("--path", type=Path, required=True); args=parser.parse_args()
    cursor=0; previous=None
    while True:
        queue=command("squeue","-h","-j",args.job,"-o","%T|%M|%R")
        accounting=command("sacct","-n","-X","-j",args.job,"--format=JobIDRaw,State,ExitCode,Elapsed,AllocTRES")
        state={"job_id":args.job,"queue":queue,"accounting":accounting,"checked_utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"event_cursor":cursor}
        encoded=json.dumps(state,sort_keys=True)
        if encoded != previous:
            cursor += 1; state["event_cursor"]=cursor; atomic_json(args.path,state); previous=encoded
        terminal=any(token in accounting for token in ("COMPLETED","FAILED","CANCELLED","TIMEOUT","OUT_OF_MEMORY"))
        if terminal and not queue: return
        time.sleep(120 if queue else 300)
if __name__ == "__main__": main()
