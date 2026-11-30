"""Rewrite SplitToSequence+SequenceAt (torch tuple-split lowering) into plain Slice nodes.

TensorRT 11 has no sequence-operator support. Every SplitToSequence in the SmolVLA export
splits a last-dim tensor of 64 into two chunks of 32 (scalar `split=32`), consumed by
SequenceAt(0/1), so the rewrite is exact: Slice(x, [k*32:(k+1)*32], axis=-1).
"""
import sys
from collections import Counter

import numpy as np
import onnx
from onnx import helper, numpy_helper

WORK = "/home/ckw/smolvla-trt"


def main():
    src = sys.argv[1]
    dst = sys.argv[2]
    m = onnx.load(src)
    graph = m.graph
    inits = {i.name: i for i in graph.initializer}

    consumers = {}
    for node in graph.node:
        for inp in node.input:
            consumers.setdefault(inp, []).append(node)

    sts = {n.output[0]: n for n in graph.node if n.op_type == "SplitToSequence"}
    print(f"[fix] SplitToSequence={len(sts)} "
          f"SequenceAt={sum(n.op_type == 'SequenceAt' for n in graph.node)}")

    new_inits = []
    new_nodes = []
    n_slices = 0
    for node in graph.node:
        if node.op_type == "SplitToSequence":
            continue
        if node.op_type == "SequenceAt":
            producer = sts.get(node.input[0])
            if producer is None:
                raise SystemExit(f"orphan SequenceAt {node.name}")
            split = producer.input[1]
            if split not in inits:
                raise SystemExit(f"non-constant split in {producer.name}")
            arr = np.atleast_1d(numpy_helper.to_array(inits[split])).astype(np.int64)
            axis = next((a.i for a in producer.attribute if a.name == "axis"), 0)
            k = int(numpy_helper.to_array(inits[node.input[1]]).item())
            if arr.size == 1:
                # scalar split: every chunk has size arr[0] (last may be shorter; Slice clamps)
                start = k * int(arr[0])
                end = start + int(arr[0])
            else:
                start = int(arr[:k].sum())
                end = start + int(arr[k])
            base = f"seqfix_{producer.name}_{k}"
            new_inits += [
                numpy_helper.from_array(np.array([start], dtype=np.int64), base + "_s"),
                numpy_helper.from_array(np.array([end], dtype=np.int64), base + "_e"),
                numpy_helper.from_array(np.array([axis], dtype=np.int64), base + "_a"),
                numpy_helper.from_array(np.array([1], dtype=np.int64), base + "_p"),
            ]
            new_nodes.append(helper.make_node(
                "Slice",
                [producer.input[0], base + "_s", base + "_e", base + "_a", base + "_p"],
                [node.output[0]],
                name="slice_" + node.name,
            ))
            n_slices += 1
            continue
        new_nodes.append(node)

    graph.node.clear()
    graph.node.extend(new_nodes)
    graph.initializer.extend(new_inits)
    onnx.checker.check_model(m)
    onnx.save(m, dst)
    cnt = Counter(n.op_type for n in graph.node)
    print(f"[fix] saved {dst} nodes={len(graph.node)} slices={n_slices} "
          f"seq_ops={sum(v for k, v in cnt.items() if 'Sequence' in k)}")


if __name__ == "__main__":
    main()
