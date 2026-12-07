# 真机 Dry-run 与部署检查清单（JCR-MMR-002 双臂 + YOLO 语义前端 + ACT）

创建：2026-10-31（周末离线实验期间编写，供周一现场执行）
关联：目标「按语言指令抓对目标」，验收 正确品牌 ≥90% + 抓取成功 ≥80%
关联代码：`jcr-mmr-002_target_pipeline.py`（检测→选目标→标记/合成→ACT）、`eval_mark.py`（离线评测）、
`jcr-mmr-002mark.py`（训练增强）、`offline_annot/detector.py`（YOLO-World + DINOv2/HSV 品牌分类）

## 0. 一句话

离线已经证明两件事：①检测+品牌识别+按指令选瓶这一段准确率 ≈100%（合成多瓶 16/16，
全量 25,844 帧品牌 99.83%）；②ACT 本身能被“标记/擦除”引导，但需要训练或重合成。
**同品牌双瓶**（真实货架常见、训练集完全没有）另有硬结论：取最大置信度只能选对 22.8%，改用
「按臂货位先验 + 离货位最近」能到 97.8%，端到端相对 clean 只差 +1.0%（见实验文档 §4.5）。
周一的 dry-run 目标不是冲成功率，而是把**接口、安全、感知时延、动作单位**四件事钉死。

**2026-10-31 03:4x 新增最重要的部署约束（相机消融）**：ACT 的动作信息约 80% 来自两路**腕部相机**
（front 置零只 +20.5%，双腕置零 +245.5% 直接崩）。因此：①腕部相机的安装位姿/内参/曝光必须与数据集一致，
这比 front 视角更重要，是 B1 风险的第一顺位；②front 上的擦除/标记只影响约 1/5 的信息通道，
所以「擦除把离线误差压到 +0.4%」不等于真机也能压到 +0.4%。

**2026-10-31 10:20 算力变更（必须知道）**：5090 被同事关机，M10 训练作废；已改在 **2080Ti（<site-ip>）**
重训 base/M6/M12（batch 8、30k 步、约 2.8 h/模型，队列见 `20261031_2080ti_migration.md`）。2080Ti 上已验证
训练/评测/检测/部署管线全部可跑（`jcr-mmr-002_target_pipeline.py --self-test` 通过）→ 周一即使 5090 不开机也能出权重。

## 1. 前置核对（不动机械臂，先做这些）

> 现场只带两页纸：`docs/20261031_monday_quickcard.md`（命令/判据/故障→动作）与 `docs/20261101_monday_runbook.md`（拍摄规范/pilot 与正式流程/记录与回传）。

