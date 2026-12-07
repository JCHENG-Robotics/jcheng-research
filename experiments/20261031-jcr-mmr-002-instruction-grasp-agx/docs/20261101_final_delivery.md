# 交付说明：按语言指令抓对目标（START HERE）

> 这份文件是给"接手的人"的一页入口：方案是什么、现在测到什么水平、周一怎么做、文件在哪。
> 详细论证见 `20261031_final_solution.md`；现场命令见 `20261031_monday_quickcard.md` / `20261101_monday_runbook.md`。
> 状态：离线 + 闭环仿真结论定稿（2026-11-01 凌晨）；真机 60/150 次验收待周一（2026-11-02）。

## 1. 目标与验收

- 目标：检测器提供语义与定位 → 驱动小模型（ACT）在真机上**按语言指令抓对目标**（正确品牌、抓取成功）。
- 验收（预注册，单侧 95% Wilson 下界）：Day-1 pilot 60 次 **品牌 ≥59 / 抓取 ≥54**；Day-2 正式 150 次 **≥142 / ≥129**。
- 现状：离线与仿真已达/超过目标口径，真机未测（周末用户不在公司，5090 被同事关机，改 2080Ti 单卡；11-01 10:50 5090 已恢复上线，见文末跨主机实测 bullet）。

## 2. 方案（已落地到部署包）

    指令文本 → jcr-mmr-002_instruction（品牌解析，闭集别名+否定词）
      → YOLO-World（yolov8m-worldv2, imgsz 1280）+ DINOv2 品牌参考分类
      → 中层带过滤 + 同类去重 → select_target（品牌 + 货位先验 lane + 稳定性）→ TargetTracker
      → 图像编辑：erase（默认擦除未选中瓶）/ mark（画绿框，仅 off-lane 用）
      → ACT（chunk 50，执行 K=10，2.5 Hz 重规划）
      → 夹爪闭合 +5 帧 → 腕部品牌复核（setpoint/brand）→ 成功 / ask_user / 停车

- 关键结论：ACT 是**纯视觉策略**（state ±0.5σ 仅改输出 0.01–0.29%，图像置零 31–41%；腕部相机贡献约 80%）。
  因此"抓哪一瓶"不能交给 ACT，必须由检测器 + 指令解析 + 货位先验完成；坐标 token/state 通道喂 ACT 无效（M7 已否掉），
  前端干预只能作用在**图像**上（擦除）。
- 自动路由：目标在训练货位 ±40 px 内 → base+erase；货位外 → off-lane 模型（M6）+ mark；返回 `align.err_px` 供先粗定位。

## 3. 结果（2080Ti 同机口径；相对数比绝对值可靠）

| 模型 | clean RMSE | eval_act（活动臂） | 干扰/clean | 擦除/clean | relocate 增益 | 腕部 1.3× | 闭环 sim（K10, 擦除） |
|---|---|---|---|---|---|---|---|
| base-2080Ti | 0.10997 | 0.10688（−30.8%） | 1.218× | 1.017× | 0.06–0.26 | +53.2% | **0.2310** |
| M6（relocate+mark+…） | 0.09157 | 0.09043（−41.4%） | **1.070×** | 1.274×† | **0.717**/0.511 | — | 0.2079（5090） |
| M12（wzoom） | 0.10577 | 0.10377（−32.8%） | 1.147× | 1.034× | — | +9.49% | 0.2576 |
| M13（full combo） | 0.10357 | 0.10143（−34.3%） | 0.996× | 1.004× | 0.741 | **+7.72%** | 0.2339 |
| M14（relocate, 无 mark） | **0.09030** | **0.08985（−41.8%）** | 1.249× | 1.122× | 0.696/0.652 | **+85.1%（最敏感）** | **0.1866** |

† M6 的 erase 条件反常，故 off-lane 用 M6 时**不擦除**（默认 `--offlane_mode mark`）。

