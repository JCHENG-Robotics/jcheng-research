# 周一真机快速卡（打印版，2026-11-02）

> 详细流程与记录规范见 `20261101_monday_runbook.md`；逻辑见 `20261031_deploy_checklist.md` 与 `20261031_final_solution.md` §11。本页只放"到现场照着做"的命令与判据。

## 0. 到机台前（2080Ti 上取包）

```bash
scp '<site-user>@<site-ip>:~/jcr-mmr-002run/dist/jcr-mmr-002agx_bundle_*.tar.gz' .
scp '<site-user>@<site-ip>:~/jcr-mmr-002run/dist/jcr-mmr-002agx_bundle_*_MANIFEST.sha256' .
tar xzf jcr-mmr-002agx_bundle_*.tar.gz -C $HOME && cd $HOME
sha256sum -c jcr-mmr-002agx_bundle_*_MANIFEST.sha256 | tail -2        # 79/79 成功才继续
```

## 1. 09:00–09:40 一条命令跑闸门

```bash
cd $HOME/jcr-mmr-002agx/scripts
bash jcr-mmr-002_monday_gate.sh --list        # 先看要跑什么
bash jcr-mmr-002_monday_gate.sh               # 图默认读 $HOME/jcr-mmr-002agx/check_imgs/{front,wl,wr,offlane_front}.png（当天相机实拍！）
# 缺 offlane_front.png 时 G4 自动跳过（其余照跑）；生成：python jcr-mmr-002_make_offlane_probe.py --front $HOME/jcr-mmr-002agx/check_imgs/front.png --box x1,y1,x2,y2 --cx 300 --out $HOME/jcr-mmr-002agx/check_imgs/offlane_front.png
```

- 也可以全程用一个 wrapper：`bash jcr-mmr-002_monday_run.sh status` 看状态 → `gate`（同上）→ `new --n 60` 生成试次表 → `loop` 逐条跑并自动填表（`arm_mismatch` 会停）→ `summary` → `accept day1` 出验收报告 → `archive` 打包回传
- G1 preflight → G2 腕部标定 → G3 单帧整链 → G4 off-lane 路由 → G5 rehearsal 8 集 → G6 shadow 汇总
- 首个 FAIL 就停，按屏上"下一步"提示修。**G2 overall=FAIL 会当场停（exit 4）**：先物理调腕部相机（0.9–1.1）；
  物理调不动时的两个工程补救（顺序：先 rescale，再救援权重；**不要叠加**）：
  ① calib 会打印 `engine fix option: --wrist_rescale 0.627 (wrist_right)` → `JCR-MMR-002_WRIST_RESCALE=0.627 bash jcr-mmr-002_monday_gate.sh`，
     G2 记 PASS(WARN) 或 PASS(FAIL→WARN mitigation)（闭环只恢复约 7 成、开环 base 1.3× 仍 +27%、1.5× 无效）
  ② `JCR-MMR-002_CKPT=$JCR-MMR-002_RESCUE_CKPT JCR-MMR-002_ALLOW_CALIB_FAIL=1 bash jcr-mmr-002_monday_gate.sh`（工程验证模式，G2 仍不 PASS，只是减轻 ACT 误差）
  样例图 G2 必 FAIL，**必须用当天实拍图**重跑