先跑一条命令把"环境/路径/权重/自检"全部过一遍（不连机器人、不发动作）：

     # 0) 取部署包（AGX 开机后从 2080Ti 拷最新的；不用重训）
     scp '<site-user>@<site-ip>:~/jcr-mmr-002run/dist/jcr-mmr-002agx_bundle_*.tar.gz' .
     scp '<site-user>@<site-ip>:~/jcr-mmr-002run/dist/jcr-mmr-002agx_bundle_*_MANIFEST.sha256' .
     scp '<site-user>@<site-ip>:~/jcr-mmr-002run/dist/jcr-mmr-002agx_bundle_*_README_DEPLOY.md' .   # 说明也一起拿（不在 tar 内）
     ls -t jcr-mmr-002agx_bundle_*.tar.gz | head -1          # **以 ls -t 为准**（约 1.15 GB，79 files；含 on-lane 默认 M14-2080Ti + 后备 base-2080Ti + off-lane M6-2080Ti + 腕部救援 M13-2080Ti + wheels + monday gate v3 + 快速卡 + Runbook；脚本自动找包内路径，零配置可跑；文件名时间戳由打包脚本生成，以 ls -t 结果为准）
     M=$(ls -t *_MANIFEST.sha256 | head -1); T=$(ls -t jcr-mmr-002agx_bundle_*.tar.gz | head -1)
     tar xzf "$T" -C $HOME && cp "$M" $HOME/ && (cd $HOME && sha256sum -c "$M" | tail -2)   # 应显示 79/79 成功
     export JCR-MMR-002_CKPT=$HOME/jcr-mmr-002agx/ckpt/candidate_m14        # on-lane 默认（M14-2080Ti，2026-11-01 08:3x 改判）
     export JCR-MMR-002_OFFLANE_CKPT=$HOME/jcr-mmr-002agx/ckpt/offlane      # off-lane 策略（M6-2080Ti，relocate+mark）
     export JCR-MMR-002_RESCUE_CKPT=$HOME/jcr-mmr-002agx/ckpt/rescue_m13    # 腕部失配救援（M13-2080Ti；默认不用。注意：救援≠过 G2，G2 仍 FAIL，只能在 JCR-MMR-002_ALLOW_CALIB_FAIL=1 下做工程验证并记录超差）
     export JCR-MMR-002_BASE_CKPT=$HOME/jcr-mmr-002agx/ckpt/base            # 旧 on-lane 后备（前 20 次抓取 <70% 才回退，回退后重开 pilot）
     export JCR-MMR-002_YOLO=$HOME/jcr-mmr-002agx/weights/yolo/yolov8m-worldv2.pt
     export JCR-MMR-002_REFS=$HOME/jcr-mmr-002agx/refs JCR-MMR-002_REFS_NEG=$HOME/jcr-mmr-002agx/refs_neg
     # ↑ 这些 export 现在**可以不写**：脚本会自动找包内 ckpt/candidate_m14、weights/、refs/（零配置可跑）；
     #   只有换救援/off-lane/回退 base 或把目录挪到别处时才需要显式 export 或传 --ckpt 等参数
     #   默认权重（2026-11-01 08:3x 改判）：M14 clean 0.0903 / eval_act 0.08985 / 同机闭环干扰 0/1/2 三档 0.1975/0.1971/0.1866（三档全胜 base 14–19%）；
     #   回退规则：前 20 次抓取 <70% 就换回 base（--ckpt ckpt/base），回退后重新开 pilot 表，不中途换权重混统计
     # 包内 scripts/ 共 24 个（含 jcr-mmr-002_monday_gate.sh / jcr-mmr-002_policy_service.py / jcr-mmr-002_policy_client.py / jcr-mmr-002_engine_image_check.py / jcr-mmr-002_rehearsal.py / jcr-mmr-002_shadow_log.py / jcr-mmr-002_make_offlane_probe.py / jcr-mmr-002_planb_smoke.sh / jcr-mmr-002_trial_runner.py / jcr-mmr-002_monday_run.sh / jcr-mmr-002_accept.py / jcr-mmr-002_data_check.py / jcr-mmr-002_front_lane_check.py / jcr-mmr-002_wrist_scale_check.py）
     # 封版包构建后实测（2026-11-01 凌晨；以 ls -t 为准）：sha256sum -c 79/79 成功（10:5x 补 Plan B 跨主机实测后重打仍 79/79；10:4x 补腕部鲁棒性文档后重打仍 79/79；10:2x 加腕部安装尺度自检后重打；10:0x 加 front-lane 时 77/77；08:4x 时 76/76）；gate strict → G2 FAIL exit 4（预期，check_imgs 非现场安装图）；
     #   gate 默认路径已修：IMGS=$ROOT/check_imgs、日志写 $ROOT/logs；从 scripts/ 目录直接跑即可（不设 JCR-MMR-002_IMGS）；
     #   allow（JCR-MMR-002_ALLOW_CALIB_FAIL=1）→ G1–G5 全 PASS、FAIL=0 WARN=1、RC=0；
     #   救援工程验证模式（JCR-MMR-002_CKPT=$JCR-MMR-002_RESCUE_CKPT 再加 allow）→ G1–G5 全 PASS、RC=0；
     #   ckpt/candidate_m14、ckpt/rescue_m13、ckpt/offlane 三套权重各跑 engine_image_check 均 IMAGE_CHECK OK、actions (50,16)
     #   2026-11-01 04:3x 包复核：sha 72/72（当时 72 files）；calib 直接单跑（不设任何 env）也能在包内找到 weights/refs，
     #     不再联网下载 YOLO 权重；rescale mitigation 实测（样例图 raw FAIL、JCR-MMR-002_WRIST_RESCALE=0.66）→
     #     G2 PASS (engine rescale mitigation)、G1–G5 全 PASS、FAIL=0 WARN=1、RC=0；
     #     Plan B smoke（GPU，JCR-MMR-002_IMGS=真实 check_imgs）PASS，含 off-lane HTTP 分支（policy=offlane err_px=-128.3）
     #   2026-11-01 05:0x 包复验（adapter 加固 + 试次执行器后重打 73 files）：sha 73/73；strict → G2 FAIL exit 4；
     #   09:0x 默认权重 M14 复核：63 集整链回放品牌 63/63=100%（LB 95.9%）、链内抓取代理 61/63=96.8%（LB 90.9%）、failures 0（与 base 同结果，换默认无回归）；wrapper gate 已改为显式传 JCR-MMR-002_CKPT_DIR（解包到任意目录都可跑）
     #   2026-11-01 10:5x Plan B 跨主机实测（5090 客户端 → 2080Ti 服务，真实 LAN）：client --check PASS；on-lane grasp 187 ms、off-lane err_px=-128.30；adapter 跨机回放 ep6/ep0/ep20/ep34/ep36 品牌 5/5、setpoint 5/5；20 步 /step p50 150.8 / p95 178.0 ms，off-lane execute p50 154 ms → 400 ms chunk 预算 2.5× 余量；5090 已恢复上线可作备用策略机
     #   2026-11-01 08:4x / 09:1x / 09:3x / 10:0x / 10:2x / 10:4x 最终封版包（on-lane 默认改 M14 + 数据集体检 + 延迟实测 + 检测器 OOD + front-lane 几何自检 + 腕部安装尺度自检（含鲁棒性矩阵）后重打 79 files；以 ls -t 为准）：sha 79/79；gate --skip-gpu FAIL=0；allow(CPU) FAIL=0 WARN=1；
     #     on-lane 默认 ckpt/candidate_m14（clean 0.0903 / eval_act 0.08985 / 闭环 0.1866；三档干扰闭环全胜 base 14–19%）；回退 base 用 --ckpt ckpt/base
     #     推理预算实测：engine.step p50 76.8 ms（detect 55.2 / ACT≈20.5），HTTP JPEG q95 /step p50 91.2 ms、PNG 142.5 ms → 25 Hz 控制（chunk10）余量 5×
     #     补数据后先体检：python jcr-mmr-002_data_check.py --root /path/new200 --ref /home/<site-user>/Convert_to_LerobotDataset/owner-teleop_pipeline/1012-color --decode
     #   2026-11-01 10:0x 从包内脚本做全流程演练（CPU）：wrapper gate(allow) → new 60 → 8 次 runner 回放（左右臂×4 品牌，自动填表）→ summary → accept(REHEARSAL_ONLY) → archive 全通过；同轮修两处可用性问题：accept 在 n<60 时不再显示不可能的 k>=9（改「仅 pilot，不做达标判定」）、archive 改相对路径（解包即 trials CSV / trial_logs / logs / acceptance_report / README.txt）
     #   包内 jcr-mmr-002_trial_runner.py 实测：回放 ep6 自动填表、ep34 错手 arm_mismatch 不写表、Plan B HTTP 自动填表；
     #     allow（CPU）→ G1–G6 全 PASS、FAIL=0 WARN=1、rc=0；planb smoke（GPU）PASS（health/replay ep6/off-lane）；
     #     包内 adapter 含 arm_mismatch 与 --arm-check（ep6 右臂 grasped 26 iters、ep34 错手→mismatch、改左手 20 iters）
     #   全 63 集全链回放回归（训练集内，06:2x）：品牌 61/63=96.8%（单侧 LB 90.9%）、链内抓取代理 58/63=92.1%（LB 84.6%）；
     #     失败 2 例品牌（ep0 玻璃→芬达、ep36 左臂玻璃 UNVERIFIED）+3 例 setpoint 超差；训练集内回放不能替代真机 pilot
     #   06:5x/07:1x 腕部复核加固（vote5 + center 先验 + 低置信回退）后重跑 63 集：品牌 63/63=100%（LB 95.9%）、
     #     链内抓取代理 61/63=96.8%（LB 90.9%）、failures 0；剩 ep50/52 fanta setpoint 超差（动作误差）

     # 0.5) 一条命令按顺序跑闸门（首个 FAIL 停）：图默认读 $HOME/jcr-mmr-002agx/check_imgs/{front,wl,wr,offlane_front}.png（JCR-MMR-002_IMGS 可覆盖）
     cd $HOME/jcr-mmr-002agx/scripts && bash jcr-mmr-002_monday_gate.sh          # G1 preflight→G2 calib→G3 单帧→G4 off-lane→G5 rehearsal→G6 shadow（日志写 $HOME/jcr-mmr-002agx/logs/）
     #   --list 只打印命令；--skip-gpu 只跑 G1；解释器自动挑含 torch 的 python（JCR-MMR-002_PY 可覆盖）
     #   gate 会自己补 ultralytics 源码路径和 PYTHONPATH（不用再手 export）
     #   G2 判据（gate v3）：overall=PASS → 继续；WARN → G2 PASS 但 WARN+1；FAIL → **G2 FAIL 当场停（exit 4）**。
     #     现场先物理调腕部相机（缩放到 0.9–1.1，调高度/俯角），不要靠运行时 rescale；
     #     物理上实在调不了（安装位/焦距锁死）：救援权重只能减轻 ACT 误差（M13，腕部 1.3× 离线 +7.7%，
     #     但干净场景比 base 差约 5%；1.5× 仍 +39%），**不能把 G2 变 PASS**。以工程验证模式继续并记录超差：
     #       JCR-MMR-002_CKPT=$JCR-MMR-002_RESCUE_CKPT JCR-MMR-002_ALLOW_CALIB_FAIL=1 bash jcr-mmr-002_monday_gate.sh
     #     第二选择（物理调不动时，比救援权重更"就地"）：看 calib 打印的 engine fix option（= 瓶宽比），
     #       JCR-MMR-002_WRIST_RESCALE=<该值> bash jcr-mmr-002_monday_gate.sh  → G2 记 PASS+WARN（mitigation，非真相机对齐）
     #       效果：闭环仿真 base 1.3× 0.2310→0.2617→fix 0.2390（恢复约 7 成）；开环 base 1.3× 仍 +27%；
     #       M13 不要叠加 rescale（闭环 0.2229→0.2420 反而差）；1.5× 任何补救都不够，必须物理对齐
     #     只用数据集图做离线演练、明知 G2 会 FAIL 时：JCR-MMR-002_ALLOW_CALIB_FAIL=1 bash jcr-mmr-002_monday_gate.sh
     #     （此时打印 G2 PASS (calib FAIL → WARN)，汇总 FAIL=0 WARN=1，可继续到 G6）
     #   实测（10-31 23:30，解包 2332 + gate v3，check_imgs，CPU 全程）：
     #     allow 模式 → G1 PASS(22/23，WARN=数据集未给) / G2 PASS(calib FAIL→WARN) /
     #     G3 PASS(hold×2→grasp base actions(50,16) bbox [396.9,157.4,465.4,343.9]) /
     #     G4 PASS(off_lane=True policy=offlane err_px=-128.4) / G5 PASS(1/1) /
     #     G6 records 29 grasp25 p50 428.8ms p99 545.1ms wrist setpoint_ok 100%，FAIL=0 WARN=1 RC=0
     #     strict 模式（默认）→ G2 FAIL exit 4，提示物理调相机 / 救援权重 / allow 环境变量
     #   周一到现场：必须用**当天部署相机实拍**的 front/wl/wr 覆盖 check_imgs 样例图再跑（样例图瓶子距离不是现场安装距离）。

     # 1) 环境/路径/权重自检（gate 的 G1；单跑也行）

    PYTHONPATH=<ultralytics 源码> python jcr-mmr-002_preflight.py \
        --ckpt <ACT ckpt> --root <数据集> --yolo <yolov8m-worldv2.pt> --refs <refs 目录> --device cuda
    # 输出 27 项 PASS/WARN/FAIL；FAIL 必须为 0 才继续（--skip-infer 可先跳过模型加载）

     # 1.5) 现场三张图冒烟整条策略链（不依赖数据集/机器人，AGX 第一天就用它）
     #     front/wl/wr 用现场相机各拍一张（RGB），state 可先给 16 个 0 验证链路
     python jcr-mmr-002_engine_image_check.py --front f.png --wl wl.png --wr wr.png \
         --state 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0 --instruction "拿一瓶玻璃瓶" --arm right
     # 期望输出 IMAGE_CHECK OK（检测→选目标→擦除/标记→ACT 出 (chunk,16) 动作）；
     # 2080Ti 用数据集 ep6 三帧实测：hold×2 → grasp glass、bbox [396.9,157.4,465.4,343.9]、actions (50,16)

