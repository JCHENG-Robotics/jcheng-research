# JCR-MMR-002 数据采集计划（真机落地版）

创建：2026-10-31（离线实验期间编写，供周一/下周执行）
关联：目标「按语言指令抓对目标」，验收 **正确品牌 ≥90% + 抓取成功 ≥80%**
关联文档：[20261031_deploy_checklist.md](20261031_deploy_checklist.md)、
[20261031_target_cond_act_experiments.md](20261031_target_cond_act_experiments.md)、
20261030_act_offline_eval.md（原文件未随本次抽取）

## 0. 一句话

现有 1012-color（63 条 / 38,067 帧）只够**验证管线**，不够真机验收：它每集货架中带只有**一瓶**、
目标只出现在**4 个固定货位**（x≈180/292/428/545）、没有同品牌双瓶、且是旧工位旧相机位置（B1）。
要达标，下一批数据的关键不是「更多条」，而是**场景随机化**：目标位置连续变化、多瓶共存、
同品牌两瓶、抓完即停。建议 200 条（160 条核心随机化 + 40 条同品牌对），按 2 人 3 天完成。

## 1. 缺口 → 采集对策

| # | 缺口（证据） | 部署后果 | 这批怎么补 |
|---|---|---|---|
| D1 | 目标只有 4 个货位；移动 ±40 px 就开始失灵（实验文档 §4.4，右移增益 6–22%、左移方向反） | 瓶子不在训练货位 → 伸手不到位 | 目标 x 连续随机，每臂 ≥10 个新位置、每位置 ≥6 条 |
| D2 | 每集中带只有 1 瓶；多 1 瓶异品牌离线 +14.4% 误差 | 真实货架多瓶 → 动作被推偏 | 每集随机 1–4 瓶（1/2/3/4 瓶各占 25%） |
| D3 | 训练集没有同品牌双瓶；max-conf 选对 22.8%，lane 先验 97.8%（§4.5） | 两瓶同品牌 → 抓错品牌 | 40 条同品牌双瓶（两瓶间距 ≥120 px，分置不同货位） |
| D4 | 每集都含「抓起→放下」两段，任务文本只写 Pick up | 抓起后继续往下放 | 新数据只做 **pick-only**：夹爪闭合后 0.5 s 停 |
| D5 | 只有 63 条，每格（臂×品牌）7–8 条；ACT 5K 步就饱和（离线报告 §3.8） | 过拟合、泛化差 | 每格 ≥20 条（4 品牌 × 2 臂 × 20 = 160） |
| D6 | 采集工位/相机 ≠ 部署工位（B1：现网 head 视野更近、瓶更大、Fanta/Coke 同架） | 分布偏移，离线数字不可信 | **必须在部署工位、按部署相机位置录**，录完先做一次离线回放 |
| D7 | 相机内参/外参 valid=false、深度未解码（B6） | 无法做 3D 目标点/坐标通道 | 采集前先标定 front + 两 wrist 的内参和手眼外参，存档 |

## 2. 场景矩阵（每条 episode 随机抽样）

| 维度 | 取值 | 备注 |
|---|---|---|
| 臂 | 左 / 右 | 两臂各半；一条只动一条臂 |
| 品牌 | coke / fanta / sprite / glass | 每格 ≥20 条 |
| 目标位置 x | 在货架中带内连续随机（避开两端 40 px），每臂 ≥10 个位置 | 位置要**跨臂一致**，方便 lane 先验更新 |
| 货架层 | 中带为主（y2 160–350），另 20% 放上带/下带 | 上带罐装暂不作为目标，仍保留作背景 |
| 共存瓶子数 | 1 / 2 / 3 / 4 瓶 | 其余瓶品牌随机；同品牌对只在 D3 专项里出现 |
| 同品牌对 | 目标 + 同品牌干扰，间距 ≥120 px，分属不同货位 | 40 条专项；其中一半让干扰瓶更靠近相机（更大/更高 conf） |
| 光照 | 正常 / 一侧补光 / 关一半顶灯 | 每 20 条换一次，记录到 meta |
| 手臂遮挡 | 15% 的 episode 起始时手臂部分挡货架 | 训练「擦除/标记」时的鲁棒性 |
| 干扰物 | 顶部易拉罐、底部零食袋始终在画面里 | 保持与现网一致 |