- 检测/语义段：品牌识别 99.83%（25,844 帧）；部署代码路径 24/24 正确；多瓶选目标 16/16；同品牌双瓶 lane 先验 97.8%；指令解析 31/31。
- 夹爪闭合：旧口径系统性偏早 6–8 帧；改 **>0.6 连续 2 帧** 后 MAE 11.99→9.78 / 13.32→10.89 帧，±5 帧命中 0.22→0.38。
- 腕部尺度是最高部署风险（2080Ti 同机口径）：1.3× 时 base 误差 **+53%**、M14 **+85%**；救援权重 M13/M12 只有 +7.7%/+9.5%；1.5× 时 base +96%、M13 仍 +39% → **必须物理对齐**。
  物理调不动时的第二选择：运行时 rescale（`JCR-MMR-002_WRIST_RESCALE=<calib 的 engine fix>`）能在闭环里恢复约 7 成损伤（base 1.3× 0.2617→0.2390），但开环仍留 +27%、1.5× 无效；**M13 与 rescale 不要叠加**（0.2229→0.2420 反而变差）。

## 4. 部署矩阵（已定稿）

| 场景 | 用哪套权重 | 说明 |
|---|---|---|
| on-lane 默认 | `ckpt/candidate_m14`（M14）+ `--mode erase` | **2026-11-01 08:3x 改判**：clean 0.0903 / eval_act 0.08985 / 同机闭环干扰 0/1/2 三档 0.1975/0.1971/0.1866（三档全胜 base 14–19%，sel 1.00）|
| on-lane 后备 | `ckpt/base` | 旧默认；规则：**前 20 次抓取 <70% 就回退**（`--ckpt ckpt/base`），回退后重开 pilot 表，不混统计（闭环 0.2310）|
| off-lane（货位外） | `ckpt/offlane`（M6）+ `--offlane_mode mark` | relocate 增益 0.717；货位内闭环只差 ~2% |
| 腕部对不上 · 物理调不动 | 二选一（不叠加）：① 运行时 rescale：base + `JCR-MMR-002_WRIST_RESCALE=<calib engine fix>`；② 救援权重 `ckpt/rescue_m13` + `JCR-MMR-002_ALLOW_CALIB_FAIL=1` 工程验证模式 | ① 就地不换权重，闭环恢复约 7 成、开环仍 +27%、1.5× 无效；② 1.3× 只 +7.7%、clean 场景略差、1.5× 仍 +39%。两者都只减轻动作误差，**不能把 G2 变 PASS**（rescale 校正后 PASS 时 gate 记 PASS+WARN mitigation）|

## 5. 部署包与自检（2080Ti `~/jcr-mmr-002run/dist/`）