| # | 项 | 判据 | 不通过的后果 |
|---|---|---|---|
| P1 | 关节顺序与符号 | 16 维 = 左 7(+夹爪 dim14) + 右 7(+夹爪 dim15)，与数据集一致 | 动作发错关节/反向，危险 |
| P2 | 单位 | rad（数据集是 rad，非 deg） | 5.7 倍误差，直接撞 |
| P3 | 零位/偏置 | leader(teleop_) 与 follower(robot_) 的零位差已标定 | 绝对位置指令偏移 |
| P4 | 夹爪刻度 | 数据集 0–1（左空闲 0.02、右空闲 0.00）→ 现网夹爪命令区间 | 夹爪不闭或不松 |
| P5 | 单步回放 | 空载、限幅 0.05 rad、逐关节小步，实际−目标 ≤0.02 rad | 闭环不可用 |
| P6 | 执行通道 | 走 `/jcr-mmr-002/execution/timed_chunk/submit`（chunk_steps=10–25，20–25Hz） | 现有 RobotPosture 路径 5–8s/步，太慢 |
| P7 | 动作权 | RESS VLA relay（PID 17615）已停，无其他进程写控制量 | 双写冲突 |
| P8a | 腕部相机（最高优先） | 用**目标瓶宽度**做尺度：现网/数据集比在 0.9–1.1 内。数据集参考（夹爪闭合 ±10 帧内、活动臂腕部图、未裁框）：右臂 120.3 px、左臂 120.5 px（高度约 375 px 但约 40% 触底裁切，故用宽度）。脚本：`python jcr-mmr-002_calib_check.py --front f.png --wl wl.png --wr wr.png --arm right`（判据 0.9–1.1 PASS / 0.8–1.25 WARN / 其余 FAIL，并给出 rescale 系数；脚本自动找包内 weights/refs，**无需先 export、也不会联网下载**）。位姿无关的安装尺度用 P8d 的 `jcr-mmr-002_wrist_scale_check.py` 复核（夹爪锚；样例图 PASS 1.021/1.001 → 说明样例里相机安装正常，G2 FAIL 来自瓶子距离/位姿）。放大 10% → 动作误差 +15%（2080Ti 重跑的 base 开环更重：1.2× +30.9%、1.3× +53.2%、1.5× +95.5%）；平移 ±20 px、旋转 ±3°、亮度 ±10% 可忽略；**必须对焦**（模糊 σ1.2 → +13~21%） | 主输入 OOD，动作直接崩；尺度不匹配时先调镜头/安装，物理调不动再用运行时 rescale（`--wrist_rescale`/`JCR-MMR-002_WRIST_RESCALE`，闭环恢复约 7 成、开环仍留 +27%，报告记 mitigation），最后才是救援权重 |
| P8b | front 相机 | 640×480；30fps 输入按 25fps 节奏取帧；视角/尺度比 ≤1.3 | ACT 动作 +4.6–8.8%，检测召回 1.5× 掉到 70% |
| P8c | 前视相机几何（10:0x 新增） | 目标放已知训练货位拍 front：`python jcr-mmr-002_front_lane_check.py --front check_imgs/front.png --instruction 拿一瓶玻璃瓶 --arm right --expect-lane 428`；PASS \|dx\|≤40 / WARN 40–70 / FAIL>70。**必须带 --expect-lane**（不带只输出 ADVISORY：右 428+117=545，整体平移会被隔壁货位掩盖）。2080Ti 实测：样例图 +3.1 PASS、合成 +50 → WARN、+90/+140、错货位、空白图 → FAIL | front 相机被碰移位 → 货位先验 / off-lane 路由 / ACT 图像位置全错 |
| P8d | 腕部相机安装尺度（10:2x 新增，位姿无关） | HOME 位姿、爪张开、爪前无瓶：`python scripts/jcr-mmr-002_wrist_scale_check.py --wl check_imgs/wl.png --wr check_imgs/wr.png`；PASS \|s−1\|≤0.05 / WARN ≤0.10 / FAIL 其余（打印建议 `JCR-MMR-002_WRIST_RESCALE`）/ UNKNOWN=遮挡或点不够，重拍。2080Ti 实测：跨集 right 1.0002±0.0007、left 1.0017±0.0048、合成 1.2×/1.3×→1.2033/1.3004、真实样例 wl 1.0212/wr 1.0010 PASS | G2 瓶宽 FAIL 时先分清是相机安装还是瓶子距离/位姿（样例图就是安装正常但瓶子太远）；鲁棒性（10:4x）：±3° 倾斜/±20% 亮度/±20px 平移/σ1.5 模糊/JPEG q95 不误判，1.05–1.3× 误差≤2.4%，1.5×→UNKNOWN（先修安装） |
| P9 | 选臂与错手保护 | adapter 真机发动作前做一次选臂预检（检测+lane 先验）；`--arm` 与画面货位冲突 → 立即 `arm_mismatch` 并给出 hint，不会用错手抓；不确定用 `--arm auto`（2080Ti 实测：ep6/右→grasped、ep34 用 `--arm right`→mismatch、改 `--arm left`→grasped、Plan B 同样生效） | 用错手抓：碰撞/超程 |

## 2. 感知段检查（机器人静止）

0. **先做腕部相机一致性核对（P8a）**：把机器臂摆到数据集中夹爪闭合前的近似姿态、目标瓶放在该臂的**训练货位**（右 428/545、左 180/292 px），
   取三路画面跑 `jcr-mmr-002_calib_check.py --arm <right|left>`：活动臂腕部目标瓶宽度应 ≈120 px（比值 0.9–1.1 直接 PASS，0.8–1.25 先调镜头/安装再跑）。
   同时与数据集同相位帧并排看：瓶身在画面中的位置/占比、货架横梁位置、手爪遮挡比例。差异明显时先别跑 ACT——
   要么调整相机安装，要么补拍 20–30 条该机位数据。front 的一致性放到第二优先。
1. 启动检测器（YOLO-World yolov8m-worldv2.pt，imgsz=1280，conf=0.2，iou=0.5 + 品牌 refs）。
2. **输入必须是 BGR**：机器人 SDK 给 RGB，先转 BGR 再喂（离线踩过：不转会错 3/19）。
3. 检查同一帧里：瓶子个数、品牌、bbox、conf、margin；连续 30 帧看稳定性（抖动 < 5 px）。
4. 时延：检测 30–40 ms/帧（2080Ti 实测 29 fps，5090 更快）；若走 Agent 工具链注意 RPC 开销。
5. 记录：漏检率（目标在画面里但没框）、错品牌率、双框重复（需要跨类去重 IoU>0.5）。
6. **同品牌双瓶专项**：货架上放两瓶同品牌（相距 ≥150 px 或不同货位），确认 `select_target` 输出
   `n_cand=2, ambiguous=True, lane_ok=True, lane_px<70`，且选中的是**你指定**的那一瓶；
   若两瓶都在同一臂的货位（右 428/545、左 180/292）→ 应返回 `ambiguous_lane=True`，走 ask_user。
