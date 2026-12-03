# Per-layer profile summary (trtexec --dumpProfile, 8 iterations, avg per iteration)

The tables below are regenerated from `logs/trtexec_profile.txt` (old engine) and
`logs/trtexec_profile_attn.txt` (fp16 attention/RoPE engine) by the ad-hoc
classifier in this record; layer names are TensorRT fused-kernel names.

- Old engine: 3736 layers, summed layer time **207.4 ms/iter**
- New engine: 3582 layers, summed layer time **198.7 ms/iter**
- Wall clock: 105.4–105.6 ms → **99.41 ms**; the engine overlaps independent layers on
  7 auxiliary streams, so the summed layer time is ~2× the wall time.

| Category | Old n | Old ms/iter | New n | New ms/iter |
|---|---:|---:|---:|---:|
| matmul | 474 | 47.41 | 480 | 66.27 |
| transpose / reshape | 1143 | 33.34 | 1057 | 35.27 |
| linear / Gemm | 867 | 30.50 | 867 | 30.18 |
| softmax | 175 | 3.59 | 193 | 31.13 |
| vision/text masked softmax (fp32 in old) | 34 | 33.57 | 0 | 0.00 |
| cast | 287 | 12.74 | 280 | 13.79 |
| fused attention op | 36 | 23.71 | 0 | 0.00 |
| move | 260 | 10.36 | 260 | 9.99 |
| rmsnorm (fp32) | 361 | 3.73 | 361 | 3.90 |
| concat | 22 | 3.66 | 22 | 2.78 |
| elementwise | 25 | 2.00 | 25 | 2.28 |
| cumsum | 1 | 1.05 | 1 | 0.85 |
| other | 14 | 0.35 | 29 | 1.43 |
| conv (vision stem) | 3 | 0.67 | 3 | 0.67 |
| gather/scatter/slice | 30 | 0.53 | 0 | 0.00 |
| nonzero + DtoH shape copy | 4 | 0.18 | 4 | 0.13 |

## Graph-position buckets (old engine, `_myl15_<id>` order)

Prefix = vision encoder + language prefill; each 600-id bucket after ~1200 is one
denoise step (4.84–5.30 ms summed per step).

| ids | ms/iter |
|---|---:|
| 0–599 | 77.20 |
| 600–1199 | 56.64 |
| 1200–1799 | 13.58 |
| 1800–2399 | 9.65 |
| 2400–2999 | 7.63 |
| 3000–3599 | 7.38 |
| 3600–4199 | 7.24 |
| 4200–4799 | 7.46 |
| 4800–5399 | 8.02 |
| 5400–5999 | 7.81 |
| 6000–6599 | 3.52 |

The new engine's layer names do not carry the `_myl15_` suffix, so the same
bucket table is only available for the old graph; the category totals above are
the comparable view. The wall-clock reduction (6.2 ms) is consistent with the
category delta: the attention/softmax group (old fp32 masked softmax 33.57 +
fused SDPA 23.71 + decomposed softmax 3.59 = 60.9 ms/iter) becomes 31.1 ms/iter
of fp16 softmax, while matmul rises +18.9 ms because the fused SDPA layers are
now materialised as explicit fp16 matmuls; net ≈ −10.9 ms summed and −6.2 ms
wall after the 7-stream overlap.
