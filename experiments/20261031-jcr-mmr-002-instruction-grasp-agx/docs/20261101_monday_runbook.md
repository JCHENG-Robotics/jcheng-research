# 周一真机 Runbook（2026-11-02）

> 一页纸命令见 `20261031_monday_quickcard.md`；本文件是"为什么这么做 + 怎么记录"的现场执行手册。
> **判据、阈值、权重切换规则都是预注册的，现场不要改。**

## 0. 目标与判据

| 阶段 | 次数 | 正确品牌 | 抓取成功 |
|---|---|---|---|
| Day-1 pilot（60） | 60 | ≥59 | ≥54 |
| Day-2 正式（150） | 150 | ≥142 | ≥129 |

判据是单侧 95% Wilson 下界 ≥ 目标（brand 0.90 / grasp 0.80），由 `trial_log.py summary` 自动算。
pilot 通过才做正式；正式通过才写"达标"。

## 1. 时间表

| 时间 | 事项 | 产出 |
|---|---|---|
| 08:30–09:00 | 取包、sha 校验、拍 check_imgs | 包解到 `~/jcr-mmr-002agx`，4 张图 |
| 09:00–09:40 | `jcr-mmr-002_monday_gate.sh` 跑闸门（G1–G6） | 全 PASS 才继续 |
| 09:40–10:00 | 机器人接口核对 P1–P9（清单 §5）、回 home、试夹爪 | 能安全发动作 |
| 10:00–12:00 | pilot 60 次 | `trials_day1.csv` |
| 13:30–15:30 | 正式 150 次（pilot 通过后） | `trials_day2.csv` |
| 15:30–16:00 | summary、回传数据、写当日结论 | 结论 + 文件 |

## 2. 到机台：取包与校验

```bash
scp '<site-user>@<site-ip>:~/jcr-mmr-002run/dist/jcr-mmr-002agx_bundle_*.tar.gz' .
scp '<site-user>@<site-ip>:~/jcr-mmr-002run/dist/jcr-mmr-002agx_bundle_*_MANIFEST.sha256' .
scp '<site-user>@<site-ip>:~/jcr-mmr-002run/dist/jcr-mmr-002agx_bundle_*_README_DEPLOY.md' .
M=$(ls -t *_MANIFEST.sha256 | head -1); T=$(ls -t jcr-mmr-002agx_bundle_*.tar.gz | head -1)
tar xzf "$T" -C $HOME && cp "$M" $HOME/ && (cd $HOME && sha256sum -c "$M" | tail -2)   # 79/79 成功
```

## 3. check_imgs 拍摄规范（G2 能不能过的关键）

放到 `~/jcr-mmr-002agx/check_imgs/`（gate 默认读 `$ROOT/check_imgs`；也可用 `JCR-MMR-002_IMGS` 覆盖）：

| 文件 | 要求 |
|---|---|
| `front.png` | 前视相机、正对货架略高，看得见整排瓶和货架前沿；**不要用数据集里的图** |
| `wl.png` / `wr.png` | 对应腕部相机在"抓取前一刻"姿态：目标瓶在画面中央、**瓶宽 120±12 px**（与训练一致）；离太远/太近 G2 都会 FAIL |
| `offlane_front.png` | 用合成探针生成（见下），不要手拍 |

```bash
cd ~/jcr-mmr-002agx/scripts
python jcr-mmr-002_make_offlane_probe.py --front ~/jcr-mmr-002agx/check_imgs/front.png \
    --box x1,y1,x2,y2 --cx 300 --out ~/jcr-mmr-002agx/check_imgs/offlane_front.png
```

`--box` 用检测结果里目标瓶的框（G3 会打印 `target bbox`）。缺 `offlane_front.png` 时 G4 自动跳过，其余照跑。

## 4. 09:00 闸门（一条命令）

```bash
cd ~/jcr-mmr-002agx/scripts
bash jcr-mmr-002_monday_gate.sh --list     # 先看将跑什么
bash jcr-mmr-002_monday_gate.sh            # G1 preflight → G2 calib → G3 单帧 → G4 off-lane → G5 rehearsal → G6 shadow
```