7. **相邻瓶遮挡专项**（2026-10-31 05:1x 补）：把干扰瓶挪到离目标 10–20 px、边缘重叠约 20%，确认
   `select_target` 仍选中目标（离线 20% 重叠选对 91.5%，35% 掉到 68.1%）；重叠 >30% 时预期会 no_target，
   这是**可用性**限制不是选错——此时应让 Agent 退回 home 位重看或 ask_user，不要硬抓。

## 3. 部署管线（本次 dry-run 用 B 方案：擦除优先；marker 只在 M6/off-lane 场景用）

```
front(RGB) --RGB→BGR--> YOLOWorld+品牌 --> dets ----> select_target(instruction, arm=arm)
                                                     |
                       +-----------------------------+------------------+
                       | 无匹配 → 返回 no_target，Agent 重试/换位/问用户              |
                       | 有匹配 → erase_others(front) 或 draw_marker(target)        |
                       +-----------------------------+------------------+
                                                     v
                          ACT.predict_action_chunk(50x16) --post--> 动作块
                                                     v
                        执行前 10–25 步（25Hz → 0.4–1.0 s），然后重新观测、重新检测
```

要点：
- `select_target` 必须传 `arm`（left/right）：它先按该臂训练数据里的两个货位（右 428/545、左 180/292）
  排序取最近，这就是同品牌双瓶能选对 97.8% 的原因；不传 arm 就退化成 max conf（22.8%）。
- 执行 **K=10~25 步**后重新推理（离线闭环仿真 K=10 最优，K=25 边界跳变 0.285σ）。
- 夹爪闭合（dim14/15 > 0.5）后停止刷新目标/停止擦除，避免把瓶子当干扰物擦掉。
- **夹爪闭合判定用「预测值 > 0.6 连续 2 帧」**（不是 0.5 单帧）：离线实测旧口径系统性偏早 6–8 帧（0.26–0.34 s）；
  改成 0.6+2 帧消抖后 test8/val8 MAE 11.99→9.78 / 13.32→10.89 帧、偏差 ≈0、**±5 帧命中率 0.22→0.38 / 0.23→0.35**。
  接近段仍留 0.5 s 余量（见最终方案 §5.5、实验文档 §4.24）。
- 目标 TTL：检测结果 1–2 s 内有效；超过则必须重检。
- **目标锚定（必开，`TargetTracker`）**：首帧 `select_target` 定锚后，后续 replan 不要重新按品牌选——
  手臂入画会挡目标、把品牌判错，导致 no_target 中断（离线 clean 组 2/47 就是这样失败的）。
  tracker 取「中心离上帧锚框最近且 ≤80 px」的检测续跟踪，品牌翻转也接受；漏检保留旧框继续擦（status=occluded），
  连续 miss>5 才 lost。lost 或锚框宽 < 期望 60%（被严重遮挡）→ 退回 home 位重看 / ask_user。
- **腕部复核（verify_grasp）**：夹爪闭合后 +5 帧内，用动作臂腕部相机跑同一检测器做品牌复核
  （离线 63 条：episode 级 93.7% 正确、3.2% 误判、3.2% 未检出）。规则：
  match → OK；mismatch → ask_user / 放下重试（不要继续搬运）；UNVERIFIED → 不否决、记风险。
   **危险方向已补测**（`eval_wrist_crossbrand.py`，06:3x）：把 A 品牌腕部图 + 声明错误品牌 B → 61/63 判 WRONG_BRAND、
  **0/63 放行**、2/63 UNVERIFIED，检出时拦截率 100%（对照：声明真实品牌 OK 58/63）。真机仍应做一次显式错抓注入复核。
  - **腕部设定点（新增，14:5x）**：63 条数据测出夹爪闭合瞬间目标瓶在活动腕视图里的相对位姿很紧——
    右臂 (dx,dy) = (+14.7,+6.7) ± (11.3,32.2) px，左臂 (−20.7,−31.1) ± (23.3,32.6) px，瓶宽约 125 px。
    `wrist_verify()` 现同时返回 `offset_px` / `bottle_w` / `setpoint_ok`（X 容差 ±60 px、Y 容差 ±80 px；用 60/60 会在真实抓取上多出 3/56 次误报重试、60/80 时 0/56 误报且仍能标记 2 例品牌误判）：
    `setpoint_ok=false` 是「空抓/抓偏」的早期信号 → 除品牌 mismatch 外再加一条规则：超限不搬运、回 home 重试并记日志；
    shadow 日志会汇总 `wrist_setpoint.setpoint_ok_rate`（`jcr-mmr-002_shadow_log.py --summary`）。
  - **腕部 TTA 兜底**（标定 WARN/FAIL 时才开）：`PickEngine(tta_wrist=[1.0,1.1,1.2])` 或 CLI `--tta_wrist 1.0,1.1,1.2`；
    把 1.2× 尺度误差 +41.7%→+24.2%、1.3× +70.5%→+45.1%，clean 代价 +2.6%；决策与不启用时逐位相同，
    延迟 p50 29.5 ms / p95 103.0 ms。PASS 时不要开，物理对齐优先。
- **擦除 vs 标记：已定，默认只用擦除**（2026-10-31 03:2x 补充证据）：
  - 擦除（零训练改动）：离线 test8 端到端 +0.9%（真实检测器在环，99.4% 选对）；同品牌双瓶 +1.0%；
    部署栈闭环仿真里 **0.1997 vs 不擦除 0.2108（−5.3%）**，K=10 时闭合帧差 13.0 vs 14.6；
    2080Ti 本机补跑 base+擦 = **0.2310**（M13 0.2339、M12 0.2576）→ 同一台机上仍是 base+擦最优，排序不变。
    代价是需要检出中带**全部**瓶子；漏一瓶就退回「有干扰」工况（离线 +14%）。周一先用它。
  - 标记（M1/M2/M6 已训练并评测）：**单独 marker 否掉，M6 翻案**。M1 闭环更差（0.2395、闭合差 27.9 帧）；
    M2 只恢复到 0.2068、marked_follow 仍 374 px（没学会跟框，只从 distract 获得鲁棒性）。
    **M6 = marker + relocate 标签**：mark 条件 −0.4%（绿框第一次是域内输入）、位置跟随 0.730 vs base 0.163、
    训练货位闭环 mark+erase 0.2043（只差 2.3%）。→ **marker 不是没用，而是必须和「目标位置平移」一起学**；
    它在部署里的角色是「告诉 M6 抓哪一瓶」，不是提升 base。
  - 保留 MarkedACTPolicy(mode="mark+erase") 接口；dry-run 默认 base+`mode="erase"`，off-lane 试点切 M6+`mode="mark"`。
  - 一个新事实（baseline 10 条件重测）：**同品牌多一瓶的干扰比异品牌小**（+0.6% vs +14.4%）。
    因此「同品牌」的主要风险在**选择**（lane 97.8%），不在动作；擦除对动作侧依然最有价值。

### 3.1 单入口：`jcr-mmr-002_pick_engine.py`（周一直接用这个，不要再自己拼）

```
from jcr-mmr-002_pick_engine import PickEngine
eng = PickEngine(ckpt='runs/act_train47/checkpoints/030000/pretrained_model', device='cuda', mode='erase')
# off-lane 备选（瓶子不在训练货位时）：
# eng = PickEngine(ckpt='runs/act_m6_reloc/checkpoints/030000/pretrained_model', device='cuda', mode='mark')
eng.begin(instruction='我要买一瓶可乐', arm='right')
out = eng.step(front_rgb, wl_rgb, wr_rgb, state16)      # detections 可选，默认内部跑检测器
# out['decision'] ∈ grasp | hold | ask_user | abort
# out['target']   = jcr-mmr-002.spec.target_spec/1（含 spec_id/candidate_id/brand/bbox/TTL 10 s）
# out['actions']  = 50x16 动作块（grasp 时非空）
# out['occluded'] = True 表示目标被手臂挡住、用的是上一次的框继续执行
```

- 内部已经串好：RGB→BGR 检测（`JCR-MMR-002Detector`）→ dedupe → 中层带 → `decide()`（lane 先验 + ask/abort 规则）
  → `StableChooser` 连续 3 帧 → `TargetTracker` 锚定 → 擦除其余瓶 → ACT → 腕部复核函数 `wrist_verify()`。
