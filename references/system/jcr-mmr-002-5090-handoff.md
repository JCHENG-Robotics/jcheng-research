# JCR-MMR-002-Agent 1015 handoff (5090, sanitized)

- **Source**: 5090 `~/PycharmProjects/JCR-MMR-002-Agent/HANDOFF_5090.md` (2026-11-02; owner's work)
- **Access**: 2026-12-03
- **Local copy**: this record (the full handoff, sanitized)
- **Related**: [experiments/20261031-jcr-mmr-002-instruction-grasp-agx/](../../experiments/20261031-jcr-mmr-002-instruction-grasp-agx/README.md),
  [jcr-mmr-002-agx-docs.md](jcr-mmr-002-agx-docs.md), the `jcheng-learning` `annot` extra
  (PR #32) and the `jcheng-perception` JCR-MMR-002 bottle-brand docs (PR #80)
- **Sanitized**: `10.51.*`/`192.168.*` → `<site-ip>`; `/home/ums-*` →
  `/home/<site-user>`; Windows user paths → `<windows-user>`; the SSH key path →
  `<ssh-key>`; the user id → `<user>`
- **Boundaries**: the `1015` corpus is internal-only (`consent: not recorded`,
  `redistribution: none`); the detector weights are not absorbed; YOLO-World is
  AGPL-3.0. This handoff is the JCR-MMR-002-Agent's, separate from the JCR-MMR-002-AGX
  `1012-color` docs

---

# HANDOFF_5090 — JCR-MMR-002-Agent / YOLO-World 离线标注与品牌识别（接手文档）

> 写于 2026-11-02 15:55（Asia/Shanghai）。写给**下一个在这台机器上接手的 AI / 人**。
> 本文档描述的是**这台机器（<site-host>）上的现状**，不是 AGX 机器人上的现状，两者不要混。
> 上游权威手册在 AGX（<site-ip>）`/home/<site-user>/jcr-mmr-002run/HANDOVER_AGX.md`，本文不替代它。

---

## 0. 接手 5 分钟 checklist

1. 读 §1（有什么）、§2（数据集 1015 是什么）、§3（环境）
2. 跑 §4 的三条自检命令（只读，不写任何东西）
3. 要跑标注/QA 前，先做 §5 的配置修改 + §6 的 out/ 归档（**不做会静默出错**）
4. 记住 §10 的硬规则：`1015/` 只读、GPU1 不归我们、参数定稿后不许中途改

---

## 1. 这台机器上有什么

```
/home/<site-user>/PycharmProjects/JCR-MMR-002-Agent/
├── 1015/                        1.1 G   LeRobot v3.0 数据集（41 eps / 20652 帧 / 25 fps）
├── YOLO-World/                   87 M   实时两阶段检测演示（YOLO-World + DINOv2 认品牌）
│   ├── stream.py               14 KB   实时主程序（要找的全部核心逻辑都在这里）
│   ├── diag.py                2.8 KB   逐帧诊断：打印 det_conf + DINOv2 相似度排名/余量
│   ├── predict.py             0.8 KB   静态图最小示例（跑通环境用）
│   ├── add_neg.py             3.2 KB   从 debug 存图裁误检目标，入 refs_neg/（黑名单）
│   ├── yolov8m-worldv2.pt      55 M    检测权重（离线质检用这个，透明瓶召回更好）
│   ├── yolov8s-worldv2.pt      25 M    检测权重（轻量版）
│   ├── refs/{coke,fanta,glass,sprite}/*.jpg   品牌参考图，每类 2 张（共 8 张）
│   ├── refs_neg/chips/*.jpg    4 张误检负参考（薯片袋）
│   ├── debug/                  3 张历史存帧
│   └── *.jpg / test.mp4        演示素材（1.png 静态图、test.mp4 约 25s 视频）
└── jcr-mmr-002_agent/
    ├── offline_annot/          1.7 M   路径一：离线全量标注 + 示教质检
    │   ├── detector.py         7.8 KB  两阶段检测器（stream.py 的离线移植版）
    │   ├── annotate.py         6.4 KB  标注主脚本（帧对齐 + 断点续跑 + wrist 事件窗口）
    │   ├── assemble.py         2.9 KB  JSONL → detections.parquet（一框一行长表）
    │   ├── qa.py              10.7 KB  逐 episode 质检 + 复核图
    │   ├── common.py           3.5 KB  元数据加载 / 夹爪闭合事件 / task→品牌映射
    │   ├── config.yaml         1.4 KB  全部路径与参数（**当前是 AGX 路径，必须改**）
    │   ├── run_all.sh          0.3 KB  一键链（PY 也是 AGX 路径，必须改）
    │   ├── README.md / HANDOFF.md       原作者的说明（在 AGX 上写的，路径都是 AGX）
    │   └── out/                1.3 M   1012-color 的旧产物，见 §6
    └── tools/
        └── audit_annotations.py 19 KB  只读审计脚本（不跑模型，numpy+pyarrow 即可）
```

**同步来源与完整性**（2026-11-02 15:44 从 Windows 主机 `C:\Users\<windows-user>\Desktop\JCR-MMR-002-Agent\JCR-MMR-002-Agent` 推送）：
60 个文件逐个 sha256 两两一致，tar sha256 = `a16c0943aa94c2e990f4c34023c79dc306fba754a65fce5518db30cf8daa198a`。
关键文件 sha256（可用于确认没人改过）：

| 文件 | sha256 |
|---|---|
| `YOLO-World/stream.py` | `b5f5220335bbbd9a687de1554b90b8c6d6931182dfbc25e3e3590d67e0f81c04` |
| `jcr-mmr-002_agent/offline_annot/detector.py` | `654fab3c784da6d54c61b875a78780ab440885e1e6f07e6e8c1db41f44b33c81` |
| `jcr-mmr-002_agent/offline_annot/annotate.py` | `e27f6ddabb663fab23c401eb65406f9c3ea2cff7e15a70ad6736fed859bf1db3` |
| `jcr-mmr-002_agent/offline_annot/qa.py` | `7cc3555d053f4f40cd85317f7a56f69eaf2f48e93be88344fd944758f35dda66` |
| `jcr-mmr-002_agent/offline_annot/config.yaml` | `676826d265691c2cb88e34ba90914492250ed748a2524525f1a917ab570c535a` |
| `jcr-mmr-002_agent/offline_annot/run_all.sh` | `f0b1e91c428fcc188853cd6c56e402e7b57cef6e2f62093fdbd2db2b36e19dca` |

**没同步的东西（有意）**：`YOLO-World/weights/clip/ViT-B-32.pt`（338 MB）。现有代码已改用 timm 的
`vit_small_patch14_dinov2`，没有任何脚本引用这个 CLIP 权重，属遗留物。需要时再单独传。

---

## 2. 数据集：这台机器上只有 1015，没有 1012-color

| 项 | `1015/`（本机，1.1 G） | `1012-color/`（在 AGX，1.8 G，**本机没有**） |
|---|---|---|
| episodes / frames | **41 / 20,652** | 63 / 38,067 |
| fps | 25 | 25 |
| 相机 | front / wrist_left / wrist_right，640×480，AV1 | 同 |
| state / action | 16 维（双臂 7+7 + 双夹爪 2，绝对值） | 同 |
| robot_type | `dual_arm_grippers` | 同 |
| task 数 | **4**：BE WTR(玻璃) / Sprite / Fanta / Coca-Cola | 2：BE WTR / Coca-Cola |
| 目录结构 | LeRobot v3.0：`meta/{info.json,tasks.parquet,episodes/}`、`data/chunk-000/`、`videos/` | 同 |

注意：
- 旧代码里的路径/注释/README 全是 **1012-color**；那批 63 集数据**不在这台机器上**。
  要在本机复现 1012-color 的原始数字，得先从 AGX 取（`<site-ip>:/home/<site-user>/PycharmProjects/JCR-MMR-002-Agent/1012-color`），
  AGX 的登录凭据不在这台机器上，需要人工提供。
- 1015 是 4 个 task，品牌映射 `config.yaml` 已经覆盖（`task_brand_rules` 有 BE WTR/Fanta/Sprite/Coca-Cola 四条），**不用改映射**。
- 1015 的 QA 基线**尚未建立**（§7 给出建立方法）。别拿 1012-color 的旧数字当 1015 的验收线。

---

## 3. 本机环境（已实测）

| 项 | 值 |
|---|---|
| 主机 | `<site-host>`，<site-ip>（= <site-ip>，同机双 IP），Ubuntu，登录用户 `<site-host>` |
| GPU | **2 × RTX 5090 32 GB**。**GPU1 长期被别人占用（写文档时 30.9 GB）**，我们只用 GPU0 |
| 磁盘 | `/` 剩 661 G 可用 |
| Python | `/home/<site-user>/miniforge3/envs/jcr-mmr-002act312/bin/python` → 3.12.16 |
| 关键包 | torch **2.11.0+cu130**（cuda available，2 卡）、ultralytics **8.4.193**、timm **1.0.30**、av **15.1.0**、pyarrow **26.0.0**、opencv-python **5.0.0.93**、numpy **2.2.6**、torchvision 0.26.0 |
| DINOv2 权重 | 已在 `~/.cache/huggingface/hub/models--timm--vit_small_patch14_dinov2.lvd142m`，**无需联网下载** |
| 外网 | `curl -I https://hf-mirror.com` 返回 200，可联网 |
| 相机 | **本机没接相机**，`ls /dev/video*` 为空 → `stream.py` 实时模式不可用，改用视频文件/图片 |
| 显示器 | 无 → 跑 cv2 窗口的脚本一律要 `--no-show` |

版本差异提醒：原作者在 AGX 上钉的是 `ultralytics==8.3.241`，本机是 **8.4.193**，cv2 更是 **5.0** 大版本。
检测分数有小数点级波动属正常；**若报错，先怀疑 API 变化，别先改算法参数**。

---

## 4. 三条自检命令（只读，不写数据集）

```bash
PY=/home/<site-user>/miniforge3/envs/jcr-mmr-002act312/bin/python
export CUDA_VISIBLE_DEVICES=0          # GPU1 不是我们的
export HF_ENDPOINT=https://hf-mirror.com

# (1) 环境 + 静态图最小示例：应生成 result.png
cd /home/<site-user>/PycharmProjects/JCR-MMR-002-Agent/YOLO-World
$PY predict.py

# (2) 离线视频演示（实时逻辑全跑一遍，不接相机）：应持续打印 FPS=xx | coke #1 | ...
$PY stream.py --source test.mp4 --no-show

# (3) 逐帧诊断（det_conf + DINOv2 相似度排名 + 余量），确认认品牌逻辑在本机行为一致
$PY diag.py
```

三条都能跑通，说明「检测 → 裁剪 → DINOv2 特征 → 品牌判定」这条链在本机是活的。
`diag.py` 里 margin < 0.05 会打印「余量不足,会退回颜色兜底」——这是**正常判据**，不是故障。

---

## 5. 跑标注/QA 前必须改的两处配置

### 5.1 `jcr-mmr-002_agent/offline_annot/config.yaml`

当前是 AGX 路径（`/home/<site-user>/...`），**在 5090 上直接跑会报文件不存在**。改成：

```yaml
dataset_root:  /home/<site-user>/PycharmProjects/JCR-MMR-002-Agent/1015
refs_dir:      /home/<site-user>/PycharmProjects/JCR-MMR-002-Agent/YOLO-World/refs
refs_neg_dir:  /home/<site-user>/PycharmProjects/JCR-MMR-002-Agent/YOLO-World/refs_neg
weights:       /home/<site-user>/PycharmProjects/JCR-MMR-002-Agent/YOLO-World/yolov8m-worldv2.pt
out_dir:       /home/<site-user>/PycharmProjects/JCR-MMR-002-Agent/jcr-mmr-002_agent/offline_annot/out
```

其余参数（imgsz 1280、conf 0.2、iou 0.5、gripper_close、wrist_window_s、库存窗口、brands、
task_brand_rules）**先全部保持原值**，理由见 §10 一致性红线。
唯一允许调的：`batch: 4 → 16`（32 G 显存、输入只有 640×480；只影响速度不影响结果）。

### 5.2 `jcr-mmr-002_agent/offline_annot/run_all.sh`

第 5 行 `PY=/home/<site-user>/anaconda3/envs/yolo/bin/python`（AGX 的 conda env）改为：

```bash
PY=/home/<site-user>/miniforge3/envs/jcr-mmr-002act312/bin/python
```

跑之前别忘了 `export CUDA_VISIBLE_DEVICES=0`。

---

## 6. `offline_annot/out/` 里是 1012-color 的旧产物 —— 先归档，再跑 1015

当前 `out/` 内容（时间戳都是 10-26，来自 AGX 上的 1012-color 那轮）：

| 文件 | 状态 |
|---|---|
| `annot_front.jsonl` 1.2 MB | **未完成**（AGX 上跑到 index≈5167/38067 就换机了），**没有 .done** |
| `annot_wrist_left.jsonl` 44 KB + .done | 完成 |
| `annot_wrist_right.jsonl` 20 KB + .done | 完成 |
| `detections.parquet` / `detections_meta.json` | 上述部分数据的组装结果 |
| `review/` | 那轮的复核图 |
| `run_all.log` | 0 字节 |

**为什么要归档**：`annotate.py` 的断点续跑是「读 jsonl 最后一行的 index，然后跳过所有 ≤ 它的帧」。
直接在 1015 上跑，它会以为 0–5167 帧已经标好 → 静默跳过 5167 帧、产出错误结果且不报错。

归档命令：

```bash
cd /home/<site-user>/PycharmProjects/JCR-MMR-002-Agent/jcr-mmr-002_agent/offline_annot
mkdir -p out/_archive_1012color
mv out/annot_*.jsonl out/annot_*.jsonl.done out/annot_*.brands.json \
   out/detections.parquet out/detections_meta.json out/review out/run_all.log \
   out/_archive_1012color/ 2>/dev/null
```

---

## 7. 跑 1015：冒烟 → 全量 → 组装 → QA

```bash
cd /home/<site-user>/PycharmProjects/JCR-MMR-002-Agent/jcr-mmr-002_agent/offline_annot
export CUDA_VISIBLE_DEVICES=0
PY=/home/<site-user>/miniforge3/envs/jcr-mmr-002act312/bin/python

# 7.1 冒烟：ep0 前 150 帧，打印 fps 和框数
$PY annotate.py --camera front --only-episodes 0 --limit-model-frames 150
wc -l out/annot_front.jsonl && head -2 out/annot_front.jsonl

# 7.2 全量（front 20652 帧 ≈ 10–30 分钟；wrist 各几百帧）
rm -f out/annot_*.jsonl out/annot_*.jsonl.done      # 清掉冒烟产物，避免续跑错位
bash run_all.sh                                     # 已按 §5.2 改过 PY
wc -l out/annot_front.jsonl                          # 期望 == 20652

# 7.3 只读审计（可选但推荐，numpy+pyarrow 即可，不占 GPU）
$PY ../tools/audit_annotations.py --dataset-root ../1015 --json out/audit_summary.json
```

**1015 基线要先建**（原 HANDOFF 的基线数字是 1012-color 的，不能直接用）：

```bash
cd /home/<site-user>/PycharmProjects/JCR-MMR-002-Agent/jcr-mmr-002_agent/offline_annot
$PY - <<'PY'
import yaml
from common import load_dataset_meta, load_frames_arrays, gripper_close_events, task_to_brand
cfg = yaml.safe_load(open("config.yaml"))
info, eps = load_dataset_meta(cfg["dataset_root"])
data = load_frames_arrays(cfg["dataset_root"])
gc = cfg["gripper_close"]
ev = {ep: gripper_close_events(data["action"][data["episode_index"] == ep],
                               gc["hi"], gc["lo"], gc["hold_frames"])
      for ep in range(len(eps["episode_index"]))}
print("episodes", len(eps["episode_index"]), "frames", info["total_frames"])
print("events per ep", {k: v for k, v in ev.items()})
print("eps without event", [k for k, v in ev.items() if not v])
PY
```

期望：41 个 episode、20652 帧；闭合事件总数 ≤41（1012-color 是每集 1 次，1015 要实测确认；
`eps without event` 若为空说明同样规整）。

**冒烟要检查的三件事**（这三条不过，全量跑了也是废数据）：
1. ep0 前 150 帧里，货架窗口内有稳定检出的瓶子框（det_conf ≥ 0.2），品牌与 task 文本一致
   （task 用上面脚本打印，再按 task_brand_rules 对品牌）；
2. 没出现「整帧 0 框」或「满屏框」；双 prompt 造成的**近似重复框是已知行为**（同瓶两框 IoU≈1），
   QA 靠位置聚类去重，**不要**为它加 agnostic_nms；
3. 品牌分布的 margin：若大量框走颜色兜底（via_color=1），说明 refs 不够贴现场，
   记下来，按 §9 的纪律补参考图后**全量重标**。

---

## 8. 产物格式（下游要直接吃，字段别改）

`out/annot_<cam>.jsonl` —— 每帧一行（`i` = 数据集全局 index，可与 `data/chunk-000/file-000.parquet` 直接 join）：

```json
{"i":1234,"ep":3,"fr":56,"t":2.24,
 "b":[[x1,y1,x2,y2, det_conf, brand_idx, margin, via_color, neg_hit], ...]}
```

- `brand_idx` → `out/annot_<cam>.brands.json` 的 `brands` 列表下标（顺序 = `refs/` 目录名排序：coke, fanta, glass, sprite）。**-1 = 命中负参考图（判为误检）**。
- `via_color`：1 = 参考图余量不足、走了 HSV 颜色规则。
- `neg_hit`：1 = 该框被判为误检（薯片袋等），下游应当**丢弃**。

`out/detections.parquet` —— 一框一行的长表，schema：
`camera, index, ep, fr, det_i, x1, y1, x2, y2, det_conf, brand_idx, margin, via_color, neg_hit`

`out/qa_report.json` —— 每 episode 一条：`verdict` ∈
`OK / LABEL_MISMATCH / NOT_PICKED / WRIST_UNVERIFIED / DROP_TIME_MISMATCH / AMBIGUOUS_MULTI / NO_GRIPPER_EVENT`
+ 证据字段（shelf / dropped / drop_time_s 等），`out/review/*.jpg` 是 FLAGGED 的复核帧。

**下游用途**（这套东西存在的理由）：
1. 按 `verdict` 生成训练用 episode 白名单 → ACT / π0.5 训练时 `--dataset.episodes=[...]`；
2. `detections.parquet` 作为「路径二 act_cond」的**目标条件特征**（每帧目标框 → token）。
   一旦定稿，后续任何重跑必须用**同一套检测参数**（权重/imgsz/conf/refs/聚类半径），否则特征分布漂移。

---

## 9. 现在这套检测的已知弱点（别当它已完工）

1. **refs 太少**：每类只有 2 张参考图（原作者建议 5–10 张，覆盖实际距离/角度）。
   1012-color 上实测 **fanta 歧义率 ~0.79**（走颜色兜底占比高），芬达↔可乐最容易混。
2. **透明玻璃瓶依赖 imgsz=1280**：换成 960/640 召回明显掉。要改 imgsz = 全量重标 + 重验。
3. **refs_neg 只有 4 张薯片袋**：现场出现新干扰物（其他零食、纸盒）会漏检成瓶子。
   采集方法：`stream.py` 按 `s` 存帧到 `debug/` → `add_neg.py <名字> [x y w h]` 裁进 `refs_neg/<名字>/`。
4. **颜色兜底规则是硬编码的 HSV 阈值**（`classify_by_color`），换灯光/曝光会失准；
   它只在参考图余量 <0.05 时兜底，别指望它是主力。
5. **不是真品牌分类器**：DINOv2 + HSV 是「最近邻认形状+颜色」。要更强得另起分类头，
   但**不要在现有产物上原地改判**，要新开 out 目录并全量重跑。
6. `qa.py` 里 `FPS = 25.0` 是写死的常量，`CLUSTER_R=50 / LOC_R=60` 是 1012-color 的现场几何标定值；
   1015 若换过货架/相机高度，这些要在复核图上重新核一遍。

---

## 10. 硬规则（违反会污染数据或影响别人）

1. `1015/`（以及将来可能取回的 `1012-color/`）**只读**：不写、不改、不删。所有产物只写 `out/`。
2. **参数一致性红线**：检测权重、imgsz、conf、refs、聚类半径一经定稿供下游使用，
   中途改参 = 之前标注全部作废，必须全量重标并在报告里写明。
3. **GPU1 不是我们的**：别人在跑任务。一律 `export CUDA_VISIBLE_DEVICES=0`；
   不要 `nvidia-smi` 后 kill 别人的进程。
4. **不要在没明确指令时重训/替换检测权重**（`yolov8m-worldv2.pt` 是现场验证过的）。
5. **不要让 `config.yaml` 里残留 `/home/<site-user>` 路径**：那是 AGX 上的路径，在本机会静默指向不存在的文件。
6. **不要动 AGX 机器人**（<site-ip>，双臂 + JCR-MMR-002 底盘）：本机这堆代码是**离线**的。
   要上机联调必须先读 AGX 上的 `HANDOVER_AGX.md`，且那是另一套凭据。
7. 大改动（改检测逻辑、换模型、改 QA 判据）前，先在本文件末尾追加一条「变更记录」，
   写清动机、改动、影响面、如何回滚。

---

## 11. 上游背景（为什么有这堆东西，一句话版）

JCR-MMR-002 是双臂 + 夹爪 + AMR 底盘的机器人，任务是从货架按**品牌**取瓶。数据流有两条：

- **路径一（本目录 `offline_annot`）**：对数据集逐帧两阶段检测（YOLO-World 找瓶 + DINOv2/HSV 认品牌），
  再结合动作流（夹爪闭合事件、货架库存消失、腕相机品牌）核验每条示教，产出 episode 白名单 + 目标框特征。
- **路径二（act_cond）**：把目标框作为条件喂给 ACT。

2026-11-02 在 AGX 真机上的决定性结论（详见 AGX 的 `HANDOVER_AGX.md` §13）：
纯 YOLO+ACT 闭环**抓不住**，根因不是检测，而是 ACT 拿不到「目标框」这一路信息（单瓶场景 = 目标盲），
且腕部相机尺度是致命 OOD。当前主线在评估 **π0.5（VLM 语义 grounding + 语言选品牌）** 与
**几何 3D 抓取**（深度 + 内外参，收尾最后 1–2 cm）。
→ 对这份代码的影响：**检测/品牌识别的价值取决于下游谁在用**。
做 π0.5 时 YOLO-World 主要当「离线数据筛选 + 评估探针」，不再是在线抓取的必要通道；
做几何抓取时，检测框 + 深度是目标 3D 坐标的入口，价值更高。
接手时先问清楚「当前主线是哪个」，再决定要不要把力气花在检测精度上。

---

## 12. 建议接手顺序

| 优先级 | 事 | 判据 |
|---|---|---|
| P0 | §4 三条自检 + §3 环境确认 | 三条命令都跑通，`diag.py` 认品牌结果与素材一致 |
| P1 | §5 改配置 + §6 归档 out/ | `grep -rn "/home/<site-user>" jcr-mmr-002_agent/offline_annot/` 只剩文档里的说明 |
| P2 | §7 冒烟 + 建 1015 基线 | 150 帧有稳定检出；事件统计出来；品牌与 task 一致 |
| P3 | 全量 `bash run_all.sh` + `qa.py` | `wc -l out/annot_front.jsonl` == 20652；verdict 汇总合理；歧义率表记下来 |
| P4 | 下游衔接（白名单 / 特征 / 补 refs） | 与主线需求对齐后再动，别先优化检测精度 |

---

## 13. 参考文档索引

| 文档 | 位置 | 说明 |
|---|---|---|
| 本文 | `/home/<site-user>/PycharmProjects/JCR-MMR-002-Agent/HANDOFF_5090.md` | 本机现状与接手须知（唯一权威） |
| `offline_annot/HANDOFF.md` | 本目录 | 原作者写给「换高性能主机」的交接，算法/验证基线写得很细；**路径全是 AGX 的** |
| `offline_annot/README.md` | 本目录 | 运行方式与产物格式的精简版 |
| `YOLO-World/stream.py` 注释 | 本目录 | 两阶段检测的**原始实现**，detector.py 是它的逐函数移植；差异写在 detector.py 文件头 |
| `AGX:/home/<site-user>/jcr-mmr-002run/HANDOVER_AGX.md` | AGX 机器 | 真机链路、实验矩阵、失败根因；本文 §11 的来源 |

---

## 14. 变更记录

| 时间 | 变更 |
|---|---|
| 2026-11-02 15:44 | 从 Windows 主机同步 YOLO-World + offline_annot + audit_annotations.py（60 文件，sha256 全等）；未含 `weights/clip` |
| 2026-11-02 15:58 | 写本文件；未改动任何代码/配置/数据集 |