通过标准：G1 FAIL=0；G2 overall PASS/WARN；G3 打印 `IMAGE_CHECK OK`；G4 `policy=offlane / reason=off_lane`；G5 8/8 ok。

也可以只用 wrapper 串起全天（`bash jcr-mmr-002_monday_run.sh <cmd>`，脚本在 `scripts/`）：`status` 看部署/试次表/现场图 → `gate`（等价上面）→ `new --n 60` 生成试次表 → `loop` 逐条跑并自动填表（`arm_mismatch` 会停并提示换臂）→ `summary` 出 Wilson 判据 → `accept day1` 出 `acceptance_report.md/json`（自动判 ACCEPTED/PILOT/…）→ `archive` 打包 CSV/trial_logs/gate_rehearsal/验收报告便于回传。去现场前请用 07:4x 之后的包：wrapper 按自身位置定位部署根（可在任意解包目录运行）、`new` 默认 60 条、`next/loop` 真机默认 `--live`（传 `--replay-ep` 时自动不 live）、`archive` 只打包存在的文件。`gate` 子命令会自动把部署根传给闸门（09:0x 修复；解包到任意目录都可跑）。

单帧自测时 `--instruction` 必须与照片里的目标品牌一致（`check_imgs/front.png` 是玻璃瓶 → 用「拿一瓶玻璃瓶」）；指令品牌不在画面会打印 `IMAGE_CHECK NO_ACTION: ... no_matching_detection`，**这是正常行为，不是故障**。

**G2 overall=FAIL 会当场停（exit 4）**：先物理调腕部相机高度/俯角（尺度 0.9–1.1）。
救援权重**不能把 G2 变 PASS**（G2 只用检测器量瓶宽，不经过 ACT），只能在物理实在调不动时减轻动作误差；
此时以工程验证模式继续，并在报告里记录腕部超差：

```bash
export JCR-MMR-002_RESCUE_CKPT=~/jcr-mmr-002agx/ckpt/rescue_m13
JCR-MMR-002_CKPT=$JCR-MMR-002_RESCUE_CKPT JCR-MMR-002_ALLOW_CALIB_FAIL=1 bash jcr-mmr-002_monday_gate.sh   # G2 记 PASS(FAIL→WARN)
python jcr-mmr-002_engine_image_check.py --front ~/jcr-mmr-002agx/check_imgs/front.png --wl ~/jcr-mmr-002agx/check_imgs/wl.png \
    --wr ~/jcr-mmr-002agx/check_imgs/wr.png --instruction 拿一瓶玻璃瓶 --arm right --ckpt $JCR-MMR-002_RESCUE_CKPT --device cuda
```

只做离线演练、明知用样例图时才加 `JCR-MMR-002_ALLOW_CALIB_FAIL=1` 前缀。

## 4.5 Plan B：AGX 装不上 torch/lerobot 时（策略跑 2080Ti）

触发：AGX 上 `import lerobot` / `import torch` 装不起来（JetPack 版本不兼容、无 aarch64 轮子），且包内 wheels 也装不上。
此时策略进程留在 2080Ti（GPU），AGX 只做取图 + 机器人 RPC + HTTP（只需 python3 + numpy，不需要 torch/lerobot；**cv2 可选**：有 cv2 走 JPEG，没有时客户端自动改用纯 Python PNG，服务端同样能解）。

```bash
# ① 2080Ti（解包根 ~/jcr-mmr-002agx）起服务：
python scripts/jcr-mmr-002_policy_service.py --port 8770 --ckpt ckpt/candidate_m14 --mode erase \
    --K 10 --device cuda --offlane_ckpt ckpt/offlane --offlane_mode mark
# ② AGX 先确认能通：
curl -s http://<site-ip>:8770/health
#    或一条命令做客户端运行时自检（python/numpy/PNG 编码 + /health，不碰 torch）：
python scripts/jcr-mmr-002_policy_client.py --check --url http://<site-ip>:8770
#    期望输出：CHECK : PASS（AGX 上 cv2 可能是 no，会自动用纯 Python PNG，属正常）
# ③ 机器人链路用 HTTP 回放自检（AGX 上，不需要 torch）：
python scripts/jcr-mmr-002_robot_adapter_template.py --replay-ep 6 --instruction 拿一瓶玻璃瓶 \
    --arm right --K 10 --policy-url http://<site-ip>:8770
# ④ 策略机上一条命令验证整条 Plan B（自起服务→ep6→off-lane→三行汇总）：
JCR-MMR-002_IMGS=$HOME/jcr-mmr-002agx/check_imgs bash scripts/jcr-mmr-002_planb_smoke.sh
# ⑤ 闸门加 G7 健康检查：
JCR-MMR-002_POLICY_URL=http://127.0.0.1:8770 bash scripts/jcr-mmr-002_monday_gate.sh --skip-gpu
```