- 影子回放（test8 顺序帧 194 次 replan，真实检测器+ACT）：**grasp 决策 89.7% / hold 8.2%（开局稳定等待）/ abort 2.1%
  （全是目标被遮挡 >5 帧）/ ask_user 0**；选中框与 GT 的 IoU 均值 0.999；occluded 标记占 1/4。
  **口径（2026-11-01 更正）：这里是「决策占比」（返回动作块 vs hold），不是抓取成功率**——离线没有真机
  抓取反馈；抓取 ≥80% 只能靠周一真机试次表（trial_log）确认。
- Agent 层把 `out['target']` 直接当 `target_spec` 用；`occluded` 当正常状态（继续/降速），`abort` 才回 home 重看。
- **先问哪只臂**：`eng.suggest_arm(instruction, detections)` → `{arm, reason}`；`reason != "ok"` 一律 ask_user
  （同品牌跨双臂 `both_arms_reachable`、同臂双货位 `same_arm_ambiguity`）。实测：选对臂 98.4%、
  跨双臂 ask 98.4%、同臂双货位 ask 96.8%，失败全部是漏检（安全侧）。

### 3.2 机器人侧循环模板：`jcr-mmr-002_robot_adapter_template.py`（照抄结构，只填 4 个 RPC）

引擎不碰硬件；机器人侧的胶水代码见仓库根目录 `jcr-mmr-002_robot_adapter_template.py`（已用数据集回放跑通）：

```
from jcr-mmr-002_robot_adapter_template import RobotIO, run
from jcr-mmr-002_pick_engine import PickEngine
eng = PickEngine(device="cuda", mode="erase")
io = RobotIO(dry_run=True)          # 填 4 个方法：get_frames / get_state16 / send_actions / gripper_closed
res = run(eng, io, "我要买一瓶可乐", "right", K=10, control_hz=25, dry_run=True)
```

- 循环规则（都是离线量出来的）：**每执行 K=10 步重规划一次**（0.4 s @25 Hz，闭环仿真 K 扫描最优）；
  只执行 50 步块的前 K 步；每步 ±0.05 rad 限幅 + 夹爪 0–1 限位；`hold` 不发动作；`ask_user/abort` 停车上报；
  `occluded=True` 属正常（继续执行）；夹爪闭合后调 `wrist_verify()` 并上报 OK / WRONG_BRAND / UNVERIFIED。
- 离线自检（无需机器人）：`python jcr-mmr-002_robot_adapter_template.py --replay-ep 6 --instruction 拿一瓶玻璃瓶 --arm right`
  → 26 次迭代后夹爪闭合、`wrist_verify: OK glass`、`ok=True`。**周一先把这条跑通，再接真机 RPC。**
- **shadow 记录（必开）**：加 `--shadow-log logs/shadow_<date>.jsonl`，每次重规划写一条，跑完用 `python jcr-mmr-002_shadow_log.py --summary logs/shadow_<date>.jsonl` 出数字。
- **上机前先跑「软件在环」rehearsal**（数据集回放整条 loop，不碰硬件）：

  ```bash
  python jcr-mmr-002_rehearsal.py --episodes 6,14,20,28,34,47,48,57 --ckpt $JCR-MMR-002_CKPT --out-dir logs/rehearsal_gpu
  ```

  2080Ti 上已用 2080Ti base ckpt 在 CPU 跑过一遍：**8/8 ok、mean iters 22.5、腕部复核 8/8 OK**、单步延迟 p50 417–459 ms（CPU）；
  机器人上换成 GPU 后延迟应降到 100 ms 量级。产物 `act_eval_artifacts/rehearsal_cpu8/rehearsal_summary.json`。
  判读门槛（照离线与回放实测设）：`grasp` 占比 ≥85%（hold 只应出现在前 2–3 帧稳定性等待）、`abort` 0、
  `lane_ok` ≥90%、`brand_flips` 0、`occluded` <20%、时延 p95 ≤250 ms（2080Ti 回放实测 p50 187 ms，AGX 应更好）。
  与离线对照：shadow 回放 ep6 实测 grasp 26/28、lane_ok 100%、无擦除（回放无干扰瓶）、wrist OK；
  真机 shadow 若 abort 或 `no_matching_detection` 偏多，先查腕部尺度与光照，而不是改策略。
  样本：`act_eval_artifacts/shadow/shadow_replay_ep6_summary.json`。
## 4. 安全包络（先设死）

- 关节速度上限、加速度上限、每步最大增量（建议 ≤0.05 rad/步 @25Hz）。
- 关节限位从现网读，夹爪开度限位 0–1。
- watchdog：控制循环断流 200 ms 内停；串口/服务异常立即停。
- 首次运行把机械臂抬离货架 30 cm，先跑空抓（目标在画面但手臂不接触）。
- 每个 episode 开始前回 home；结束后回 home。

## 5. 第一小时执行顺序

0. −10–0 min：解包 + `sha256sum -c` + `source` 环境变量 + `jcr-mmr-002_preflight.py` **FAIL=0**（第 1 节）；
   走 Plan B 的话此时在 2080Ti 起 `jcr-mmr-002_policy_service.py`，AGX 侧 `curl -s http://<2080ti>:8770/health` 必须 ok；
   AGX 首次用客户端前先跑 `python scripts/jcr-mmr-002_policy_client.py --check --url http://<2080ti>:8770`（打印 python/架构、numpy、cv2、纯 Python PNG 编码自检、/health，期望 `CHECK : PASS`；AGX 上 cv2=no 属正常）。
1. 0–10 min：`jcr-mmr-002_engine_image_check.py` 三张现场图 → 必须 `IMAGE_CHECK OK`（权重/检测器/环境一次验完，不碰关节）。
2. 10–25 min：P1–P5 接口核对 + 单步回放（不出安全包络）。先跑 P1–P4 只读探针：
   `cd ~/jcr-mmr-002agx/scripts && python jcr-mmr-002_robot_adapter_template.py --probe-io 3 --live` → 必须 `PROBE_IO: PASS`
   （三相机 480×640×3 uint8 且 std>0、state16=(16,) 有限、两臂夹爪可读；FAIL 会打印缺 key/形状/dtype/常量帧/NaN）。
   Plan B 机器人侧不需要 torch，同样能跑。
3. 25–40 min：P6–P8 通道/相机 + 感知段检查（第 2 节）+ `jcr-mmr-002_calib_check.py` 腕部尺度 PASS/WARN。
4. 40–50 min：shadow mode —— ACT 出动作但不执行，人工比对“动作方向是否朝目标”；用 `--shadow-log` 记 JSONL。
5. 50–60 min：执行前 5 步、速度 30%，抓 3 次，每次夹爪闭合后跑腕部复核（verdict + setpoint_ok），记录成功/失败原因。

## 6. 记录表（现场填）

| 试次 | 指令 | 臂 | 检测品牌 | 选中框 IoU | 执行步数 | 结果 | 失败原因 |
|---|---|---|---|---|---|---|---|
| 1 | coke | right | | | | | |

失败原因分类：`no_detection` / `wrong_brand` / `wrong_grasp` / `missed` / `collision` / `timeout`。

### 6.1 验收统计口径（预注册，别用 60 次硬说达标）

