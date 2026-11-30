"""Run and benchmark a TensorRT engine on the Orin against the eager references.

  PYTHONPATH=$HOME/smolvla-trt/pylibs /opt/miniforge3/envs/lerobot-smolvla/bin/python -u trt_bench.py \
      --engine engines/smolvla_full_fp16.engine --dtype fp32
"""
import argparse
import json
import os
import statistics
import time

import numpy as np
import torch
import tensorrt as trt

WORK = os.path.expanduser("~/smolvla-trt")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True)
    ap.add_argument("--ref", default="onnx/ref_fp32.pt")
    ap.add_argument("--bf16-ref", default="")
    ap.add_argument("--fixture", default="fixtures/fixture.pt")
    ap.add_argument("--warmup", type=int, default=10)
    ap.add_argument("--iters", type=int, default=50)
    ap.add_argument("--tag", default="")
    args = ap.parse_args()

    logger = trt.Logger(trt.Logger.WARNING)
    t0 = time.time()
    with open(os.path.join(WORK, args.engine), "rb") as f:
        runtime = trt.Runtime(logger)
        engine = runtime.deserialize_cuda_engine(f.read())
    print(f"[engine] deserialize {time.time() - t0:.2f}s", flush=True)
    if engine is None:
        raise SystemExit("deserialize failed")

    ctx = engine.create_execution_context()
    names_in, names_out = [], []
    print(f"[engine] tensors={engine.num_io_tensors}", flush=True)
    for i in range(engine.num_io_tensors):
        name = engine.get_tensor_name(i)
        mode = engine.get_tensor_mode(name)
        dtype = engine.get_tensor_dtype(name)
        shape = engine.get_tensor_shape(name)
        print(f"[engine] {mode.name:6s} {name:12s} {str(dtype):20s} {tuple(shape)}", flush=True)
        if mode == trt.TensorIOMode.INPUT:
            names_in.append(name)
        else:
            names_out.append(name)

    fx = torch.load(os.path.join(WORK, args.fixture), map_location="cpu")
    src = {
        "image0": fx["images"][0],
        "image1": fx["images"][1],
        "image2": fx["images"][2],
        "lang_tokens": fx["lang_tokens"],
        "lang_masks": fx["lang_masks"],
        "state": fx["state"],
        "noise": fx["noise"],
    }
    stream = torch.cuda.Stream()
    dev = torch.device("cuda")

    def to_torch_dtype(trt_dtype):
        return {
            trt.DataType.FLOAT: torch.float32,
            trt.DataType.HALF: torch.float16,
            trt.DataType.BF16: torch.bfloat16,
            trt.DataType.BOOL: torch.bool,
            trt.DataType.INT64: torch.int64,
            trt.DataType.INT32: torch.int32,
        }[trt_dtype]

    inputs, outputs = {}, {}
    with torch.cuda.stream(stream):
        for name in names_in:
            tdtype = to_torch_dtype(engine.get_tensor_dtype(name))
            t = src[name].to(dev).to(tdtype).contiguous()
            inputs[name] = t
        for name in names_out:
            shape = tuple(engine.get_tensor_shape(name))
            tdtype = to_torch_dtype(engine.get_tensor_dtype(name))
            outputs[name] = torch.empty(shape, dtype=tdtype, device=dev)
    stream.synchronize()

    def bind():
        for name, t in inputs.items():
            ctx.set_tensor_address(name, t.data_ptr())
        for name, t in outputs.items():
            ctx.set_tensor_address(name, t.data_ptr())

    bind()

    def once():
        if not ctx.execute_async_v3(stream_handle=stream.cuda_stream):
            raise RuntimeError("execute_async_v3 failed")
        stream.synchronize()

    for _ in range(args.warmup):
        once()
    torch.cuda.synchronize()

    ts = []
    for _ in range(args.iters):
        t = time.perf_counter()
        once()
        ts.append((time.perf_counter() - t) * 1000)
    out = outputs[names_out[0]].detach().cpu().to(torch.float32).numpy()

    ref = torch.load(os.path.join(WORK, args.ref), map_location="cpu").numpy()
    diff_ref = np.abs(out - ref)
    denom = np.abs(ref).mean() + 1e-9
    if args.bf16_ref:
        bf = torch.load(os.path.join(WORK, args.bf16_ref), map_location="cpu")["eager_actions"].numpy()
        diff_bf = np.abs(out - bf)
    else:
        bf = diff_bf = None
    print(
        f"[bench] {args.tag or args.engine}: p50 {statistics.median(ts):.2f} ms "
        f"min {min(ts):.2f} max {max(ts):.2f} ({1000 / statistics.median(ts):.2f} Hz)",
        flush=True,
    )
    print(
        f"[cmp fp32 ref] max_abs {diff_ref.max():.5g} mean_abs {diff_ref.mean():.5g} "
        f"rel_mean {diff_ref.mean() / denom:.4g}",
        flush=True,
    )
    if diff_bf is not None:
        print(
            f"[cmp bf16 eager] max_abs {diff_bf.max():.5g} mean_abs {diff_bf.mean():.5g} "
            f"finite {bool(np.isfinite(out).all())}",
            flush=True,
        )
    else:
        print(f"[cmp] finite {bool(np.isfinite(out).all())}", flush=True)
    print(f"[out] absmax {np.abs(out).max():.4f} mean {out.mean():.5f}", flush=True)

    res = {
        "engine": args.engine,
        "p50_ms": statistics.median(ts),
        "min_ms": min(ts),
        "max_ms": max(ts),
        "iters": args.iters,
        "max_abs_vs_fp32": float(diff_ref.max()),
        "mean_abs_vs_fp32": float(diff_ref.mean()),
        "max_abs_vs_bf16": float(diff_bf.max()) if diff_bf is not None else None,
        "mean_abs_vs_bf16": float(diff_bf.mean()) if diff_bf is not None else None,
        "finite": bool(np.isfinite(out).all()),
    }
    tag = args.tag or os.path.basename(args.engine).replace(".engine", "")
    with open(os.path.join(WORK, "onnx", f"trt_result_{tag}.json"), "w") as f:
        json.dump(res, f, indent=1)
    print("[done]", flush=True)


if __name__ == "__main__":
    main()