已实测（2026-11-01 08:2x 复验，包内权重）：`jcr-mmr-002_policy_client.py --check` → **CHECK PASS**（python 3.12.13 / numpy 2.2.6 / PNG 编码 OK / health OK）；
`jcr-mmr-002_planb_smoke.sh` 现多一行 `client : PASS`；health OK、ep6 回放 `grasped` 26 iters（wrist OK / setpoint_ok True / clipped 0）、
off-lane HTTP 返回 `policy=offlane / align.err_px=-128.3`、`/step` 延迟 p50 81.6 ms / p95 89.3 ms（2.5 Hz 够用）。
注意：wrist_verify 的 `setpoint_ok` 只在**夹爪闭合帧**为 True，接近帧 False 属预期；该路径的 ndarray 500 bug 已修。

**图像质量与腕部复核（2026-11-01 05:5x 加固，已在包内）**：
- HTTP 客户端默认 **JPEG quality=95**（`JCR-MMR-002_JPEG_QUALITY` 可改；`JCR-MMR-002_IMG_CODEC=png` 强制无损）。q88 会把抓取前帧的芬达检出从 0.457 压到 0.145、同时留下夹爪手指的 glass 假阳性 0.318 → 复核翻成 WRONG_BRAND；q95 恢复（芬达 0.367 > 手指 0.331）。
- 引擎会丢弃「贴图像底边、高度 < 35%」的 **glass 假阳性框**（夹爪两根黑手指）。63 集离线回归：闭合帧正确 56→57/63，闭爪前一帧 54/63 持平（仅 1 例真玻璃瓶位置偏低变 UNVERIFIED，不否决抓取）。
- 闭爪帧被瓶子挡住、检测不到时，adapter 自动用**闭爪前一帧**复核（verdict 里 `verify_source=preclose`）；芬达 ep20 实测 OK、setpoint_ok True。
- **Plan B 全链路已按 8 集演练**（同一服务、q95+preclose）：brand 8/8、setpoint_ok 8/8、failures=[] → 与本地引擎路径结果一致（logs/rehearsal8_http.log）。
- **跨主机实测（11-01 10:5x，5090 客户端 → 2080Ti 服务，真实 LAN）**：客户端自检 PASS；adapter 跨机回放 ep6/ep0/ep20/ep34/ep36 品牌 5/5、setpoint 5/5；20 步 `/step` p50 150.8 ms / p95 178.0 ms，off-lane execute p50 154 ms（首次 512 ms 是一次性建 pipe）→ 400 ms chunk 预算仍够。5090 已恢复上线，必要时可把服务迁到 5090。
- `UNVERIFIED` 不否决抓取（runner 会把 grasp 留空让人确认）；只有 `WRONG_BRAND` 才按失败处理。
- **06:5x 复核再加固（默认生效，无需改命令）**：选框改为「离腕部设定点最近」（center 先验，避免画面边缘异品牌高分框抢走，如 ep0 真玻璃 0.306 被芬达 0.737 压过）；0.2 无框时用 0.12 再检一次，只接受距设定点 ±90/110 px、宽 70–170 px 的候选；adapter 默认 `--wrist-vote 5`：闭爪帧 UNVERIFIED/WRONG_BRAND 时用闭爪前 5 帧投票（**只统计检出帧**，WRONG 需 ≥2 票 OK 才覆盖，原判记在 `closed_verdict`）。63 集整链回放：品牌 63/63、链内抓取代理 61/63、failures 0（训练集内，不是真机成功率）。

## 4.6 腕部尺度对不上时的第二选择：运行时 rescale（G2 量出、物理调不动才用）