- Day-1 **pilot 60 次**：只看点估计（品牌 ≥90%、抓取 ≥80%）与失败模式；60 次的单侧 95% 判据其实要 59/60 与 54/60，**仅凭 60 次无法统计宣称目标达成**。
- Day-2 **正式 150 次**：预注册判据 **品牌 ≥142/150、抓取 ≥129/150**（α=0.05 单侧 = 置信下限 ≥ 目标）；同时报 Wilson 区间与分品牌/分臂拆分。
- 命令：`python trial_log.py new --n 60/150` 生成表 → `python jcr-mmr-002_trial_runner.py --next --live` 每跑一次自动填行（操作员确认品牌/抓取/高度；Plan B 加 `--policy-url`；选臂预检硬停不写表）→ `python trial_log.py summary --csv ...`（自动给区间、判据、分品牌/分臂）→ `python trial_log.py plan`（阈值表）。
- 收工：`bash jcr-mmr-002_monday_run.sh accept day1` → `acceptance_report.md/json`（把 试次+gate+shadow 汇总成六态判定：ACCEPTED / ACCEPTED_NO_GATE / NOT_ACCEPTED / PILOT / REHEARSAL_ONLY / GATE_FAILED；等价 `python jcr-mmr-002_accept.py --trials ... --gate ... --shadow ...`）。
- 即使差 1–2 次也如实报区间，不许补测凑数；单格（臂×品牌）样本仅 ~19，差异 >15pp 先查失败原因再下结论。

## 7. 停止条件（任一触发就停）

- 实际−目标关节误差 > 0.1 rad 且持续 3 步；
- 任何碰撞/异响/夹爪卡死；
- 检测连续 10 帧无目标但画面中有瓶（感知不可靠）；
- 品牌判错一次（先停下来查，不要靠重试掩盖）；
- `ambiguous_lane=True`（同品牌两瓶各占该臂一个货位）且 Agent 没有消歧手段 → 停下来问人。

## 8. 与离线结论的对应关系（周一看到的偏差来源）

1. **场景不兼容 B1**：现网货架/相机位置与 1012-color 不同 → 模板/分布差异，先记录画面。
2. **货位只有 4 个**：目标在新货位属分布外，最可能表现为“伸手不到位/偏”。
3. **episode 尾部有放下段**：策略可能在抓起后继续往下放，需按夹爪闭合即停。
4. **动作单位/零位**：B2 未核对前，任何成功率数字都不可信。
5. **同品牌双瓶**：训练集每集只有一瓶，模型不懂「按指令选哪一瓶」；离线靠 lane 先验补救（97.8%），
   现网货位若与训练不同（B1）lane 先验会失效，必须先记录现网货架画面再定 lane 值。
6. **瓶子不在训练货位**：位置泛化探针显示移动 ±40 px 就开始失灵（实验文档 §4.4），先摆回原位。

## 9. 周一之后的数据/训练规划（等 dry-run 结果再定）

- 若接口通过、动作方向对：补采 150–200 条随机货位 + 多瓶干扰数据（每格 ≥30 demo），其中必须有
  **同品牌两瓶**和**目标在非训练货位**的场景，否则「按指令选对目标」这条永远只能靠 lane 先验撑。
- marker 分支：**已被 M1/M2/M3 全量评测否掉**（闭环 0.2395/0.2068/… vs base+erase 0.1997，marked_follow 仍 267–283 px），
  不再作为训练方向；M4/M5 已 kill。若将来要「框选提示」，需要的是**目标位置随机化的数据**，不是打框增强。
- 擦除（B）已是默认路线：不改训练，部署侧 erase_others；周一 dry-run 通过后先跑一周统计成功率。
- 增强实验里唯一可能还有价值的是 M9（腕部尺度抖动 wzoom）与 M10（组合）：它们针对的是 §P8a 腕部一致性风险，
  等 Monday 标定结果再决定是否采用（M6 之后自动排队运行）。
## 10. 语言入口（指令 → 品牌，`jcr-mmr-002_instruction.py`）

- 目的：用户/操作员的指令是中文（「我要买一瓶可乐」），检测器品牌是闭集（coke/fanta/sprite/glass），
  中间需要一个确定性的解析器（不启 LLM 也能用）。
- 规则：中英别名表；**最长别名优先**（可口可乐 > 可乐）；**否定词剔除**（不要/别/not/except，
  取词到别名之间最多 12 字，且遇到逗号/句号或正向词 要/拿/换/来/want 则否定作用域中断）；
  多品牌时按动作/正向词选定；裸「水」在「汽水/果水」里不当作玻璃瓶（保持歧义）；
  无品牌或多义 → 返回 None。
- 已接入 `jcr-mmr-002_target_pipeline.select_target`；None 时 `target=None`、`reason=no_matching_detection`，
  **Agent 层必须 ask_user 或 abort，禁止执行**（ACT 仍会给出一个无条件动作块，不能拿来用）。
- 实测（5090，act_train47/030000，ep6 帧 0，构造 2 coke + 1 sprite 三个检测框，arm=right）：
  - 「我要买一瓶可乐」→ brand=coke，选中 x 515–592 的真目标（lane_px 8.5，n_cand 2，ambiguous_lane false）；
  - 「拿瓶雪碧」→ brand=sprite，lane_px 328（不在任何货位 → 超出可达范围，Agent 应拒）；
  - 「pick up the sprite bottle」→ sprite；「去冰箱看看」→ None / no_matching_detection；
  - 单测 **31/31** 通过（10:40 扩充）：含「不要可乐，要雪碧」→ sprite、「not coke, fanta please」→ fanta、
    「除了可乐随便来一瓶」→ None、「先把可乐放下，再拿雪碧」→ sprite、「拿一瓶矿泉水/帮我拿瓶水/要一瓶透明的/
    I would like a bottle of water」→ glass、「拿瓶汽水/随便拿一瓶」→ None、「可以帮我买一瓶可口可乐吗？」→ coke。
## 11. 与现有 Agent 层契约的对接（`target_spec` / `execute_pick` / `verify_grasp`）

现有 Agent 层（`jcr-mmr-002_agent/docs/agent_layer_design.md`）用 `target_spec` 冻结目标、`execute_pick` 启动策略、`verify_grasp` 验证。本次 ACT 策略按同一契约挂进去即可，不需要改 Agent：

| 契约点 | 本策略（act_erase）的做法 |
|---|---|
| 策略名 | `act_erase`（policy.name），`control_hz=25`，`action_h=50`，**实际只执行前 10 步**（实验文档 §4.9 K 扫描：K=10 最优，边界跳变 0.096σ、夹爪帧差 6.0） |
| 输入 | `target_spec`（brand + bbox + slot，10 s TTL，不可变）+ 三路图（front + wrist_left/right，25 fps）+ `observation.state[16]` |
| 每 episode 起点 | 读 spec → 当前 front 检测 → `select_target(instruction, arm)` 复核 spec 仍有效（bbox 与当前检测 IoU>0.5、品牌一致）→ `erase_others(front)` → ACT chunk |
| 重规划 | 每执行 10 步重新取图、重新检测、重新擦除（2.5 Hz）。**不做逐帧擦除**（检测 35 ms + 推理 11 ms，25 Hz 下余量够但没必要） |
| 目标消失/新候选 | spec 品牌在当前检测里消失 → `E_TARGET_EXPIRED` 语义，stop + ask_user；出现 `ambiguous_lane` → 停并 ask_user（实验文档 §4.5） |
| 夹爪闭合 | 由 state dim14/15 判闭合（右 dim15、左 dim14）；闭合后 +5 帧跑一次腕部复核（`eval_wrist_verify` 离线 93.7% 正确 + 设定点偏移），mismatch 或 `setpoint_ok=false` → 停/放下重试，UNVERIFIED → 不否决但记风险 |
| 失败/安全 | 任何 `lane_ok=false`、`target` 为空、或单步目标变化 >0.05 rad（P5 对不上时）→ 立即 stop（安全包络见 §4）；策略**永不**在没有合法 spec 时输出动作 |

待周一确认的接口细节：①策略跑在 AGX 还是 2080Ti（5090 已于 10:20 被关机；推理 11 ms/块 @5090、2080Ti 约 40 ms，若跨机还要算网络往返）；②`execute_pick` 的 `arm` 由 Agent 传，策略不再自行推断；③`verify_grasp` 的 `policy` 字段填 `act_erase` 以便日志区分。

**运行位置两个方案（周一按 AGX 环境决定）**：

- **A（首选）AGX 本地跑**：AGX 开机后 scp 部署包（571 MB，已 34/34 校验）解包、装依赖（包内 `wheels/` 有 lerobot wheel +
  `requirements-lerobot.txt`）、`jcr-mmr-002_preflight.py` FAIL=0 后直接跑。前提：AGX 的 python 环境能装上 lerobot 0.6.1（Jetson 上 torch 用 JetPack 自带版本，不要 pip 装 torch）。