## 3. 每条 episode 规范

1. 起始：回 home → 移动到「自然起始位」（不要每次都同一姿态，±0.05 rad 抖动）。
2. 指令：操作员口述品牌（coke / fanta / sprite / 玻璃瓶），录进 task_text；文本格式沿用
   「Pick up the <brand> bottle」+ 中文别名映射，避免模型/规则不一致。
3. 遥操作抓起，**夹爪闭合后 0.5 s 停止录制**（不要再放下）。
4. 时长 8–15 s、25 fps；失败/碰倒的 episode **也保留**（标 success=false，用于失败分析）。
5. 每 10 条换一次布局，避免连续同位置；每 20 条换一次光照。
6. 记录到采集表：时间、臂、品牌、目标位置（货架上的物理标记编号）、共存瓶数、光照、成功/失败。

## 4. 工位与相机（必须在部署工位）

- front 相机固定在 JCR-MMR-002 头部部署位置（高度/俯仰角与部署一致，拍照存档并记录数值）。
- wrist_left / wrist_right 按部署安装，走线不遮挡视野。
- 先用棋盘格标定三路内参 + front→base 手眼外参（B6），结果存 calib/。
- 采集分辨率 640×480、25 fps（30 fps 相机做重采样，与现管线一致）。
- **录完 5 条就先做一次离线回放**（用现 ACT checkpoint 可视化预测方向），确认画面与训练分布可比，
  再继续采 200 条；否则整批数据作废。
- **腕部尺度必须核对**（P8a，实验文档 §4.13）：ACT 约 80% 动作信息来自腕部相机，腕部图里目标瓶宽度
  放大 10% → 动作误差 +15%，1.3× → +70%。判据：夹爪闭合 ±10 帧内、活动臂腕部图目标瓶**宽度 120±12 px**
  （脚本 `jcr-mmr-002_calib_check.py --arm <right|left>`）。采集中途换镜头/支架后必须重测，参考值随新数据重算。
- 新数据录完当日用 `offline_annot/annotate.py` + `build_sidecar_remote.py` 生成标注与 sidecar，
  并在新数据上重算 120 px 腕部参考与 4 个（或更多）货位先验，写进部署清单。

## 5. 数量与排期

| 批次 | 内容 | 条数 | 人时（2 人） |
|---|---|---|---|
| A | 单瓶 + 目标位置随机（4 品牌 × 2 臂 × 8 位置） | 64 | 6–7 h |
| B | 多瓶（2–4 瓶，含异品牌干扰） | 64 | 7–8 h |
| C | 同品牌双瓶专项 | 40 | 5 h |
| D | 光照/遮挡补充 | 32 | 4 h |
| 合计 | | **200** | **≈22–24 h（3 天）** |

节奏参考：遥操作熟练后 8–10 条/小时；一天 6 小时有效采集 ≈ 50–60 条。

## 6. 采集后处理（当天做完）

0. **一条命令跑完 1b–3（新，2026-10-31 14:5x）**：数据集落到 2080Ti 后

   ```bash
   python jcr-mmr-002_onboard_dataset.py --root <dataset_root> --repo-id jcr-mmr-002/<name> --name <name> \
       --val-eps <held-out> --test-eps <held-out> --steps 30000 --batch 8
   ```

   它按顺序做：`validate`（FAIL>0 直接停，除非 `--force`）→ `annotate.py --camera front`（自动生成 config，
   refs/weights 走 2080Ti 路径）→ `build_sidecar_remote.py` → 训练（自动排除 val/test 的 episode）→
   `eval_act --full_horizon` + `eval_mark`；产物集中在 `~/jcr-mmr-002run/onboard/<name>/`（`validate.json`、
   `annot/annot_front.jsonl`、`target_sidecar.jsonl`、`eval_*.json`、`report.json`），日志同名 `onboard.log`。
   只跑部分阶段用 `--stages validate,annot`；先看命令不执行用 `--dry-run`。
   注意：`eval_mark` 的干扰瓶 crop 默认仍用 1012 的 `crops.npz`（跨批合成），只用于域内对比，不是新数据自评。

