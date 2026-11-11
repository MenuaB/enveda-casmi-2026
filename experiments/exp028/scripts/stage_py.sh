#!/bin/bash
# EXP028 local runs only: start the P-GEN stage under the Kaggle-like 3.13 interpreter with a clean Python environment.
# run_local.slurm exports PYTHONPATH=<EXP025 pylib> (a cp312 matplotlib / IPython overlay for the 3.12 runner); the stage subprocess inherited it and died on `import matplotlib` (first full run, gen48_v2).
# The notebook cell reads EXP028_STAGE_PY, so the Kaggle path (sys.executable, no override) is untouched.
unset PYTHONPATH PYTHONHOME VIRTUAL_ENV
exec "${EXP028_STAGE_REAL_PY:?EXP028_STAGE_REAL_PY is not set}" "$@"
