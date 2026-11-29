"""Measure the action change from 10 -> 5 denoising steps (eager, no export)."""
import os

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HUB_OFFLINE", "1")

import torch  # noqa: E402
from lerobot.policies.smolvla import SmolVLAPolicy  # noqa: E402

from fp16_attn_patch import apply, cast_model_fp16  # noqa: E402
from ref_fp16_attn import FullPolicy  # noqa: E402

WORK = os.path.expanduser("~/smolvla-trt")
CASES = [
    ("fixtures/fixture.pt", "onnx/ref_fp16_attn.pt"),
    ("fixtures/fixture2.pt", "onnx/ref2_fp16_attn.pt"),
]


def main():
    assert apply()
    policy = SmolVLAPolicy.from_pretrained("lerobot/smolvla_base").eval()
    model = policy.model
    cast_model_fp16(model)
    wrapper = FullPolicy(model).eval()
    print("num_steps default:", model.config.num_steps, flush=True)
    with torch.inference_mode():
        for fx_path, ref_path in CASES:
            fx = torch.load(os.path.join(WORK, fx_path), map_location="cuda")
            images = [t.contiguous().half() for t in fx["images"]]
            feeds = (images[0], images[1], images[2], fx["lang_tokens"],
                     fx["lang_masks"].bool(), fx["state"], fx["noise"])
            model.config.num_steps = 10
            a10 = wrapper(*feeds).clone()
            model.config.num_steps = 5
            a5 = wrapper(*feeds).clone()
            ref = torch.load(os.path.join(WORK, ref_path), map_location="cpu")
            d = (a5.cpu() - ref).abs()
            d10 = (a10.cpu() - ref).abs()
            print(f"[{fx_path}] 10-step vs ref max_abs={d10.max():.6g} mean={d10.mean():.6g} | "
                  f"5-step vs 10-step ref max_abs={d.max():.6g} mean={d.mean():.6g} "
                  f"rel_mean={d.mean() / (ref.abs().mean() + 1e-9):.4g} "
                  f"finite={bool(torch.isfinite(a5).all())}", flush=True)
            # also 5 vs 10 same-model (both eager) to isolate the step-count effect
            d55 = (a5.cpu() - a10.cpu()).abs()
            print(f"[{fx_path}] 5-step vs 10-step (same eager) max_abs={d55.max():.6g} "
                  f"mean={d55.mean():.6g} rel_mean={d55.mean() / (a10.abs().mean() + 1e-9):.4g}", flush=True)


if __name__ == "__main__":
    with torch.inference_mode():
        main()