- 包：`jcr-mmr-002agx_bundle_<时间戳>.tar.gz`，**以 `ls -t` 为准**（当前约 1.15 GB / 79 files），含 on-lane 默认 M14（`ckpt/candidate_m14`）+ 后备 `ckpt/base` + offlane M6 + rescue M13 四套权重、24 个脚本、10 份文档、wheels；周一现场用 `bash jcr-mmr-002_monday_run.sh status|gate|new|loop|summary|accept|archive` 一条链把闸门→试次表→pilot→汇总→验收报告→归档串起来。
- 校验：解包后 `sha256sum -c *_MANIFEST.sha256` 必须全成功；包内 `bash scripts/jcr-mmr-002_monday_gate.sh` 一条命令跑 G1–G6（`--list` 只看命令，`--skip-gpu` 只查环境）。
- 已实测：逐文件 sha 79/79（2026-11-01 10:5x 补 Plan B 跨主机实测后重打仍 79/79；10:4x 补腕部鲁棒性文档后重打仍 79/79；10:2x 加腕部安装尺度自检后重打 79/79；10:0x 加 front-lane 时 77/77；08:4x 时 76/76）；闸门 strict → G2 FAIL 当场停（exit 4，样例图预期）；allow → G1–G6 全 PASS（FAIL=0 WARN=1）；四套权重 `engine_image_check` 均 IMAGE_CHECK OK；`jcr-mmr-002_calib_check.py` 零配置可直接单跑（自动找包内 weights/refs，不联网）；rescale mitigation 实测（raw FAIL + `JCR-MMR-002_WRIST_RESCALE=0.66`）→ G2 记 PASS(mitigation)、RC=0；Plan B smoke（GPU、真实 check_imgs）PASS 含 off-lane HTTP；最终包复验（08:4x 首包；09:1x 加入 M14 默认权重复核与 wrapper gate 修复后重打；09:3x 加入检测器 OOD 文档后重打，仍 76 files，最后示例 20261101_0938）：sha 76/76、scripts 22 / docs 10；10:0x 再加 jcr-mmr-002_front_lane_check.py 重打 → 77 files / sha 77/77、scripts 23 / docs 10、gate --skip-gpu FAIL=0、包内 data_check 可跑；10:2x 再加 jcr-mmr-002_wrist_scale_check.py + wrist_scale_ref.npz 重打 → 79 files / sha 79/79、scripts 24 / docs 10（1012-color → PASS 11 WARN 1 FAIL 0）；10:4x 补腕部尺度鲁棒性矩阵（experiments §4.40 / migration §6.25）后重打 → 仍 79 files / sha 79/79；更早 08:0x 复验：`jcr-mmr-002_policy_client.py --check` → CHECK PASS（有服务）/ FAIL exit 2（无服务，符合预期）、`jcr-mmr-002_planb_smoke.sh` 四行全 PASS（含 client 行）、strict → G2 FAIL exit 4、allow → G1–G6 PASS（FAIL=0 WARN=1）；adapter 真机加固已实测（选臂预检→`arm_mismatch` 硬停、闭爪时重取新帧做腕部复核、submit 过慢不再负 sleep：ep6/右→grasped 26 iters、ep34 错手→mismatch、改左手→grasped 20 iters、Plan B HTTP 同样通过）；试次执行器 `jcr-mmr-002_trial_runner.py` 已实测（`--next --live` 跑一次自动填 `detected_brand/picked_brand_ok/dur_s/mode/notes`，操作员只确认品牌/抓取/高度；回放 ep6 → 自动填行、ep34 错手 → `arm_mismatch` 不写表并提示 `--arm left`；Plan B HTTP 全链同样通过；原始结果存 `trial_logs/`）；**全 63 集全链回放回归（训练集内）**：品牌 63/63 = 100%（单侧 Wilson LB 95.9%，n=63 判据 ≥61 → 达标）、链内抓取代理（ok 且 setpoint_ok）61/63 = 96.8%（LB 90.9%，判据 ≥56 → 达标），failures=0，仅 ep50/ep52 fanta setpoint 超差（动作误差，非品牌）；腕部复核加固（默认 vote5 + center 先验 + 低置信回退）后由 61/63、58/63 提升而来；这是训练集内一致性证据，不能替代真机 pilot，详见 experiments §4.35。
- live 分支已离线覆盖（2026-11-01 05:2x，开发期脚本 `_live_loop_selftest.py`，不入包）：伪 live IO（`send_actions` 记录动作并推进回放、删掉 `advance`）→ 26 次发送/260 步/26 iterations/wrist OK/(10,16) 块；`send_actions` 阻塞 0.6 s 不崩（节拍保护）；ep34 错手 → `arm_mismatch` 且 sends=0；Plan B HTTP 同样通过。现场只剩 `RobotIO` 四个 RPC 的契约核对（P1–P4）。
- **检测器 OOD 压测（09:3x，63 集 close-10 帧）**：front 目标选择在亮度 ±20%、平移 20 px、缩放 1.1 下 100% 命中且品牌 100% 正确；blur1.5 时可用率降到 70.7%（可用时仍 100% 正确）。wrist 单帧品牌复核在扰动下 85.7–95.2% OK、UNVERIFIED ≤14.3%、无新增误判；3 例 WRONG_BRAND 都是已知 ep0（close-10 单帧边界，部署靠闭爪帧 + vote5 修好）。现场动作：锁焦、固定相机；检测器不是最大风险。详见 experiments §4.38。
- **前视相机几何自检（10:0x 新增 jcr-mmr-002_front_lane_check.py，第 23 个脚本，不发动作）**：G2 只量腕部；前视相机移位会让货位先验（428/545、180/292）、路由和图像位置全偏。把目标放内档训练货位拍 front → `python scripts/jcr-mmr-002_front_lane_check.py --front check_imgs/front.png --instruction 拿一瓶玻璃瓶 --arm right --expect-lane 428`，PASS ≤40 px / WARN 40–70 / FAIL >70；**必须带 --expect-lane**（不带只给 ADVISORY，整体平移会别名到隔壁货位）。2080Ti 实测：样例 +3.1 PASS、+50 WARN、+90/+140 FAIL、错货位/空白图 FAIL。
- **腕部相机安装尺度自检（10:2x 新增 `jcr-mmr-002_wrist_scale_check.py`，第 24 个脚本 + `wrist_scale_ref.npz`）**：夹爪刚性锚 + SIFT+RANSAC 相似变换，位姿无关地只量相机安装尺度（不依赖瓶子距离）。参考基准来自训练集 4 集×3 开爪帧/侧；训练集内跨集 right 1.0002±0.0007、left 1.0017±0.0048，合成 1.2×/1.3× → 1.2033/1.3004；真实样例 wl 1.0212、wr 1.0010 → PASS，说明**样例图里相机安装本身正常，G2 FAIL 是瓶子距离/位姿**。判据 PASS 0.95–1.05 / WARN ≤0.10 / FAIL 打印 `JCR-MMR-002_WRIST_RESCALE` 建议 / UNKNOWN=遮挡或点不够（不误判）。详见 experiments §4.39。环境鲁棒性（10:4x 实测）：±3° 倾斜 / ±20% 亮度 / ±20 px 平移 / 模糊 σ1.5 / JPEG q95 下估计仍 ≈1.00（不误判）；1.05–1.3× 估计误差 ≤2.4%；1.5× 全部 UNKNOWN（如实拒绝，不会误报 PASS），详见 experiments §4.40。
- **10:0x 全流程演练（从包内脚本、CPU）**：wrapper gate(allow) → new 60 → 8 次 runner 回放（左右臂×4 品牌，自动填表、mode=replay）→ summary（品牌/抓取 8/8）→ accept pilot（正确判定 REHEARSAL_ONLY，replay 不计入验收）→ archive（解包即 trials CSV / trial_logs / logs / acceptance_report / README.txt）。同轮修两处可用性问题：accept 的 n<60 展示（不再出现不可能的 k>=9）、archive 相对路径（原先会把 /tmp 绝对路径打进包里）。
- **Plan B（AGX 装不上 torch/lerobot）**：策略留 2080Ti（HTTP），AGX 只需 python3 + numpy（cv2 可选：没有 cv2 时 `jcr-mmr-002_policy_client.py` 自动改用纯 Python PNG，服务端照常解；已用屏蔽 cv2 的客户端实测 /health、/detect、/step、/wrist_verify、RemoteEngine 全通过，PNG 帧约 447 KB/张 vs JPEG 数十 KB）；
  `scripts/jcr-mmr-002_planb_smoke.sh` 一条命令自检（health→ep6 回放→off-lane→汇总，实测 PASS，汇总里多一行 `client : PASS`）；`/step` p50 81.6 ms（2.5 Hz 够用）。
