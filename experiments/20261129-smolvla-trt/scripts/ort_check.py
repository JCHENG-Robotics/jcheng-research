"""Run an ONNX model with the fixture inputs and compare against a reference .pt."""
import os
import sys
import time

import numpy as np
import onnxruntime as ort
import torch

WORK = os.path.expanduser("~/smolvla-trt")


def main():
    model = sys.argv[1]
    ref_path = sys.argv[2] if len(sys.argv) > 2 else "onnx/ref_fp16.pt"
    fx = torch.load(os.path.join(WORK, "fixtures", "fixture.pt"), map_location="cpu")
    feed = {
        "image0": fx["images"][0].numpy(),
        "image1": fx["images"][1].numpy(),
        "image2": fx["images"][2].numpy(),
        "lang_tokens": fx["lang_tokens"].numpy(),
        "lang_masks": fx["lang_masks"].numpy(),
        "state": fx["state"].numpy(),
        "noise": fx["noise"].numpy(),
    }
    t0 = time.time()
    sess = ort.InferenceSession(model, providers=["CPUExecutionProvider"])
    print(f"[check] session {time.time() - t0:.1f}s", flush=True)
    for i in sess.get_inputs():
        arr = feed[i.name]
        if i.type == "tensor(float16)":
            feed[i.name] = arr.astype(np.float16)
    t0 = time.time()
    out = sess.run(None, feed)[0]
    ms = (time.time() - t0) * 1000
    ref = torch.load(os.path.join(WORK, ref_path), map_location="cpu").numpy()
    d = np.abs(out - ref)
    print(f"[check] run {ms:.0f} ms max_abs={d.max():.6g} mean_abs={d.mean():.6g} "
          f"finite={np.isfinite(out).all()} absmax={np.abs(out).max():.4f}", flush=True)


if __name__ == "__main__":
    main()
