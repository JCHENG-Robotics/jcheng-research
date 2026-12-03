import json, glob, numpy as np, mujoco, pyarrow.parquet as pq

KIT = "/tmp/kit_replay_patched"
SCENE = KIT + "/mujoco/scenes/single_arm_tray.xml"
LIM = [(-150., 150.), (0., 180.), (-170., 0.), (-89., 89.), (-89., 89.), (-120., 120.)]
GRIP = 0.0995
m = mujoco.MjModel.from_xml_path(SCENE)
d = mujoco.MjData(m)
groups = [np.flatnonzero((m.geom_bodyid == m.body(f"gripper_link{k}_R").id) & (m.geom_contype != 0)) for k in (1, 2)]


def pct_to_rad(v, lo, hi):
    return np.radians(lo + (v + 100.) / 200. * (hi - lo))


def apply(state14):
    for arm, suf in ((0, "_R"), (7, "")):
        for j, (lo, hi) in enumerate(LIM):
            d.qpos[m.jnt_qposadr[m.joint(f"joint{j+1}{suf}").id]] = pct_to_rad(state14[arm + j], lo, hi)
        op = np.clip(state14[arm + 6] / 100. * GRIP, 0., GRIP)
        d.qpos[m.jnt_qposadr[m.joint(f"gripper{suf}").id]] = op
        d.qpos[m.jnt_qposadr[m.joint(f"gripper_joint1{suf}").id]] = 0.5 * op
        d.qpos[m.jnt_qposadr[m.joint(f"gripper_joint2{suf}").id]] = -0.5 * op
    d.qvel[:] = 0
    mujoco.mj_forward(m, d)


def pad_z(state14):
    apply(state14)
    p1 = d.geom_xpos[groups[0]].mean(0)
    p2 = d.geom_xpos[groups[1]].mean(0)
    return 0.5 * (p1 + p2)[2]


ds = "/home/ums-5090/rjx/piper_x/dataset/1124-100"
S, A, E = [], [], []
for f in sorted(glob.glob(ds + "/data/chunk-*/*.parquet")):
    t = pq.read_table(f, columns=["episode_index", "frame_index", "observation.state", "action"])
    S.append(np.stack(t["observation.state"].to_numpy(zero_copy_only=False)).astype(float))
    A.append(np.stack(t["action"].to_numpy(zero_copy_only=False)).astype(float))
    E.append(np.stack([np.asarray(t["episode_index"]), np.asarray(t["frame_index"])], 1))
S = np.concatenate(S); A = np.concatenate(A); E = np.concatenate(E)
e = E[:, 0]

res = json.load(open(KIT + "/runs/full1124_state/results.json"))
res = {r["episode"]: r for r in res["results"]}
rows = []
for k in np.unique(e):
    msk = e == k
    a = A[msk]; s = S[msk]
    hits = np.flatnonzero((a[:, 6] < 20) & (s[:, 6] > 30))
    if not len(hits):
        continue
    tc = int(hits[0]); tg = min(tc + 10, len(a) - 1)
    zc = pad_z(s[tc]); zg = pad_z(s[tg])
    r = res.get(int(k), {})
    rows.append(dict(ep=int(k), tc=tc, dz_mm=(zg - zc) * 1000, pc_mm=zc * 1000, pg_mm=zg * 1000,
                     picked=bool(r.get("picked")), placed=bool(r.get("placed")),
                     pad_top_tg=r.get("pads_above_box_top_mm"), contact=r.get("both_contact_frames"),
                     above70=zg * 1000 - 450.0))
import statistics as st
for lab, sel in (("picked", [r for r in rows if r["picked"]]), ("not_picked", [r for r in rows if not r["picked"]])):
    print(lab, "n=", len(sel))
    for key in ("dz_mm", "pc_mm", "pg_mm", "above70"):
        vals = [r[key] for r in sel]
        print("  %s med=%.1f q10=%.1f q90=%.1f" % (key, st.median(vals), np.percentile(vals, 10), np.percentile(vals, 90)))
print("\nworst not-picked by dz_mm:")
for r in sorted([r for r in rows if not r["picked"]], key=lambda x: -x["dz_mm"])[:15]:
    print("  ep%02d tc=%d dz=%+.1f pc=%.1f pg=%.1f above70=%+.1f picked=%s contact=%s" % (
        r["ep"], r["tc"], r["dz_mm"], r["pc_mm"], r["pg_mm"], r["above70"], r["picked"], r["contact"]))
print("\npicked with largest dz:")
for r in sorted([r for r in rows if r["picked"]], key=lambda x: -x["dz_mm"])[:8]:
    print("  ep%02d dz=%+.1f pc=%.1f pg=%.1f" % (r["ep"], r["dz_mm"], r["pc_mm"], r["pg_mm"]))
