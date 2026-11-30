"""Accurate-ish dtype propagation over the ONNX graph, focused on Softmax/MatMul."""
import argparse, collections
import onnx
from onnx import TensorProto

DT = {v: k for k, v in TensorProto.DataType.items()}
F = "FLOAT"; H = "FLOAT16"; B = "BF16"; I = "INT64"; I32="INT32"; BOOL="BOOL"

def promote(ds):
    ds = [d for d in ds if d not in (None, "?")]
    if not ds: return "?"
    if F in ds: return F
    if B in ds: return B
    if H in ds: return H
    if I in ds: return I
    if I32 in ds: return I32
    if BOOL in ds: return BOOL
    return ds[0]

DT_RULES = {
    "Cast": None, "Constant": None,
    "Shape": I, "NonZero": I, "Range": I, "ArgMax": I, "ArgMin": I,
    "Where": "where", "Concat": "concat", "LayerNormalization": 0,
    "Gather": 0, "GatherElements": 0, "GatherND": 0, "Slice": 0, "Reshape": 0,
    "Transpose": 0, "Squeeze": 0, "Unsqueeze": 0, "Expand": 0, "Flatten": 0,
    "ScatterND": 0, "ScatterElements": 0, "Tile": 0, "Split": 0, "Pad": 0,
    "CumSum": 0, "Softmax": 0, "ReduceMean": 0, "ReduceSum": 0, "Sqrt": 0,
    "Exp": 0, "Log": 0, "Reciprocal": 0, "Neg": 0, "Abs": 0, "Erf": 0,
    "MatMul": "promote", "Add": "promote", "Sub": "promote", "Mul": "promote",
    "Div": "promote", "Pow": "promote", "Max": "promote", "Min": "promote",
    "Equal": "promote", "Greater": "promote", "Less": "promote", "And": "promote",
    "Or": "promote", "Not": 0, "IsNaN": 0, "Select": "promote",
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("onnx")
    ap.add_argument("--max-examples", type=int, default=6)
    args = ap.parse_args()
    m = onnx.load(args.onnx, load_external_data=False)
    g = m.graph
    dt = {}
    for t in g.initializer:
        dt[t.name] = DT.get(t.data_type, "?")
    for vi in g.input:
        dt[vi.name] = DT.get(vi.type.tensor_type.elem_type, "?")
    for n in g.node:
        if n.op_type == "Cast":
            to = next((a.i for a in n.attribute if a.name == "to"), None)
            out = DT.get(to, "?")
        elif n.op_type == "Constant":
            out = DT.get(n.attribute[0].t.data_type, "?") if n.attribute else "?"
        else:
            rule = DT_RULES.get(n.op_type, "promote")
            if rule == "where":
                out = promote([dt.get(i) for i in n.input[1:3]])
            elif rule == "concat":
                out = promote([dt.get(i) for i in n.input])
            elif isinstance(rule, int):
                out = dt.get(n.input[rule], "?")
            else:
                out = promote([dt.get(i) for i in n.input])
        for o in n.output:
            dt[o] = out

    soft = collections.Counter()
    mm = collections.Counter()
    soft_ex = []
    mm_ex = []
    for n in g.node:
        if n.op_type == "Softmax":
            d = dt.get(n.input[0], "?")
            soft[d] += 1
            if len(soft_ex) < args.max_examples:
                prod = next((p for p in g.node if n.input[0] in p.output), None)
                soft_ex.append((n.name, d, prod.op_type if prod else None, prod.name if prod else None,
                                [dt.get(i, "?") for i in prod.input] if prod else None))
        elif n.op_type == "MatMul":
            ds = tuple(dt.get(i, "?") for i in n.input)
            mm[ds] += 1
            if ds in ((F, F),) and len(mm_ex) < args.max_examples:
                mm_ex.append((n.name, [x.name for x in g.node if n.input[0] in x.output][:1]))
    print("Softmax input dtype:", dict(soft))
    for e in soft_ex: print("  softmax e.g.", e)
    print("MatMul input dtypes:", dict(mm))
    # traced chains for fp32 matmuls
    print("fp32 matmul examples:", mm_ex)

if __name__ == "__main__":
    main()
