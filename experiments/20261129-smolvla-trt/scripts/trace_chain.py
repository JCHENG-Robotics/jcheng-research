"""Trace producer chains for fp32 MatMul/Softmax nodes to find the upcast origin."""
import argparse, collections
import onnx
from onnx import TensorProto

DT = {v: k for k, v in TensorProto.DataType.items()}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("onnx")
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--depth", type=int, default=12)
    args = ap.parse_args()
    m = onnx.load(args.onnx, load_external_data=False)
    g = m.graph
    prod = {o: n for n in g.node for o in n.output}
    init = {t.name: DT.get(t.data_type, "?") for t in g.initializer}
    inp = {vi.name: DT.get(vi.type.tensor_type.elem_type, "?") for vi in g.input}
    # collect fp32 matmuls with their off-path index (execution order position)
    fps = []
    for i, n in enumerate(g.node):
        if n.op_type == "MatMul":
            src = prod.get(n.input[0])
            if src is not None and src.op_type == "Cast":
                to = next((a.i for a in src.attribute if a.name == "to"), None)
                if DT.get(to) == "FLOAT":
                    fps.append((i, n))
    print(f"matmuls fed by explicit Cast->FLOAT: {len(fps)}")
    idx0 = fps[0][0] if fps else 0
    print("first positions:", [i for i, _ in fps[:8]], "of", len(g.node))
    for i, n in fps[: args.n]:
        print(f"\n=== MatMul {n.name} at node {i}/{len(g.node)} (dtype float)")
        seen = set()
        def walk(t, depth, prefix=""):
            if depth < 0 or t in seen:
                return
            seen.add(t)
            if t in init:
                print(f"{prefix}{t} <init {init[t]}>")
                return
            if t in inp:
                print(f"{prefix}{t} <graph input {inp[t]}>")
                return
            p = prod.get(t)
            if p is None:
                print(f"{prefix}{t} <unresolved>")
                return
            extra = ""
            if p.op_type == "Cast":
                to = next((a.i for a in p.attribute if a.name == "to"), None)
                extra = f" -> {DT.get(to)}"
            print(f"{prefix}{p.op_type} {p.name}{extra}")
            for x in p.input:
                walk(x, depth - 1, prefix + "  ")
        for x in n.input:
            walk(x, args.depth)
    # summary: where fp32 matmuls appear along node index
    buckets = collections.Counter(i // 500 for i, _ in fps)
    print("\nfp32 matmul positions by bucket(500):", dict(sorted(buckets.items())))

if __name__ == "__main__":
    main()