- **B（兜底）策略跑在 2080Ti，AGX 只做 RPC + 取图**：已经写好并自测通过 `jcr-mmr-002_policy_service.py`
  （HTTP 服务，AGX 侧只需 python3 + numpy，**不需要 torch/lerobot**；cv2 可选——没有 cv2 时客户端自动改用 PNG 编码，服务端 cv2.imdecode 同样能解，已实测）：
  `POST /begin {instruction, arm}` → `POST /step {front, wrist_left, wrist_right, state[16]}`（图 = base64 JPEG）
  → 返回 `{decision, reason, target, actions[50][16], execute_steps=K, n_erased, lane_ok, align}`；另有 `/wrist_verify`、`/health`、`/reset`。
  2080Ti 上起服务：`python jcr-mmr-002_policy_service.py --port 8770 --mode erase --K 10 --device cuda`；
  自测（起服务 + 用数据集 ep6 走完整 HTTP 往返）：`--selftest --ep 6 --instruction 拿一瓶玻璃瓶 --arm right --device cpu`
  → 实测 **hold×2（稳定性等待）→ grasp×2、actions (50,16)、wall 5.1 s（CPU）**；腕部复核加 `--wrist_frame 259`（ep6 夹爪闭合帧）
  实测 **verdict OK / brand glass / offset [19.7,48.2] px / setpoint_ok=True**（接近帧则是 `setpoint_ok=False`，判据有效）。
  AGX 侧实现 `RobotIO`（相机取图 + JCR-MMR-002 timed_chunk 接口），帧走 LAN（同网段往返 <1 ms，2.5 Hz 重规划完全够）。
  **AGX 侧代码已经准备好**：`jcr-mmr-002_policy_client.py` 只依赖 numpy + 标准库（cv2 可选：没有 cv2 时自动改用 PNG，已用「屏蔽 cv2」的客户端端到端实测；不 import torch/lerobot），
  提供 `PolicyClient`（`/begin` `/step` `/detect` `/suggest_arm` `/wrist_verify` `/health` `/reset`）与 `RemoteEngine`；
  `jcr-mmr-002_robot_adapter_template.py --policy-url http://<site-ip>:8770` 已端到端实测：**26 次迭代抓到、
  wrist_verify OK glass / offset [18.3,44.9] / bottle_w 119.0 / setpoint_ok=True / clipped=0**。
  服务侧已补 `/detect` 与 `/suggest_arm`（给 detections 或 front 图），回放脚本里 `suggest_arm` 也能走 HTTP。
  好处：2080Ti 上环境、权重、数据、评测全部已验证，周一零安装风险。
  **03:3x 复核（2026-11-01，用 0320 解包 + 包内权重）**：从解包根起 `scripts/jcr-mmr-002_policy_service.py --ckpt ckpt/base --offlane_ckpt ckpt/offlane --offlane_mode mark` → `/health` OK；
  `svc_roundtrip.py` 全接口 PASS（on-lane `grasp actions(50,16)`；off-lane `policy=offlane / align.err_px=-128.3`）；`/step` 延迟 p50 81.6 ms / p95 89.3 ms（2.5 Hz 够用）；
  adapter 走 HTTP 回放 ep6 → `grasped` 26 iters / wrist OK / setpoint_ok True / clipped 0；G7 实测 PASS。
  本轮修掉 3 个会阻断 HTTP 部署的 bug：①off-lane 分支返回 numpy ndarray → `_send` 的 `json.dumps` 抛 `TypeError: Object of type ndarray is not JSON serializable` → `/step` 500（已加 `_jsonable()`）；
  ②`--selftest` 构造 PolicyServer 时漏传 `offlane_mode`/`tta_wrist`；③`jcr-mmr-002_pick_engine.py` 在解包目录直接跑时 `offline_annot`/`ultralytics` 找不到（已加 `_ensure_import_paths()`）。
  另新增 `scripts/jcr-mmr-002_planb_smoke.sh`：一条命令验证整条 Plan B（自起服务 → ep6 HTTP 回放 → off-lane HTTP → 三行汇总），实测 health/replay/off-lane 全 PASS。
  **05:5x 腕部复核加固（已进包）**：Plan B 客户端默认 **JPEG q95**（`JCR-MMR-002_JPEG_QUALITY` 可覆盖；`JCR-MMR-002_IMG_CODEC=png` 强制无损）——
  q88 会把抓取前帧的芬达检出从 0.457 压到 0.145、同时留下夹爪手指的 glass 假阳性 0.318，复核翻成 WRONG_BRAND；q95 恢复（0.367 > 0.331）。
  `wrist_verify` 现在丢弃「贴底边 + 高度 <35%」的 **glass 夹爪手指假阳性**（63 集回归：闭合帧正确 56→57/63、闭爪前一帧 54/63 持平）；
  闭爪帧被瓶子挡住检测不到时，adapter 自动用**闭爪前一帧**复核（`verify_source=preclose`）。
  实测：8 集全链回放 brand 8/8 + setpoint_ok 8/8；Plan B HTTP 回放 ep20 → `grasped` 21 iters / 芬达 0.367 / setpoint_ok True；
  `jcr-mmr-002_trial_runner.py` 走 HTTP ep20 自动填 `detected_brand=fanta` / `notes` 含 `verify=preclose`。
  另外 **Plan B 全 8 集 HTTP 回放**：brand 8/8、setpoint_ok 8/8、failures=[]（同一服务、q95+preclose；logs/rehearsal8_http.log）。
  **06:5x/07:1x 腕部复核再加固（已进包）**：①`wrist_verify` 选框由 maxconf 改为「离腕部设定点最近」（center 先验：189 帧 88.9%→90.5%、闭爪帧 57→58/63，ep0/ep25 被修正）；②0.2 无框时按 0.12 低置信再检，只接受距设定点 ±90/110 px、宽 70–170 px（+2.6 pt，无误判）；③adapter 默认 `--wrist-vote 5`：闭爪帧 UNVERIFIED/WRONG_BRAND 时用闭爪前 5 帧投票，只统计检出帧、WRONG 需 ≥2 票 OK 才覆盖（`verify_source=preclose_vote k/n`）。组合后闭爪帧单帧复核 57→60/63（189 帧 88.9%→94.2%）；**全 63 集整链回放品牌 63/63=100%（LB 95.9%）、链内抓取代理 61/63=96.8%（LB 90.9%）、failures 0**（训练集内一致性，不是真机成功率）。

**策略 checkpoint 选择（已定，10:40 更新）**：
- 权重来源：①优先 5090 的 `act_train47/030000`（batch16，指标全量验证过），若周一能开机就 scp 回；
  ②否则用 2080Ti 重训的 `~/jcr-mmr-002run/runs/act_base_2080ti/checkpoints/030000/pretrained_model`（同数据同超参，batch 8）；
  **已训完并评测（10-31 13:17）**：离线动作 arm-only 0.10688（−30.8% vs persistence）、eval_mark clean 0.10997、
  distract +21.7%、erase +1.7%（pairwise 恢复 87.1%）、marked_follow wrong 283.8 px、夹爪 close MAE 11.25 帧 →
  与 5090 版定性完全一致，绝对差约 9%。**闭环已在本机补跑：base+擦 0.2310**（M13 0.2339、M12 0.2576 → 排序与 5090 一致；08:3x 起 on-lane 默认改 M14 0.1866）。
  ③两套都拿不到就在 2080Ti 现训 20–30k 步（约 2.8 h）。**跨机加载先试一次**（torch 2.10/lerobot 0.6.1 vs 2.11/0.6.2）。
- **默认 = M14（`ckpt/candidate_m14`）+ `--mode erase`（2026-11-01 08:3x 改判）**。
  理由：M14 clean 0.0903 / eval_act 0.08985，同机三档干扰闭环 0.1975/0.1971/0.1866 全胜 base（0.2301/0.2321/0.2310）14–19%；旧 base 降为后备（现场前 20 次抓取 <70% 回退并重开 pilot）。M1/M2/M3 增强模型闭环 0.2068–0.2432 更差（收益与擦除重叠）。