触发：G2 overall=FAIL/WARN，但相机安装位/焦距锁死、当场无法物理对齐。**首选永远是物理对齐**，本条只是工程补救。

```bash
# ① 看 calib 量出的建议系数（两种任选其一）：
python jcr-mmr-002_calib_check.py --front ~/jcr-mmr-002agx/check_imgs/front.png --wl ~/jcr-mmr-002agx/check_imgs/wl.png \
    --wr ~/jcr-mmr-002agx/check_imgs/wr.png --arm right --device cuda
#   输出里找 `engine fix option: --wrist_rescale 1.31`（或 JSON 的 views.wrist_right_best.engine_wrist_rescale）
# ② 整条闸门带系数重跑：G2 会记 PASS+WARN（mitigation，不是真对齐）
JCR-MMR-002_WRIST_RESCALE=1.31 bash jcr-mmr-002_monday_gate.sh
# ③ 非闸门路径同样可用（三处读同一个数）：
python jcr-mmr-002_engine_image_check.py ... --wrist_rescale 1.31
python jcr-mmr-002_robot_adapter_template.py ... --wrist_rescale 1.31
python jcr-mmr-002_policy_service.py ... --wrist_rescale 1.31     # Plan B：服务端做校正，机器人侧不用改
```

效果与边界（2026-11-01 04:0x 实测）：
- 闭环仿真（test8、K=10、distract=2）base 直接 0.2310 → 腕图 1.3× 变差到 0.2617 → 引擎 rescale 后 0.2390，**恢复约 7 成损伤**。
- 开环 eval_ood_wrist：base 1.3× +53.2% → rescale 后 +26.6%（仍有残留）；1.5× +95.5% → 补救后仍差，必须物理对齐。
- **救援权重 M13 不要叠加 rescale**：M13 训过 wzoom，本来 1.3× 只 +7.7%（开环 fix 后 +3.0%）；但闭环里 M13 zoom1.3 = 0.2229，加 fix 反而 0.2420 —— M13 对重采样/模糊敏感（blur1.2 已 +13.2%）。
- 结论：rescale 只对 **base（未做 wzoom 训练）** 有效且只能恢复大半；报告里必须写「mitigation + 系数 + 仍未对齐」。
## 5. 机器人接口核对 P1–P9

按 `20261031_deploy_checklist.md` §5：关节顺序/单位、动作通道映射、动作权、25 Hz 控制、夹爪刻度（左空闲 0.02 / 右 0.00）、home 位、急停、chunk 10 重规划。
**不通过不发动作。**

**P1–P4 只读探针（2026-11-01 新增 `--probe-io`，不发动作、不加载策略）**：填好 `RobotIO` 四方法后先跑：

```bash
cd ~/jcr-mmr-002agx/scripts
python jcr-mmr-002_robot_adapter_template.py --probe-io 3 --live   # 真机
python jcr-mmr-002_robot_adapter_template.py --replay-ep 6 --probe-io 3   # 离线演练同一路径
```

通过标准：输出 `PROBE_IO: PASS (cameras front, wrist_left, wrist_right, state16 ok) -> 可以进 P5-P9`。
它会逐帧打印三相机 shape/dtype/min/max/mean/std 与 state16 形状/有限性/两臂夹爪读数；FAIL 会列出具体问题（缺 key、非 HxWx3、非 uint8、常量帧=相机没出图、state 非 16 维或 NaN）。Plan B 机器人侧只要 numpy，同样能跑（AGX-min 已模拟验证）。

**P8c 前视相机几何自检（清单 §5 的 P8c；2026-11-01 10:0x 新增 `jcr-mmr-002_front_lane_check.py`，纯推理、不发动作）**：
G2 只量腕部相机；前视相机若被碰移位，货位先验（右 428/545、左 180/292）、off-lane 路由和 ACT 看到的图像位置都会偏。做法：把一瓶放到该臂**内档训练货位**（右 428、左 180；±20 px 内），拍一张 front，然后：

```bash
cd ~/jcr-mmr-002agx
python scripts/jcr-mmr-002_front_lane_check.py --front check_imgs/front.png --instruction 拿一瓶玻璃瓶 --arm right --expect-lane 428
```

