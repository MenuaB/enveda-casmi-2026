"""EXP028: strip a Lightning DLM checkpoint to what inference needs (weights, EMA, hyper-parameters); no optimizer / scheduler / loop state.
    strip_dlm.py IN.ckpt OUT.ckpt
Does not change a weight (sha256 of the state_dict tensors is printed before and after)."""
import hashlib, sys, torch
src, dst = sys.argv[1], sys.argv[2]
ck = torch.load(src, map_location="cpu", weights_only=False)
keep = {k: ck[k] for k in ("state_dict", "hyper_parameters", "ema", "pytorch-lightning_version", "epoch", "global_step", "hparams_name", "loops", "callbacks", "sampler") if k in ck}   # `loops` is read by DLM.on_load_checkpoint (fast_forward_info)
def h(sd):
    m = hashlib.sha256()
    for k in sorted(sd):
        m.update(k.encode()); m.update(sd[k].detach().cpu().numpy().tobytes())
    return m.hexdigest()[:16]
print("dropped keys:", sorted(set(ck) - set(keep)), "state_dict tensors", len(ck["state_dict"]), "hash", h(ck["state_dict"]))
torch.save(keep, dst)
re = torch.load(dst, map_location="cpu", weights_only=False)
print("after", h(re["state_dict"]))
