#!/bin/bash
# dev_multi.sh <tag> "<set> <variants...>" ["<set> <variants...>" ...] : sequential dev stage runs over several sets
tag=$1; shift
for spec in "$@"; do bash experiments/exp023/scripts/dev_stage_runs.sh $tag $spec; done