1. QA 脚本：检查帧数/丢帧、夹爪事件（闭合/张开）、task_text 与品牌一致、目标是否全程可见、
   起始/结束姿态是否在限位内；输出 qa_report.csv。
1b. 结构体检（先跑，10 秒出结论）：`jcr-mmr-002_validate_dataset.py --root <dataset> [--annot front.jsonl]`
   自动检查三路相机/尺寸、state-action 16 维、fps、episode 长度、**左右夹爪空闲基线是否对称**、
   |action−state| 分位与尾段占比、跨 episode 起始位姿离散度、task 文本是否含臂别/货位、
   目标 cx 覆盖（>4 个货位才够位置泛化）。在 1012-color 上的基线输出：
   三相机/尺寸/维度/fps/长度 PASS；**左右夹爪空闲基线不对称 0.0118 FAIL**（0.00 vs 0.02）、
   |a−s| p99 0.50 与 p99 尾段、起始位姿 dim10 std 0.33、task 文本只有品牌 WARN。
   新数据集必须在 FAIL=0 之后再进训练，否则同样的坑会再吃一次。
1c. 验收口径（这批数据必须让下列检查从 WARN 变 PASS，否则采集没解决问题）：

| 检查项 | 1012-color 现状 | 新数据目标 |
|---|---|---|
| `putdown_tail_cut` | **WARN**：action 通道 63/63 集在夹爪闭合后又松开（闭合点仅在 episode 34.6% 处）→ 每集都带放下段 | **frac_reopened ≈ 0，close_frame_frac 0.75–0.95**（抓完即停） |
| `multi_bottle_scenes` | WARN：仅 2.5% 帧有 ≥2 个中层瓶 | **≥10%** 帧有 2+ 瓶（D2） |
| `target_lane_coverage` | PASS 但只有 13 个 40 px 分箱、实际 4 个簇 | ≥8 个不同目标 cx 簇，且每簇 ≥6 条（D1） |
| `gripper_idle_symmetric` | **FAIL**：左右空闲基线 0.00 vs 0.02（泄漏「哪只臂」） | 采集后统一把张开态归一到同一值（0.00），FAIL=0 |
| `action_state_p99` | WARN 0.50、max 1.81（尾段失配） | p99 ≤0.35（配合 D4 切段） |
| `task_texts_informative` | WARN：只有品牌名 | 任务文本含品牌 + 臂别/货位（如 "pick coke, right, middle-lane-2"） |
| `start_pose_spread` | WARN：dim10 std 0.33 | 目标 ≤0.25，或按起始位姿分层采样 |
2. 标注：跑 offline_annot/annotate.py --camera front 生成目标框（约 18 fps，200 条 ≈ 1.5 h）；
   再用 build_sidecar_remote.py 生成 target sidecar（含品牌、bbox、可见性）。
3. 若走坐标通道（env_state）：把 sidecar 的 bbox 归一化 + conf/margin 写成 observation.environment_state 列，
   重算 stats；这条路线的前提是先证明 state token 能被学起来（当前 1012-color 上 state 通道失效）。
4. 数据集划分**按场景分层**，不要按连续 episode：同位置/同品牌对/同光照要跨 train、val、test 分布；
   建议 train 140 / val 30 / test 30。
5. 用新数据重算 normalization stats，**不要**沿用旧 stats。

## 7. 训练与验收

