"""Export SmolVLA sample_actions (10-step Euler denoise) to ONNX, then validate with ORT.

Run on the Orin with:
  PYTHONPATH=$HOME/smolvla-trt/pylibs:/usr/lib/python3.12/dist-packages \
  /opt/miniforge3/envs/lerobot-smolvla/bin/python -u export_full.py --dtype fp32
"""
import argparse
import json
import os
import time

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HUB_OFFLINE", "1")

import numpy as np  # noqa: E402
import torch  # noqa: E402
from lerobot.policies.smolvla import SmolVLAPolicy  # noqa: E402
from fp16_attn_patch import apply as apply_fp16_attn  # noqa: E402

apply_fp16_attn()

WORK = os.path.expanduser("~/smolvla-trt")
OUT = os.path.join(WORK, "onnx")
os.makedirs(OUT, exist_ok=True)


class FullPolicy(torch.nn.Module):
    """Fixed-shape wrapper: 3 present cameras, all-ones image masks."""

    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, image0, image1, image2, lang_tokens, lang_masks, state, noise):
        images = [image0, image1, image2]
        img_masks = [torch.ones((image0.shape[0],), dtype=torch.bool, device=image0.device)] * 3
        return self.model.sample_actions(
            images, img_masks, lang_tokens, lang_masks, state, noise=noise
        )