- **推理预算（2026-11-01 08:3x，环回 2080Ti）**：engine.step 静态帧 p50 **76.8 ms**（detect-only 55.2 ms、ACT≈20.5 ms）；HTTP `/step` p50 **JPEG 91.2 ms / PNG 142.5 ms**。控制预算 chunk10 @25 Hz = 400 ms → **5× 余量**，真机不需要降检测频率或改节拍。
- **补数据体检**：`jcr-mmr-002_data_check.py`（纯标准库、只读 meta、秒级）→ `DATA_CHECK: PASS|WARN|FAIL`，FAIL exit 1；`--decode` 真解码首/中/末帧，`--ref` 与 1012-color 逐字段比对。1012-color 自检 PASS 11 / WARN 1 / FAIL 0。转档后、开训前必跑。
  AGX 侧首次使用前先跑 `python scripts/jcr-mmr-002_policy_client.py --check --url http://<2080ti>:8770`：一次打印 python 版本/架构、numpy 版本、cv2 有无、纯 Python PNG 编码自检、服务 /health，期望 `CHECK : PASS`（2026-11-01 08:2x 实测 PASS；cv2=no 时自动 PNG，属正常）。 **10:1x 又在 conda python 3.10.22 + numpy 1.26.4（无 cv2）复验**：`--check` PASS，`/health`、`begin`、`detect`、`suggest_arm`、`/step`（hold×2 → grasp，policy=base，actions (50,16)）与 `/wrist_verify`（OK glass 0.809）全通过，走纯 Python PNG 路径；`trial_log.py`/`jcr-mmr-002_accept.py` 也能在 3.10 跑 → 与 AGX JetPack 6 的 Python 3.10 运行时对齐。
