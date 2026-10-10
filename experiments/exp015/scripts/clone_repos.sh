#!/usr/bin/env bash
# Tier-2 code repos (code only). Resumable: skips existing clones. Records commit SHA.
cd /mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/code
for r in coleygroup/ms-pred pluskal-lab/DreaMS samgoldman97/mist samgoldman97/mist-cf BAMeScience/fiora coleygroup/FOAM coleygroup/FRIGID coleygroup/DiffMS coleygroup/Audit_ML_MS_analysis shiferaxa/casmi26; do
  n=$(basename $r)
  [ -d $n/.git ] || timeout 1200 git clone --depth 1 https://github.com/$r.git $n 2>&1 | tail -1
  [ -d $n/.git ] && echo "$r $(git -C $n rev-parse HEAD) $(ls $n | grep -iE '^licen[cs]e' | head -1)"
done
