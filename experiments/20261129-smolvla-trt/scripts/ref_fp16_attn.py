"""Patched-model eager reference: compare fp16 attention/RoPE against the old fp16 ref."""
import argparse
import os

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HUB_OFFLINE", "1")

import numpy as np  # noqa: E402
import torch  # noqa: E402
from lerobot.policies.smolvla import SmolVLAPolicy  # noqa: E402

from fp16_attn_patch import apply, cast_model_fp16  # noqa: E402

WORK = os.path.expanduser("~/smolvla-trt")


class FullPolicy(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, image0, image1, image2, lang_tokens, lang_masks, state, noise):
        images = [image0, image1, image2]
        img_masks = [torch.ones((image0.shape[0],), dtype=torch.bool, device=image0.device)] * 3
        return self.model.sample_actions(images, img_masks, lang_tokens, lang_masks, state, noise=noise)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixture", default="fixtures/fixture.pt")
    ap.add_argument("--old-ref", default="onnx/ref_fp16_oldattn.pt")
    ap.add_argument("--out", default="onnx/ref_fp16_attn.pt")
    ap.add_argument("--num-steps", type=int, default=0, help="0 keeps the model config value (10)")
    args = ap.parse_args()
    assert apply()
    policy = SmolVLAPolicy.from_pretrained("lerobot/smolvla_base").eval()
    model = policy.model
    n = cast_model_fp16(model)
    if args.num_steps and args.num_steps != model.config.num_steps:
        print(f"[steps] num_steps {model.config.num_steps} -> {args.num_steps}", flush=True)
        model.config.num_steps = args.num_steps
    print(f"[cast] fp16 params/buffers ({n} tensors, fp32 heads kept)", flush=True)
    fx = torch.load(os.path.join(WORK, args.fixture), map_location="cuda")
    images = [t.contiguous().half() for t in fx["images"]]
    feeds = (images[0], images[1], images[2], fx["lang_tokens"], fx["lang_masks"].bool(), fx["state"], fx["noise"])
    wrapper = FullPolicy(model).eval()
    with torch.inference_mode():
        out = wrapper(*feeds).clone()
        torch.cuda.synchronize()
    out_cpu = out.cpu()
    old = torch.load(os.path.join(WORK, args.old_ref), map_location="cpu")
    d = (out_cpu - old).abs()
    print(f"[compare] patched-fp16 eager vs old fp16 eager: max_abs={d.max():.6g} "
          f"mean_abs={d.mean():.6g} rel_mean={d.mean() / (old.abs().mean() + 1e-9):.4g} "
          f"finite={bool(torch.isfinite(out_cpu).all())} absmax={out_cpu.abs().max():.4f}", flush=True)
    torch.save(out_cpu, os.path.join(WORK, args.out))


if __name__ == "__main__":
    with torch.inference_mode():
        main()
