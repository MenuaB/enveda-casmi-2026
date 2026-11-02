import sys, platform, os, importlib.metadata as md, subprocess
print("python", sys.version); print("platform", platform.platform()); print("cpus", os.cpu_count())
try:
    print(open("/proc/meminfo").readline().strip())
except Exception as e:
    print("meminfo", e)
names = ["torch", "numpy", "pandas", "scipy", "scikit-learn", "rdkit", "rdkit-pypi", "transformers", "lightning", "pytorch-lightning", "hydra-core", "omegaconf", "datamol", "safe-mol",
         "ngboost", "h5py", "einops", "jaxtyping", "tokenizers", "huggingface-hub", "selfies", "joblib", "datasets", "matplotlib", "networkx", "sympy", "loguru", "POT", "pyarrow",
         "tqdm", "pyyaml", "fsspec", "accelerate", "torchmetrics", "bionemo-moco", "wandb", "numba", "lightgbm", "xgboost", "pip"]
for n in names:
    try:
        print(f"{n}=={md.version(n)}")
    except Exception:
        print(f"{n} MISSING")
try:
    import torch
    print("torch cuda", torch.cuda.is_available(), torch.version.cuda, torch.__version__)
except Exception as e:
    print("torch import", e)
print(subprocess.run(["bash", "-c", "ls /kaggle/input | head -30; nproc; df -h /kaggle/working | tail -1; pip --version"], capture_output=True, text=True).stdout)