- 腕部复核加固（2026-11-01 05:5x）：HTTP 客户端默认 JPEG 质量 88→**95**（q88 会把真瓶检出压到阈值下、同时留下夹爪手指假阳性 → WRONG_BRAND；`JCR-MMR-002_JPEG_QUALITY`/`JCR-MMR-002_IMG_CODEC=png` 可调）；`wrist_verify` 丢弃贴底边的短玻璃假阳性框（63 集回归闭合帧 56→57/63）；闭爪帧测不到时自动用闭爪前一帧复核（`verify_source=preclose`）。8 集全链回放 brand 8/8、setpoint_ok 8/8；Plan B ep20 实测 OK；随后 **Plan B 全 8 集 HTTP 回放 brand 8/8、setpoint_ok 8/8、failures=[]**（logs/rehearsal8_http.log）。
- **06:5x 复核再加固（已进包）**：`wrist_verify` 选框从 maxconf 改为「离腕部设定点最近」（center 先验，避免画面边缘异品牌高分框抢走）；0.2 无框时用 0.12 低置信再检，只接受设定点 ±90/110 px、框宽 70–170 px 的候选；adapter 默认 `--wrist-vote 5`，闭爪帧 UNVERIFIED/WRONG_BRAND 时用闭爪前 5 帧投票（只统计检出帧；WRONG 需 ≥2 票 OK 才覆盖）。63 集闭爪帧单帧复核 57→60/63（189 帧 88.9%→94.2%），**全 63 集整链回放品牌 63/63=100%（单侧 LB 95.9%）、链内抓取代理 61/63=96.8%（LB 90.9%）、failures 0**；剩余 ep50/52 是 fanta setpoint 超差（动作误差，不是复核误差），完全遮挡仍记 UNVERIFIED 且不否决。

- **Plan B 跨主机实测（11-01 10:5x，5090 客户端 → 2080Ti 服务，真实 LAN）**：客户端 `--check` PASS（python 3.12.16 / numpy 2.2.6 / cv2 yes）；HTTP 往返 on-lane grasp actions(50,16) 187 ms、off-lane err_px=-128.30；adapter 跨机回放 5 个难点集（ep6/ep0/ep20/ep34/ep36）品牌 5/5、setpoint 5/5（ep0 靠 preclose_vote 5/5、ep36 靠 lowconf 0.12）；20 步 /step wall p50 150.8 / p95 178.0 ms，off-lane execute p50 154 ms → 400 ms chunk 预算余量约 2.5×。**5090 已恢复上线**（<site-ip>，<site-host>，2×5090 空闲，旧环境/数据完好），可作 Plan B 备用策略机或补算力。
- **09:0x 默认权重 M14 复核**：在 `ckpt/candidate_m14`（周一默认）下重跑全 63 集整链回放：品牌 63/63 = 100%（单侧 LB 95.9%）、链内抓取代理 61/63 = 96.8%（LB 90.9%）、failures 0，非品牌失败仍为 ep50/ep52 fanta setpoint → 与 base 完全一致，换默认权重无回归（详见 experiments §4.37、migration §6.19）；另修复 wrapper `gate` 未把部署根传给闸门的问题（解包到非 `$HOME/jcr-mmr-002agx` 时 G1 会找错路径），修复后 /tmp 解包实测 rc=0。