判据：PASS = |dx|≤40 px；WARN = 40–70 px（lane 先验还能触发，但 ACT 看到的是训练外位置，记下来继续、pilot 里留意）；FAIL = >70 px（相机被移位，先物理回正再 pilot，不要靠调参）。
**必须带 `--expect-lane`**：不带时脚本只给 ADVISORY——右臂 428 与 545 相差 117 px，整体平移会被隔壁货位“装成”正常（开发时 shift+90 被误判过一次 PASS）。
2080Ti 实测（2026-11-01 10:0x）：样例 `front.png` 玻璃瓶 cx=431.1 → PASS(+3.1)；合成整体平移 +50 px → WARN(+53.5)，+90/+140 px → FAIL；ep34 左货位帧 cx=179.3 对 180 → PASS，对 292 → FAIL(-112.7)；空白图 → FAIL(no detection)；`--arm auto` 由 expect 推断臂。

**P8d 腕部相机安装尺度自检（2026-11-01 10:2x 新增 `jcr-mmr-002_wrist_scale_check.py`，第 24 个脚本，位姿无关、不发动作）**：
G2 的瓶宽判据要摆到预抓取位姿才准；想先确认「相机是不是装歪了」时用这个。夹爪两指刚性固定在腕相机上，工具用它与训练集参考帧的 SIFT 相似变换直接量相机尺度。做法：机器回 HOME、夹爪张开、爪前不要放瓶子：

```bash
cd ~/jcr-mmr-002agx
python scripts/jcr-mmr-002_wrist_scale_check.py --wl check_imgs/wl.png --wr check_imgs/wr.png
```

判据：PASS |s−1|≤0.05；WARN ≤0.10；FAIL 其余（会打印 `export JCR-MMR-002_WRIST_RESCALE=<scale>` 建议值）；UNKNOWN = 匹配点不足或 mad>0.03（通常是瓶子挡住夹爪 / 画面太暗，重拍即可，不是失败）。
**读法**：PASS 但 G2 瓶宽 FAIL ⇒ 相机安装没问题，问题是瓶子距离/位姿 → 按 §3 的预抓取位姿重拍；只有 FAIL 才动物理安装或做运行时 rescale。
2080Ti 实测（2026-11-01 10:2x）：训练集内跨集 right 1.0002±0.0007、left 1.0017±0.0048；合成 zoom 1.2×/1.3× → 1.2033/1.3004；真实样例 wl 1.0212、wr 1.0010 → PASS（即样例图里安装本身正常，G2 FAIL 是瓶子太远）；近抓取帧被遮挡 → UNKNOWN(scale 0.83, mad 0.057)；空白图 → UNKNOWN(no_match)。
鲁棒性（10:4x 实测）：±3° 倾斜、±20% 亮度、±20 px 平移、σ1.5 模糊、JPEG q95 下估计仍 ≈1.00（不误判）；1.05–1.3× 的估计误差 ≤2.4%；**1.5× 会一律 UNKNOWN**（夹爪出 ROI，如实拒绝）→ 遇到就先去物理/G2 修安装；单次 UNKNOWN 先按提示重拍一张，不要急着换相机。

P5 选臂（2026-11-01 补）：adapter 在真机发第一条动作前会做一次选臂预检（检测一帧 + lane 先验）。
若 `--arm` 与画面里的货位不一致，会立刻返回 `arm_mismatch` 并在 `hint` 里写该用哪只手（不会用错手抓）；
不确定时用 `--arm auto` 让引擎自己选。离线演练（2080Ti 已实测）：
`--replay-ep 6 --arm right --arm-check` → 玻璃瓶右货位，正常 grasped；
`--replay-ep 34 --arm right --arm-check` → 同品牌左货位，返回 `arm_mismatch`（hint 提示 `--arm left`），改 `--arm left` 后 grasped（20 iters、setpoint_ok）。
Plan B 下预检也走 HTTP（`/detect`+`/suggest_arm`），ep34 错手同样返回 `arm_mismatch`（已实测）。
P9 见表；选臂预检失败属于**安全停**，不计抓取失败、但要记进 CSV `notes`。

## 6. pilot 60 次（Day-1）

1. 生成试次表（乱序、左右臂 × 4 品牌均衡）：

