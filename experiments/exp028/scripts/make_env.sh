#!/usr/bin/env bash
# EXP028 A1: build CASMI_Experiment_028/venv (Python 3.10; FRIGID pins) and apply FRIGID's safe-mol import fix.
# Not re-run casually: the venv exists; this file records how it was built (2026-11-02).
set -euo pipefail
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028
F=/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/code/FRIGID
export UV_CACHE_DIR=$D/.uv_cache
uv venv "$D/venv" --python /home/mbedrosian/.local/share/uv/python/cpython-3.10-linux-x86_64-gnu/bin/python3.10
uv pip install --python "$D/venv/bin/python" -r "$F/env/requirements.txt"
# requirements.txt pulls rdkit 2026.9.1 and rdkit-pypi 2022.9.5 side by side: keep only the harness RDKit.
uv pip uninstall --python "$D/venv/bin/python" rdkit rdkit-pypi
uv pip install --python "$D/venv/bin/python" "rdkit==2026.3.3"
uv pip install --python "$D/venv/bin/python" h5py
uv pip install --python "$D/venv/bin/python" -e "$F" --no-deps
# This login node has no libX11/libXrender (rdkit.Chem.Draw, imported by datamol): private copies from /opt/conda/lib.
mkdir -p "$D/venv/extra_lib"
for n in libX11.so.6 libxcb.so.1 libXau.so.6 libXdmcp.so.6 libXext.so.6 libXrender.so.1.3.0; do cp -L "/opt/conda/lib/$n" "$D/venv/extra_lib/$n"; done
ln -sf libXrender.so.1.3.0 "$D/venv/extra_lib/libXrender.so.1"
# FRIGID env/fix_safe_imports.sh, applied to the venv (transformers 4.56.2 removed _CONFIG_FOR_DOC that safe.trainer imports)
INIT="$D/venv/lib/python3.10/site-packages/safe/__init__.py"
if ! grep -q '^from .converter import SAFEConverter, decode, encode' "$INIT"; then
  sed -i 's/^/# /' "$INIT"
  echo "from .converter import SAFEConverter, decode, encode" >> "$INIT"
fi