- `JCR-MMR-002_ALLOW_CALIB_FAIL=1` 只用于离线链路演练或上面的工程验证模式，此时 G2 记 PASS(FAIL→WARN)
- 通过标准：G1 FAIL=0；G2 overall PASS/WARN；G3 打印 `IMAGE_CHECK OK`；G5 8/8 ok
- **P1–P4 只读探针**（填好 RobotIO 后、发动作前）：`python jcr-mmr-002_robot_adapter_template.py --probe-io 3 --live` → 必须 `PROBE_IO: PASS`（三相机 480×640×3 uint8 且 std>0、state16=(16,) 有限、两臂夹爪可读）；不发动作、不加载策略，Plan B 机器人侧也能跑；FAIL 会列出缺 key/形状/dtype/常量帧/NaN
- **前视相机几何自检**（10:0x 新增第 23 个脚本，不发动作）：目标瓶放该臂内档训练货位（右 428 / 左 180）拍一张 front → `python scripts/jcr-mmr-002_front_lane_check.py --front $HOME/jcr-mmr-002agx/check_imgs/front.png --instruction 拿一瓶玻璃瓶 --arm right --expect-lane 428` → 必须 PASS（|dx|≤40；40–70 WARN 记下继续、>70 FAIL 先物理回正）。**必须带 --expect-lane**：不带只给 ADVISORY，整体平移会被隔壁货位 545 掩盖。
- **腕部相机安装尺度自检**（10:2x 新增第 24 个脚本，位姿无关、不发动作）：机器回 HOME、夹爪张开、爪前别放瓶子 → `python scripts/jcr-mmr-002_wrist_scale_check.py --wl $HOME/jcr-mmr-002agx/check_imgs/wl.png --wr $HOME/jcr-mmr-002agx/check_imgs/wr.png` → PASS 0.95–1.05 / WARN 0.90–1.10 / FAIL 之外 / UNKNOWN（遮挡或匹配点不够，重拍）。它只量**相机安装**；PASS 但 G2 瓶宽 FAIL ⇒ 问题在瓶子距离/位姿，按预抓取位姿重拍；FAIL 才动物理安装或 `JCR-MMR-002_WRIST_RESCALE=<打印值>`。对倾斜 ±3°、亮度 ±20%、平移 ±20 px、模糊、JPEG 都稳；1.5× 会 UNKNOWN（先修安装）。
- 包内四套权重：`ckpt/candidate_m14`（M14，**on-lane 默认**）、`ckpt/base`（旧 on-lane，**后备**）、`ckpt/offlane`（M6，货位外）、`ckpt/rescue_m13`（腕部对不上且物理调不了时，工程验证模式）
- 腕部对不上时的取舍：**物理对齐 >（二选一）运行时 rescale 或 M13 救援权重**；rescale 不换权重、只恢复约 7 成；M13 在 1.2–1.3× 更稳但 clean 场景略差、1.5× 仍 +39%；**两者不要同时用**（M13 叠加 rescale 闭环反而变差）
- 默认权重就是 M14（clean 0.0903、eval_act 0.08985、同机闭环干扰 0/1/2 三档 0.1975/0.1971/0.1866，三档全胜 base 14–19%；基于 2026-11-01 08:3x 改判）。**回退规则：现场前 20 次抓取 <70%** → 换回旧 `ckpt/base`：`export JCR-MMR-002_CKPT=$HOME/jcr-mmr-002agx/ckpt/base`（或启动参数 `--ckpt ckpt/base`），换后重开 pilot 表，不中途换权重混统计

## 2. 判据（预注册，别临场改）

| 阶段 | 次数 | 品牌正确 | 抓取成功 |
|---|---|---|---|
| Day-1 pilot | 60 | ≥59（Wilson LB 0.929） | ≥54（Wilson LB 0.818） |
| Day-2 正式 | 150 | ≥142 | ≥129 |

```bash
python trial_log.py new --out trials_day1.csv --n 60      # 生成 60 行试次表（每行一个试次）
python trial_log.py summary --csv trials_day1.csv          # 算 Wilson 区间判"可宣称达标"
python trial_log.py plan                                   # 只打印不同 n 的阈值表（不写文件）
# 推荐：执行器跑一次并自动填表（真机 / Plan B 都支持）
python jcr-mmr-002_trial_runner.py --csv trials_day1.csv --list         # 看进度（* = 未完成）
python jcr-mmr-002_trial_runner.py --csv trials_day1.csv --next --live  # 跑下一条，自动填 detected_brand/dur_s/notes，只问品牌/抓取/高度
# Plan B 加 --policy-url http://<site-ip>:8770；arm_mismatch 不写表，按提示换 --arm
```

- 试次表要填的列：`picked_brand_ok`、`grasp_ok` 填 `1`/`0`；`detected_brand` 记检测/选中的品牌；`notes` 记异常（如 `no_detect`、`slip`、`wrong_lane`）。用 `jcr-mmr-002_trial_runner.py` 时这些字段自动填，只有品牌/抓取/高度需要操作员确认
- 表是 `new` 生成的乱序表（左右臂 × 4 品牌均衡），**按表放瓶、不要挑简单的先做**

## 3. 常见故障 → 动作（现场 30 秒决策）