```bash
cd ~/jcr-mmr-002agx/scripts
python trial_log.py new --out ~/trials_day1.csv --n 60
```

1b. **用 `jcr-mmr-002_trial_runner.py` 跑并自动填表（推荐；2026-11-01 新增，2080Ti 离线与 Plan B 两条路径均已实测）**：它按表取下一条未完成试次，把品牌 token 翻成中文指令跑一次 adapter，自动填 `time/detected_brand/target_ok_det/picked_brand_ok/dur_s/mode/notes`，只让操作员确认「品牌对不对 / 抓起没有 / 抬多高」；原始结果另存 `trial_logs/trial_<n>_*.json`（含 shadow JSONL），CSV 格式与 `trial_log.py summary` 完全兼容。

```bash
cd ~/jcr-mmr-002agx/scripts
python jcr-mmr-002_trial_runner.py --csv ~/trials_day1.csv --list          # 看进度（* = 未完成）
python jcr-mmr-002_trial_runner.py --csv ~/trials_day1.csv --next --live   # 跑下一条（本地引擎）
# Plan B（AGX 只发 HTTP，策略在 2080Ti）：
python jcr-mmr-002_trial_runner.py --csv ~/trials_day1.csv --next --live --policy-url http://<site-ip>:8770
# adapter 跑挂时手工补录一行：
python jcr-mmr-002_trial_runner.py --csv ~/trials_day1.csv --trial 7 --fill --brand-ok 1 --grasp 0 --note "adapter 解析失败"
```

- 选臂预检硬停（`arm_mismatch` / `arm_selection:*`）**不写表**：按提示加 `--arm left`（或 `--arm auto`）重跑，避免把操作员选臂错误算成模型失败。
- `--replay-ep 6` 是协议演练，默认只演练不写表（加 `--write-replay` 才写、`mode=replay`，别混进正式统计）。
- 离线用 `next --replay-ep N` 时，当前行的品牌/臂要与该集一致（`--list` 找对应品牌行或 `--trial N`），否则返回 `no_matching_detection`（正常，非故障）。
- 真机上如果 RobotIO 还没接好，adapter 会报 NotImplementedError；先按 P1–P9 接好再用 runner。
- 复核来源看 `notes`：`verify=preclose`（单帧回退）或 `verify=preclose_vote k/n`（多帧投票）表示闭爪帧看不清、用闭爪前画面算的（正常）；`verdict=UNVERIFIED` 表示两帧都测不到品牌，grasp 需人工确认；`detected_brand` 为空时 runner 会回退用选择阶段的品牌（`notes` 里 `sel_brand=`）。

2. 按表做：右臂目标放训练货位 428/545 px、左臂放 180/292 px，**±40 px 内**；每次只说对应品牌指令（可乐/芬达/雪碧/玻璃瓶）。
3. 判定口径：
   - 品牌正确：抓起的瓶子品牌 = 指令品牌（看检测 `detected_brand` 和实际瓶子）
   - 抓取成功：夹住并提起/搬运到指定位置，未掉落、未撞倒其他瓶
4. 每行填 `picked_brand_ok`、`grasp_ok`（1/0）、`detected_brand`、`notes`。
5. **默认权重 = M14**（包内 `ckpt/candidate_m14`，2026-11-01 08:3x 改判：clean/eval_act/同机三档闭环全胜 base）。**20 次检查点**：grasp <70% 且检测/夹爪正常（属策略问题）→ 回退旧 base 并重开 pilot 表：

```bash
export JCR-MMR-002_CKPT=~/jcr-mmr-002agx/ckpt/base          # 或在 adapter/服务端加 --ckpt ckpt/base
# ① 先单帧确认能加载、能出动作（不动机器人）：
python jcr-mmr-002_engine_image_check.py --front ~/jcr-mmr-002agx/check_imgs/front.png --wl ~/jcr-mmr-002agx/check_imgs/wl.png \
    --wr ~/jcr-mmr-002agx/check_imgs/wr.png --instruction 拿一瓶玻璃瓶 --arm right --ckpt $JCR-MMR-002_CKPT --device cuda
#    （指令必须与 front.png 里实际有的品牌一致；样例图是玻璃瓶；出错会显示 NO_ACTION 而非动作）
# ② 机器人链路启动时带 --ckpt $JCR-MMR-002_CKPT（HTTP 策略服务则加在服务端 jcr-mmr-002_policy_service.py --ckpt ...）
# ③ 重开 pilot 表（不混统计）：
python trial_log.py new --out ~/trials_day1b.csv --n 60
```