## 6. 周一流程（2026-11-02）

1. 08:30 取包 + sha 校验 + 拍 `check_imgs/{front,wl,wr}`（当天实拍；wl/wr 瓶宽 120±12 px，见 runbook §3）。
2. 09:00 `bash scripts/jcr-mmr-002_monday_gate.sh`；G2 FAIL → 先物理调腕部相机；调不动再看 calib 打印的 `engine fix option` 用 `JCR-MMR-002_WRIST_RESCALE=…` 重跑（G2 记 PASS+WARN mitigation），仍不行才 `JCR-MMR-002_CKPT=$JCR-MMR-002_RESCUE_CKPT JCR-MMR-002_ALLOW_CALIB_FAIL=1` 工程验证模式并记录超差。
3. 09:40 P1–P9 接口核对（先 `python jcr-mmr-002_robot_adapter_template.py --probe-io 3 --live` 做 P1–P4 只读自检，看到 `PROBE_IO: PASS`；再核关节/通道/动作权/25 Hz/夹爪刻度/home/急停/chunk/选臂）。
4. 10:00–12:00 pilot 60（先 `trial_log.py new --n 60` 生成表，再用 `jcr-mmr-002_trial_runner.py --next --live` 跑并自动填表；Plan B 加 `--policy-url`；右臂 428/545、左臂 180/292 ±40 px）；20 次检查点按 §4 规则。
5. 13:30–15:30 正式 150（pilot 通过后）。
6. 收工：`bash jcr-mmr-002_monday_run.sh accept day2` → `acceptance_report.md/json`（六态判定，自动汇总 试次+gate+shadow）；CSV/shadow/验收报告/gate 日志/图片/失败视频回传 `~/jcr-mmr-002run/incoming_1102/`。

## 7. 剩余风险与待办

- **腕部相机尺度**：2080Ti 同机口径 1.3× → base +53%、M14 +85%，1.5× → base +96%、M13 仍 +39%；运行时 rescale 只恢复约 7 成、1.5× 无效。现场必须用当天实拍图量 `check_imgs/wl,wr` 瓶宽（0.9–1.1），优先物理对齐。
- **货位**：base 只跟 6–26% 横移，off-lane 靠 M6（单步仍欠冲 30%，靠 2.5 Hz 重规划收敛）。
- **compose（多瓶+同品牌）**：最优也只有 1.14× clean，属已知短板；现场靠 lane 先验 + ask_user 兜底。
- **待用户提供**：JCR-MMR-002 URDF/CAD + 相机内外参（用于更精确的货位/伺服）；可在 pilot 未达标时补 20–30 条同机位数据重训（2 周内）。
- **AGX <site-ip> 仍不可达**；恢复后按 runbook 部署 + 跑闸门。

## 8. 文档索引

| 文件 | 内容 |
|---|---|
| `20261101_final_delivery.md` | 本文件（入口：方案/结果/矩阵/流程） |
| `20261031_final_solution.md` | 完整方案与结果（§7 矩阵、§8 部署栈、§10 验收口径、§11 真机计划） |
| `20261031_monday_quickcard.md` | 打印版现场命令与判据 |
| `20261101_monday_runbook.md` | 现场执行手册（含 Plan B） |
| `20261031_deploy_checklist.md` | 部署清单/契约/故障处理 |
| `20261031_2080ti_migration.md` | 算力迁移与 2080Ti 重训/重测记录 |
| `20261031_target_cond_act_experiments.md` | 目标条件/增强/位置泛化/腕部 OOD 实验全记录（M1–M14） |
| `20261031_instruction_grasp_report.md` | 指令抓取路线与早期结论 |
| `20261031_data_collection_plan.md` | 补数据协议（同机位、先标定、当天转档） |
| `agent_layer_design.md` | Agent 层 7 工具与 target_spec 契约 |
