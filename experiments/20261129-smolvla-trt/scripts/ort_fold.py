"""Constant-fold the exported ONNX with ORT basic optimizations (saves a new .onnx)."""
import os
import sys
import time

import onnxruntime as ort

WORK = os.path.expanduser("~/smolvla-trt")


def main():
    src = sys.argv[1]
    dst = sys.argv[2]
    so = ort.SessionOptions()
    so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
    so.optimized_model_filepath = dst
    t0 = time.time()
    sess = ort.InferenceSession(src, so, providers=["CPUExecutionProvider"])
    print(f"[ort-fold] session {time.time() - t0:.1f}s outputs={[o.name for o in sess.get_outputs()]}")
    print(f"[ort-fold] saved {dst} size {os.path.getsize(dst) / 2**30:.2f} GiB")
    for ext in (".data", ".onnx.data"):
        p = dst + ext
        if os.path.exists(p):
            print(f"[ort-fold] external {p} {os.path.getsize(p) / 2**30:.2f} GiB")


if __name__ == "__main__":
    main()