两条路径都已在 2080Ti 用包内权重实测：M14 单帧 `IMAGE_CHECK OK`、`--replay-ep 6` → `grasped`（26 iters、wrist setpoint_ok）、`jcr-mmr-002_rehearsal.py --ckpt ckpt/candidate_m14` → 1/1 ok；base 同法可加载可出动。

6. 60 次做完：`python trial_log.py summary --csv ~/trials_day1.csv`；`bash jcr-mmr-002_monday_run.sh accept pilot` 出验收报告（verdict 应为 PILOT：n=60 只算 pilot）；brand ≥59、grasp ≥54 才进正式，否则按 §9。
7. 每次失败按 quickcard §3 先归因（检测/货位/腕部/夹爪/权重），同一失败模式连续 2 次记失败、回 home，不硬试。

## 7. 正式 150 次（Day-2）

```bash
python trial_log.py new --out ~/trials_day2.csv --n 150
# 同 §6 协议；做完 summary：brand ≥142、grasp ≥129
python trial_log.py summary --csv ~/trials_day2.csv
bash jcr-mmr-002_monday_run.sh accept day2      # 正式验收报告（verdict 应为 ACCEPTED；缺 gate 日志会是 ACCEPTED_NO_GATE）
```

## 8. 收工回传

带回本地（并留在 `~/jcr-mmr-002agx/logs/` 备份）：

- `acceptance_report.md` / `acceptance_report.json`（`bash jcr-mmr-002_monday_run.sh accept day1` 或 `python jcr-mmr-002_accept.py --trials ... --gate ... --shadow ...` 生成；六态判定）
- `trials_day1.csv` / `trials_day2.csv`（含 notes）
- `logs/shadow_*.jsonl`（adapter `--shadow-log` 产出）
- gate 控制台输出、check_imgs 当天实拍图
- 现场手机视频（失败案例 10–20 段，命名 `fail_<品牌>_<现象>.mp4`）
- 或一条命令打包：`bash jcr-mmr-002_monday_run.sh archive` → `~/jcr-mmr-002_archive_<mmdd_HHMM>.tar.gz`（2026-11-01 10:0x 改为相对路径，解包后即 `trials_day1.csv`、`trial_logs/`（原始结果+shadow）、`logs/`（gate 日志）、`acceptance_report.md/json`、`README.txt`）

回传 2080Ti：`scp <文件> <site-user>@<site-ip>:~/jcr-mmr-002run/incoming_1102/`（目录不存在就先 `mkdir -p`）。

## 9. 未达标怎么办（不要改口径重算）

1. 先看失败归因表：检测/选择错 → 查品牌参考图与光照；动作不到位 → 看是否腕部尺度或货位超限；夹爪问题 → 查刻度/气压。
2. 按 `20261031_data_collection_plan.md` 补 20–30 条**该机位**成功数据（同工位、同相机、先标定），当天转档。
3. 2 周内用补的数据重训（base 配置即可），重跑离线矩阵 + 部署包，再上机复测。
4. 若 brand 通过但 grasp 不通过，优先补数据，不建议继续堆增强。

## 10. 试次表字段说明

| 字段 | 填法 |
|---|---|
| `trial` | 表里已排好，别改 |
| `arm` / `instruction` | 表里已排好，别改 |
| `time` / `dur_s` / `mode` | 用 runner 时自动填（手工填就写时间和耗时秒数、模式 erase/replay） |
| `detected_brand` | 引擎检测/选中品牌（runner 自动填腕部复核品牌；不对就记实际） |
| `target_ok_det` | 1=检测阶段选中了正确品牌（runner 按腕部复核品牌自动填） |
| `picked_brand_ok` | 1=品牌对；0=错 |
| `grasp_ok` | 1=抓起并搬运成功；0=失败 |
| `notes` | 现象关键词：`no_detect` `wrong_brand` `off_lane` `slip` `hit_neighbor` `wrist_bad` `gripper` 等 |