def describe(name, t):
    return f"{name} shape={tuple(t.shape)} dtype={t.dtype}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dtype", choices=["fp32", "fp16"], default="fp32")
    ap.add_argument("--opset", type=int, default=20)
    ap.add_argument("--dynamo", type=int, default=1)
    ap.add_argument("--optimize", type=int, default=1)
    ap.add_argument("--num-steps", type=int, default=0, help="0 keeps the model config value (10)")
    ap.add_argument("--tag", default="", help="suffix for onnx/ref/result file names")
    ap.add_argument("--no-verify", action="store_true")
    args = ap.parse_args()
    suffix = f"_{args.tag}" if args.tag else ""

    torch.manual_seed(0)
    print("[load] policy", flush=True)
    t0 = time.time()
    policy = SmolVLAPolicy.from_pretrained("lerobot/smolvla_base")
    policy.eval()
    model = policy.model
    if next(model.parameters()).device.type != "cuda":
        policy.to("cuda")
    print(f"[load] done in {time.time() - t0:.1f}s device={next(model.parameters()).device}", flush=True)
    if args.num_steps and args.num_steps != model.config.num_steps:
        print(f"[steps] num_steps {model.config.num_steps} -> {args.num_steps}", flush=True)
        model.config.num_steps = args.num_steps

    if args.dtype == "fp32":
        t0 = time.time()
        model.float()
        print(f"[cast] fp32 in {time.time() - t0:.1f}s", flush=True)
    else:
        # The production model is mixed: VLM/vision params are bf16, the state/action
        # projections and the flow-matching arithmetic stay fp32 (sample_actions casts
        # noise to fp32 explicitly). Mirror that split, mapping bf16 -> fp16.
        t0 = time.time()
        from fp16_attn_patch import cast_model_fp16
        n = cast_model_fp16(model)
        print(f"[cast] fp16 params/buffers ({n} tensors, fp32 heads kept) in {time.time() - t0:.1f}s", flush=True)

    fx = torch.load(os.path.join(WORK, "fixtures", "fixture.pt"), map_location="cuda")
    images = [t.contiguous() for t in fx["images"]]
    lang_tokens = fx["lang_tokens"]
    lang_masks = fx["lang_masks"]
    state = fx["state"]
    noise = fx["noise"]
    if args.dtype == "fp32":
        images = [t.float() for t in images]
    else:
        images = [t.half() for t in images]
    lang_masks = lang_masks.bool()

    # Reference: eager run of the (possibly cast) model, same inputs.
    wrapper = FullPolicy(model).eval()
    with torch.inference_mode():
        torch.cuda.synchronize()
        t0 = time.time()
        ref = wrapper(
            images[0], images[1], images[2], lang_tokens, lang_masks, state, noise
        ).clone()
        torch.cuda.synchronize()
        ref_ms = (time.time() - t0) * 1000
    print(f"[ref] eager {args.dtype} {tuple(ref.shape)} {ref.dtype} {ref_ms:.1f} ms "
          f"absmax={ref.abs().max().item():.4f}", flush=True)
    torch.save(ref.cpu(), os.path.join(OUT, f"ref_{args.dtype}{suffix}.pt"))

    # Save raw inputs for trtexec / other runners.
    bins = os.path.join(WORK, "inputs")
    os.makedirs(bins, exist_ok=True)
    for name, t in [
        ("image0", images[0]), ("image1", images[1]), ("image2", images[2]),
        ("lang_tokens", lang_tokens), ("lang_masks", lang_masks),
        ("state", state), ("noise", noise),
    ]:
        arr = t.detach().cpu().numpy()
        if name == "lang_masks":
            arr = arr.astype(np.bool_)
        arr.tofile(os.path.join(bins, f"{name}.bin"))
    print("[bin] inputs saved", flush=True)

    onnx_path = os.path.join(OUT, f"smolvla_full_{args.dtype}{suffix}_op{args.opset}.onnx")
    t0 = time.time()
    print(f"[export] dynamo={bool(args.dynamo)} optimize={bool(args.optimize)} -> {onnx_path}", flush=True)
    tried = []
    ok = False
    for dynamo in ([True, False] if args.dynamo else [False]):
        for optimize in ([True, False] if args.optimize else [False]):
            if ok:
                break
            try:
                torch.onnx.export(
                    wrapper,
                    (images[0], images[1], images[2], lang_tokens, lang_masks, state, noise),
                    onnx_path,
                    input_names=["image0", "image1", "image2", "lang_tokens", "lang_masks", "state", "noise"],
                    output_names=["actions"],
                    opset_version=args.opset,
                    dynamo=dynamo,
                    external_data=True,
                    optimize=optimize,
                    verify=False,
                    do_constant_folding=True,
                    training=torch.onnx.TrainingMode.EVAL,
                )
                ok = True
                print(f"[export] OK dynamo={dynamo} optimize={optimize} in {time.time() - t0:.1f}s", flush=True)
            except Exception as e:  # noqa: BLE001
                tried.append({"dynamo": dynamo, "optimize": optimize, "error": repr(e)[:2000]})
                print(f"[export] FAILED dynamo={dynamo} optimize={optimize}: {type(e).__name__}: {e}", flush=True)
    if not ok:
        print("[export] all attempts failed:", json.dumps(tried, indent=1), flush=True)
        raise SystemExit(2)

    size = os.path.getsize(onnx_path)
    print(f"[export] onnx size {size / 2**30:.2f} GiB", flush=True)
    data_path = onnx_path + ".data"
    if os.path.exists(data_path):
        print(f"[export] external data {os.path.getsize(data_path) / 2**30:.2f} GiB", flush=True)

    result = {"dtype": args.dtype, "opset": args.opset, "onnx": onnx_path,
              "size_gib": size / 2**30, "eager_ref_ms": ref_ms, "attempts": tried}

    if not args.no_verify:
        import onnxruntime as ort

        so = ort.SessionOptions()
        so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        t0 = time.time()
        sess = ort.InferenceSession(onnx_path, so, providers=["CPUExecutionProvider"])
        print(f"[ort] session {time.time() - t0:.1f}s inputs="
              f"{[(i.name, i.type, i.shape) for i in sess.get_inputs()]}", flush=True)
        feed = {
            "image0": images[0].detach().cpu().numpy(),
            "image1": images[1].detach().cpu().numpy(),
            "image2": images[2].detach().cpu().numpy(),
            "lang_tokens": lang_tokens.detach().cpu().numpy(),
            "lang_masks": lang_masks.detach().cpu().numpy(),
            "state": state.detach().cpu().numpy(),
            "noise": noise.detach().cpu().numpy(),
        }
        t0 = time.time()
        out = sess.run(None, feed)[0]
        ort_ms = (time.time() - t0) * 1000
        ref_np = ref.detach().cpu().numpy()
        diff = np.abs(out - ref_np)
        denom = np.abs(ref_np).mean() + 1e-9
        print(f"[ort] run {ort_ms:.0f} ms out={out.shape} {out.dtype} "
              f"max_abs={diff.max():.6g} mean_abs={diff.mean():.6g} "
              f"rel_mean={diff.mean() / denom:.3g} finite={np.isfinite(out).all()}", flush=True)
        result.update({"ort_ms": ort_ms, "ort_max_abs": float(diff.max()),
                       "ort_mean_abs": float(diff.mean()),
                       "ort_rel_mean": float(diff.mean() / denom),
                       "ort_finite": bool(np.isfinite(out).all())})

    with open(os.path.join(OUT, f"export_result_{args.dtype}{suffix}.json"), "w") as f:
        json.dump(result, f, indent=1)
    print("[done] result saved", flush=True)


if __name__ == "__main__":
    main()