### 7.1 训练配置（沿用已验证的）
- ACT 52M：chunk_size 50、n_action_steps 10–25、batch 16、lr 1e-5、30k steps、use_vae、kl_weight 10。
- **默认先训 base（无增强）**：部署路线是「检测→选目标→擦除其余→ACT」，擦除已把干扰从 +20.1% 压到 +1.0%；
  再加 front 增强反而在闭环里变差（M1 0.2395 / M3 0.2289 vs base 0.1997）。只有要做 off-lane 跟随
  或腕部尺度兜底时才加：`JCR-MMR-002_AUG=relocate,mark`（位置跟随 0.73）或 `wzoom`（腕部 1.3× 惩罚 70.5%→7.9%）。
- 每 5k 存 checkpoint；用 val 选择，不要用过拟合的 30k 默认。

### 7.2 真机验收协议（60 次）
- 4 品牌 × 双臂 × 8 次 = 64 次，随机顺序；指令随机（不要提前摆好目标）。
- 每次记录：指令、臂、检测品牌、选中框 IoU（人工看）、是否抓对品牌、是否抓稳、耗时、失败原因。
- 成功定义：**品牌正确 + 抓稳抬起 ≥5 cm**；品牌正确率 = 品牌正确次数/总次数。
- 判据：品牌正确率 ≥90% 且抓取成功率 ≥80% → 达标；<70% → 先查夹爪/伺服，再谈模型。
- 分层看：单瓶 vs 多瓶、同品牌对、目标在新位置 vs 旧位置。

## 8. 与当前离线结论的衔接

- **部署先用「检测→lane 选目标→擦除干扰→ACT」**（零训练改动，离线端到端 +0.9%，同品牌 +1.0%）；
  marker 模型（M2/M4/M5）若离线判据达标，再切 marker 或 mark+erase。
- 新数据的第一优先级是 **D1 位置随机 + D3 同品牌对**，这两项决定 90% 品牌正确率能否站住；
  数量（D5）排第二，因为现有 63 条已经出现 5K 步饱和。
- 如果部署工位不允许改布局（固定 4 货位），D1 可降级，但 D2/D3 仍然必须补。

## 9. 风险与 stop 条件

| 风险 | 表现 | 处理 |
|---|---|---|
| 采集工位不是部署工位 | 离线指标好看、真机偏移 | 换工位/相机前不采 |
| 遥操作速度与现网不一致 | 动作幅度/时序失真 | 先采 5 条做离线回放比对 |
| 目标被手臂遮挡严重 | 标注覆盖低、训练看不到目标 | 调整起始位或补 wrist 视角 |
| 同品牌对过于接近（<70 px） | lane 先验失效、无法离线区分 | 间距 ≥120 px，贴标签时记录 |
| 200 条采不完 | 时间不够 | 先做 A+B（128 条）即可重训；C 专项随后 |

## 10. 采完先体检：`jcr-mmr-002_data_check.py`（2026-11-01 新增）

新数据转档成 LeRobot 格式后、**在开训之前**先跑体检（秒级、只读 meta，不占 GPU）：

```bash
python jcr-mmr-002_data_check.py --root /path/new200 \
    --ref /home/<site-user>/Convert_to_LerobotDataset/owner-teleop_pipeline/1012-color --decode
```

- 期望：`DATA_CHECK: PASS`（WARN 允许，通常是额外 `source.*` 字段，ACT 会忽略）；**FAIL 不要开训**。
- 重点看三项：① 三路相机 shape 必须完全一致（不一致 ACT 直接报错）；② `observation.state`/`action` 为 16 维、夹爪 2 维；③ stats 里有 mean/std（缺了归一化会直通，训练会静默变差）。
- `--decode` 会真解码首/中/末帧，能抓出全黑帧/坏视频；`--ref` 与现有 1012-color 逐字段比对，抓出 fps/特征名/shape 漂移。
- 1012-color 基线实测：PASS 11 / WARN 1 / FAIL 0，`--decode` 三帧 PASS，`--ref` 自比对 schema 完全一致；负例（fps30、wrist_left 480×800、state 14 维、无 stats）能正确报 FAIL。
- 若 FAIL 指向相机分辨率不同：统一在采集脚本里改成 480×640（与训练一致），不要靠部署时 rescale（腕部尺度是最高风险项）。