| 现象 | 动作 |
|---|---|
| G1 `ultralytics ModuleNotFoundError` | gate 会自动补源码路径；仍失败就 `pip install ultralytics` 或设 `JCR-MMR-002_ULTRALYTICS=<源码目录>` |
| G2 腕部尺度 FAIL/WARN（瓶宽比不在 0.9–1.1） | gate 当场停（G2 FAIL）；**先物理调腕部相机**（高度/俯角/镜头，唯一根治）。调不动时二选一（不要叠加）：① `JCR-MMR-002_WRIST_RESCALE=<calib 的 engine fix>` 重跑 gate → G2 PASS(WARN/mitigation)，闭环恢复约 7 成、1.5× 无效；② `JCR-MMR-002_CKPT=$JCR-MMR-002_RESCUE_CKPT JCR-MMR-002_ALLOW_CALIB_FAIL=1 bash jcr-mmr-002_monday_gate.sh`（工程验证模式，G2 仍不 PASS，只减轻 ACT 误差，1.3× +7.7%） |
| G2 瓶宽 FAIL，想先分清「相机安装」还是「瓶子距离/位姿」 | `python scripts/jcr-mmr-002_wrist_scale_check.py --wl check_imgs/wl.png --wr check_imgs/wr.png`（HOME 位姿、爪张开、爪前无瓶）：PASS 0.95–1.05 ⇒ 安装正常，G2 FAIL 来自距离/位姿 → 按预抓取位姿重拍；FAIL ⇒ 才调相机安装或 `JCR-MMR-002_WRIST_RESCALE=<打印值>` |
| G3 `no_matching_detection` | 补光、擦镜头；确认目标在画面内、品牌名说得对（玻璃瓶/可乐/芬达/雪碧） |
| G3 `target_outside_taught_lane` | 先把瓶子放回训练货位（右 428/545、左 180/292 px ±40）；专项才用 `--offlane_ckpt` |
| 夹爪闭合了但没抓到 | 腕部复核 `setpoint_ok=False`/WRONG_BRAND → 不搬运，回 home 重试 1 次；连续 2 次记失败 |
| Plan B 下腕部复核 UNVERIFIED / WRONG_BRAND 变多 | 先查图像质量：客户端默认 JPEG q95（q88 会压掉真瓶检出、留下夹爪手指假阳性）；网络允许时 `JCR-MMR-002_IMG_CODEC=png` 强制无损；UNVERIFIED 不否决抓取，按实际瓶子人工记 |
| 复核 `notes` 里 `verify=preclose_vote k/n` | 正常：闭爪帧被手指挡住，adapter 用闭爪前 5 帧投票（只计检出帧）；不用改参数 |
| adapter 返回 `arm_mismatch` | `--arm` 与画面货位不一致：按 `hint` 换 `--arm left/right`；不确定就用 `--arm auto`（回放演练：`--replay-ep 34 --arm right --arm-check` 应报 mismatch、`--arm left` 后 grasped） |
| 动作权冲突 / 不收 chunk | 关 RESS VLA relay；确认 25 Hz、chunk 10 |
| 夹爪不闭或常闭 | 查夹爪刻度（数据集 0–1；左空闲 0.02、右 0.00） |
| AGX 装不上 torch/lerobot | 走 **Plan B**：策略留在 2080Ti 起 `scripts/jcr-mmr-002_policy_service.py`，AGX 只留 python3+numpy（cv2 可选，没有也能跑）；先 `curl -s http://<site-ip>:8770/health`，再用 `python scripts/jcr-mmr-002_policy_client.py --check --url http://<site-ip>:8770` 做客户端自检（期望 CHECK PASS），机器人侧加 `--policy-url`；一条命令自检 `bash scripts/jcr-mmr-002_planb_smoke.sh`（详见 runbook §4.5）；**跨主机已实测 10:5x**：5090 客户端 → 2080Ti 服务 20 步 /step p50 150.8 ms、adapter 5 难点集全过；5090 已恢复上线可作备用策略机 |
| pilot 前 20 次抓取 <70% | 先确认不是数据/夹爪问题 → 回退旧 base（`export JCR-MMR-002_CKPT=$HOME/jcr-mmr-002agx/ckpt/base`），重开 pilot 表；仍差 → 停，回放 shadow 定位 |

## 4. 失败即停条件（出现就停，别硬跑）

- E_TARGET_EXPIRED、ambiguous_lane 无消歧、单步误差超限、wrist WRONG_BRAND 连续 2 次、任何碰撞/超程
- 现场记录：结果逐行填进 `trials_day1.csv`（`picked_brand_ok`/`grasp_ok`/`detected_brand`/`notes`）；shadow 用 `--shadow-log`；收工时把 CSV + `logs/shadow_*.jsonl` + gate 日志一起带回

## 5. 收工前 5 分钟

1. `bash jcr-mmr-002_monday_run.sh accept day1` → `acceptance_report.md/json`（六态：ACCEPTED / ACCEPTED_NO_GATE / NOT_ACCEPTED / PILOT / REHEARSAL_ONLY / GATE_FAILED）
2. `python trial_log.py summary` 出当日结论（品牌/抓取 Wilson 区间；报告里也有）
3. 收工打包：`bash jcr-mmr-002_monday_run.sh archive` → `~/jcr-mmr-002_archive_<mmdd_HHMM>.tar.gz`（10:0x 起用相对路径：解包即 trials CSV / trial_logs / logs / acceptance_report / README.txt），再复制一份到本地
4. 未达标就按 `20261031_final_solution.md` §12 走：先补 20–30 条该机位数据，再考虑模型