- **off-lane 备选 = 部署包里的 `ckpt/offlane`（M6-2080Ti：relocate+mark+jitter+photo，`~/jcr-mmr-002run/runs/act_m6_2080/checkpoints/030000/pretrained_model`）+ `--mode mark`；5090 版 `act_m6_reloc/030000` 能力相同（0.730/0.563 vs 2080Ti 0.717/0.511）**。
  理由：M6 把位置跟随增益从 0.163 提到 **0.730**（带绿框）/ 0.563（不带），训练货位闭环只差 2.3%（0.2043 vs 0.1997）；
  单步欠冲 30%，靠 2.5 Hz 重规划收敛。**仅当瓶子无法保证在训练货位 ±40 px 时启用**。
  注意：2080Ti 版 M6 的 `distract_erase` 反常（1.274×clean，base2080 1.017）→ **off-lane 用 M6 时不要擦除**（引擎 `offlane_mode=mark` 默认就不擦）。
- **off-lane 输入处理可配**（2026-10-31 新增并实测）：`jcr-mmr-002_robot_adapter_template.py` / `jcr-mmr-002_policy_service.py` / `jcr-mmr-002_engine_image_check.py` 都有
  `--offlane_mode {mark,erase,mark+erase}`（也可 `export JCR-MMR-002_OFFLANE_MODE=...`），默认 `mark`（M6 画绿框）。
  2080Ti 实测：`--offlane_ckpt ckpt/offlane --offlane_mode erase` → `policy=offlane / align err_px=-128.4 / actions(50,16)` 正常。
  只有将来换成 **M14（relocate 不画框）** 通过预注册判据时，才改成 `--offlane_mode erase`；当前不要动。
  （M14+erase 备选链路已用包内 `ckpt/candidate_m14` 实测：`offlane_front.png` → `IMAGE_CHECK OK` actions(50,16)；当前仅备选，默认仍是 M6+mark。）
- M4/M5 已 kill（marker 单独无效）；M10（组合增强）随 5090 关机作废，**M13（M10 替代：relocate+mark+jitter+distract+dscale+wzoom）已排在 2080Ti 队列**；M12（只 wzoom）也在跑，用来隔离腕部尺度增强。
- **base/off-lane 自动路由已实现**（2026-10-31）：`PickEngine(offlane_ckpt=<M6/M13 路径>)` 每帧按 `lane_of` 距离自动切换——on-lane 走 on-lane 默认权重（08:3x 起 M14，后备 base）+erase，off-lane 走 relocate 模型+画绿框，返回值附带 `align`（`jcr-mmr-002_lane_servo.plan_step` 建议的单步 `delta`/残余 `err_px`）供 Agent 决定是否先粗定位；未配置 offlane 时保持原行为（over-lane 判据仍在 `decide()` 里，`target_outside_taught_lane` → ask_user）。单测 `test_offlane_routing.py` 三分支 ALL_OK。
- **路径已环境变量化**：`JCR-MMR-002_CKPT / JCR-MMR-002_OFFLANE_CKPT / JCR-MMR-002_YOLO / JCR-MMR-002_REFS / JCR-MMR-002_REFS_NEG / JCR-MMR-002_ROOT / JCR-MMR-002_LEROBOT_SRC`（默认值指向 2080Ti 当前路径），换到 AGX/4090 只改 env，不改代码。
## 12. off-lane 预案：粗定位视觉伺服（P2，只在「瓶子不在训练货位」时用）

背景：ACT 只在 4 个训练货位见过目标（右 428/545、左 180/292 px）；base 模型对目标横移的跟随增益只有 0.06–0.26
（实验文档 §4.4），**它不会自己把手臂开过去**，瓶子不在货位内第一步就滑出分布。
**07:05 更新**：M6（relocate+mark 训练）把跟随增益提到 0.73 / 0.56（§4.21），因此 off-lane 有两条路：
①换 M6 + `--mode mark`（首选，纯策略端，无需新增控制）；②保留 base 但加 `jcr-mmr-002_lane_servo.py` 粗定位伺服（P2，下面描述）。
周一顺序不变：**先把瓶子放在训练货位上用 base 验收**；只有在「货位内通过、off-lane 失败」时才启用①②（先试 M6，伺服作为兜底）。

**已接进引擎（16:0x 修，首选路径）**：选择阶段的严格 lane 门现在会在加载了 `--offlane_ckpt` 时放行
「离最近训练货位 ≤ 160 px」的目标，判成 `decision=grasp, reason=off_lane` 并自动换 off-lane 模型（默认 `--mode mark`），
同时把 `align`（`err_px` / `delta` 7 维 / `next_state16`）一起返回给 Agent，由 Agent 决定先伺服还是直接执行。
超过 160 px 仍然 `ask_user`（不在训练分布内）。周一自检一条命令：
```
python jcr-mmr-002_engine_image_check.py --front check_imgs/offlane_front.png --wl check_imgs/wl.png --wr check_imgs/wr.png \
  --state <16 个数> --instruction 拿一瓶玻璃瓶 --arm right \
  --ckpt ~/jcr-mmr-002agx/ckpt/base --offlane_ckpt ~/jcr-mmr-002agx/ckpt/offlane --device cuda
```
2080Ti 已在合成 off-lane 场景（cx=300、真实检测器）验过：不给 offlane → `NO_ACTION/target_outside_taught_lane`；
给 offlane **（已用真 M6-2080Ti 权重复跑，16:34）** → `grasp/off_lane/policy=offlane/lane_ok=False/align err_px=-128.4`、
`delta=[0.08,-0.049,-0.1,-0.047,0.1,-0.019,-0.1]`（按 0.10 rad 限幅）、actions (50,16) → `IMAGE_CHECK OK`。

预案逻辑（`jcr-mmr-002_lane_servo.py`，纯 numpy，无模型依赖）：
```
检测到目标 cx → |cx − 最近货位| > 40 px ？
  ├─ 否 → 直接走正常管线（检测→选目标→擦除→ACT）
  └─ 是 → 小步视觉伺服：dq = gain · slope · err（slope≈0.0039/0.0052 rad/px），
           每步 ≤0.10 rad、总行程 ≤0.60 rad、最多 10 步；每步重拍重检；
           误差 <40 px 后把控制权交回 ACT。
```
- 方向不是经验证的：`slope` 来自演示的跨物体回归（R² 0.70–0.93），只借量级；固定瓶子下 `dcx/dq2` 的符号来自相机几何推导。
  因此控制器内置**方向自校正**：某一步误差变大 >12% 就反转一次符号并把增益减半。首次真机务必用最小步长（0.03 rad）试一步，
  人工确认 cx 朝期望方向变化后再放开。
- 安全：单步 0.10 rad 在 25 Hz 下相当于 2.5 rad/s，**执行时务必放慢到每步 0.5–1 s**（用 timed_chunk 或逐步发送），
  且总行程 ≤0.60 rad；超限 abort。夹爪保持开度不动。
- 期望效果（模拟，一阶响应 ±4 px 噪声）：右臂从 cx=700（偏右 155 px）约 5–8 步收敛到 545±40，累计 0.5 rad；
  左臂从 cx=60 约 4 步到 180±40。**这是开环推演，不是真机结论**；真机先做 1 次单步验证。
- 计划级闭环测试（`test_lane_servo_loop.py`，植物模型=演示回归斜率 + 每步 3 px 噪声 + 植物增益 0.6–1.4）：
  正确极性 **53/53 收敛**（平均 3.3 步、末误差 29.3 px、总行程触及 0.60 rad 上限）；
  极性相反 **16/16 收敛**（平均 8.1 步、末误差 33.9 px，靠自适应反转，增益降到 0.2–0.5）。
  说明控制器数学与保护逻辑成立；**真机符号仍需按上面「最小步长试一步」确认**。
- 不做的理由（若你想更快）：直接把瓶子摆到训练货位，连这层都不用；补 150–200 条随机货位数据后也不用。
