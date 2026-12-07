# 按语言指令抓对目标：试验方案与结果（ACT + 检测器）

- 文档：JCR-MMR-002-Agent/jcr-mmr-002_agent/docs/20261031_final_solution.md
- 版本：v0.99（离线 + 仿真结论定稿；M6 val8 复核与 M9 已回填，M7 否掉；**5090 于 10:20 被同事关机，M10 作废，改在 2080Ti 重训 base/M6/M12，见 §14**；真机验证待周一）
- 目标（用户 <user>）：用检测器提供语义与定位，驱动小模型（优先 ACT）在真机上按语言指令抓对目标。
- 验收：正确品牌 ≥ 90%，抓取成功 ≥ 80%（真机 60 次）。
- 约束：周末用户不在公司，只能做离线与仿真；5090（双卡，GPU1 被 strata 占）10:20 被同事关机 → 算力改由 **2080Ti（单卡 11 GB）** 接管，训练 batch 16→8、约 2.8 h/模型。

## 0. 一页结论

| 需求 | 现状 | 证据 |
|---|---|---|
| 按指令选对品牌 | 离线满足（95.2%） | test8 47 场景 × 4 品牌 188 次：品牌在场选对 119/125，请求品牌不在场 63/63 正确拒绝，选错品牌 0 次 |
| 检测器识别品牌 | 满足（99.8%） | 25,844 帧全量标注口径 99.83%；贴入瓶召回/品牌 540/540 |
| 单瓶场景决策（仿真） | 满足（90.2%/90.4%） | 影子回放 test8 175/194、val8 179/198 给出 grasp 决策（**决策占比，非抓取成功率**） |
| 真机抓取成功 | 未测 | 需周一接口核对 + shadow + 安全闭环，见 §11 |
| 目标在非训练货位 | **部分满足（M6 增强）** | base 只跟随 6–26% 位移；M6（relocate 增强）跟随 **0.56–0.73**（带绿框 0.73），且训练货位上多 2.3–11% 闭环误差（test8 0.2043 vs 0.1997、val8 0.2134 vs 0.1917）；单步仍欠冲约 30%，需闭环重规划 |
| 坐标 token 直接给 ACT | **不满足（已否掉）** | M7（6 维 env_state）：保持图像只改坐标 ±80 px，预测差 1e-5、增益 0.000；离线动作 0.09747 仅比 base 好 2%、比 M6 差 9% → 位置泛化只能走图像通道或视觉伺服 |
| 夹爪闭合时机 | 已校准（部署规则） | 旧口径 0.5 单帧系统性偏早 6–8 帧；改为 **>0.6 连续 2 帧**后 test8/val8 MAE 11.99→9.78 / 13.32→10.89 帧、偏差≈0、±5 帧命中率 0.22→0.38 / 0.23→0.35 |

一句话：**把“抓哪一瓶”从策略里拿出来，交给检测器 + 指令解析 + 货位先验选择，再用擦除把画面还原成训练分布，ACT 只负责“怎么抓”。这条链路在离线与闭环仿真上已达标，剩下的是真机接口与场景对齐。**

## 1. 问题与根因

- 原始做法：用 1012-color（63 条，单瓶单任务）训练 lingbot-vla-v2，能抓但按指令抓错品牌（指令可乐却抓雪碧）。
- 数据真因（已逐帧核验）：每个 episode 画面中层货架**恰好只有 1 个待抓瓶**，品牌只在 task 文本里；策略只需“抓眼前那个”，**学不到按指令选瓶**。
- 因此 ACT/小模型无论多大，只要训练数据没有“多瓶 + 指令区分”，就无法在部署时按语言选目标。必须在策略外补一条“语义 → 定位 → 选择”的前端。
- 另一个反直觉事实：ACT 在 1012-color 上**几乎不用 observation.state**（state 扰动 ±0.5σ 只改变 0.01–0.29% 输出，图像置零改变 31–41%），是纯视觉策略；且相机消融显示**腕部相机贡献约 80%**（双腕置零 +245.5%，front 置零仅 +20.5%）。这决定了：
  - 坐标类信息拼进 state 对 ACT 基本无效（与 MLP 的 target-shuffle +0.0% 一致）；
  - 前端干预必须作用在**图像**上（擦除/标记），且腕部视角一致性比 front 更关键。

## 2. 方案架构

    指令文本（中文/英文）
      → jcr-mmr-002_instruction.resolve_brand：闭集别名 + 否定词 + 动作词 → 目标品牌
      → YOLO-World（yolov8m-worldv2, imgsz 1280, conf 0.2）+ DINOv2 refs 品牌分类
      → 中层带过滤（y 90–400 / 宽≥20 / 高≥40）+ 同类去重（IoU>0.5）
      → select_target：品牌匹配 + 货位先验 lane（右 428/545 px，左 180/292 px）+ 稳定性
      → TargetTracker：首帧锚定，后续最近邻续跟踪（≤80 px），遮挡保留旧框（≤5 帧）
      → 图像编辑：erase（默认，擦除未选中瓶）/ mark（绿框，M1/M2 已否决）
      → ACT（chunk 50，执行前 K=10，2.5 Hz 重规划）
      → 夹爪闭合 +5 帧 → 腕部品牌复核（verify_grasp）
      → 成功 / ask_user / 停车

- 策略 checkpoint：**默认 ~/jcr-mmr-002/runs/act_train47/checkpoints/030000（base，无增强；47 条训练、8 条 test、8 条 val）**；
  若目标不能保证在训练货位，改用 **~/jcr-mmr-002/runs/act_m6_reloc/checkpoints/030000（M6，relocate+mark）** + 在选中目标上画绿框（code 已支持 `--mode mark` / `mark+erase`），训练货位代价 +2–11%（双集）。
- Agent 契约沿用 jcr-mmr-002_agent/docs/agent_layer_design.md 的 7 工具与 target_spec；策略名 act_erase；动作通道 /jcr-mmr-002/execution/timed_chunk/submit。
- 机器人侧循环模板见 jcr-mmr-002_robot_adapter_template.py（含 DatasetIO 回放自检）与 deploy checklist §3.2。

## 3. 数据与资产

| 资产 | 位置（5090） | 说明 |
|---|---|---|
| 1012-color | ~/jcr-mmr-002/data/1012-color | 63 eps / 38,067 帧 / 25 fps；state 16、action 16、3 路 480×640 视频 |
| 1012-train47 | ~/jcr-mmr-002/data/1012-train47 | 47 eps / 28,459 帧；episode_index 重编号 0..46（**risky**） |
| 全量 front 标注 | ~/jcr-mmr-002/aug/annot_front_full.jsonl | 38,067 行，2080Ti 34 分钟跑完 |
| 目标 sidecar | ~/jcr-mmr-002/aug/target_sidecar{,_train47}.jsonl | 25,844 帧目标可见（coverage 0.679），品牌取 task 文本 |
| 干扰瓶 crop | ~/jcr-mmr-002/aug/crops.npz | 48 张，4 品牌各 12 |
| env 数据集变体 | ~/jcr-mmr-002/data/1012-env{47} | 加 observation.environment_state[6]；供 M7 |
| 货位先验 | 4 簇 cx ≈ 180 / 292 / 428 / 545 px | 每臂 2 档；目标只能落在其中 |

数据缺口（补数据计划见 20261031_data_collection_plan.md）：多瓶同框、随机货位、同品牌双瓶、部署工位与腕部尺度对齐、放回段标签。

## 4. 检测/语义段结果（离线，真实检测器在环）

| 项目 | 结果 |
|---|---|
| 品牌分类（25,844 帧，与 sidecar 同框比对） | 99.83%（coke 99.68 / fanta 100 / glass 99.81 / sprite 99.86） |
| 部署代码路径（BGR 修正后） | 19/19 品牌正确且 IoU>0.5（多数 0.99+） |
| 合成多瓶（48 个贴入瓶） | 召回 48/48、品牌 48/48、选目标 16/16 |
| 端到端（test8 180 帧 / 540 贴入瓶） | 贴入瓶检出 540/540、品牌 540/540、按指令选中真目标 179/180（唯一失败为同品牌邻近框） |
| 指令选择性（47 场景 × 4 品牌） | 在场 119/125 = 95.2%，不在场拒绝 63/63 = 100%，选错品牌 0 |
| 同品牌双瓶消歧（92 帧） | conf 规则 22.8% → lane 规则 **97.8%**（选 max conf 比随机还差） |
| 相邻瓶遮挡 | 重叠 0/0.2/0.35/0.5 → 选中率 95.7 / 91.5 / 68.1 / 23.4%；失败方向是 no_target 安全停，不是抓错 |
| 目标跟踪（392 帧） | 逐帧重选可用率 67.6% → tracker **91.3%**（ok 268 + occluded 90），品牌翻转 1/392 |

结论：**品牌识别与“按指令选瓶”不是瓶颈**；瓶颈是遮挡/漏检（tracker 缓解）与非训练货位（§5.3）。

## 5. 动作段结果（ACT）

### 5.1 离线动作精度（test8，活动臂 pooled RMSE，真实活动臂口径）

| 条件 | base (act_train47@030000) | 说明 |
|---|---|---|
| clean | 0.10084 | 基准 |
| 贴 2 异品牌干扰瓶 | 0.12110（+20.1%） | 干扰确实推偏动作 |
| 干扰 + 绿框（未训练 marker） | 0.12491（+23.9%） | OOD 噪声，最差 |
| 干扰 + 绿框标错瓶 | 0.11958（+18.6%） | 模型完全无视绿框（marked_follow 285 px） |
| 干扰 + 擦除 | **0.10186（+1.0%）** | 零训练改动可部署 |
| 同品牌第二瓶 | 0.10329（+2.4%） | 风险在选择不在动作 |
| 同品牌 + 擦除 | — | 通过 lane 选择后 +1.0% |

### 5.2 相机消融

| 条件 | active RMSE | 变化 |
|---|---|---|
| direct | 0.09992 | — |
| front 置零 | 0.12036 | +20.5% |
| 双腕置零 | 0.34521 | +245.5% |
| 全置零 | 0.43252 | +332.9% |

### 5.3 位置泛化（最关键短板）

- 擦掉目标、把目标 crop 贴到 cx+shift，用动作回归估计预测指向：shift ±20/±40/±80 px 的 sign_follow 0.74/0.78/0.88（右移），增益仅 0.06–0.26；左移 sign_follow 0.47–0.57、增益 ≈0，左臂部分集反向。
- 结论：base **像“记住的轨迹”，不是朝瓶子移动的控制器**。部署必须把瓶子放在该臂训练货位 ±40 px 内；否则需视觉伺服（jcr-mmr-002_lane_servo.py）或补数据。
- **M6（relocate 增强）把这件事买回来一半**：同一探针下 base 平均增益 0.163，M6 带绿框 **0.730**（±20/±40/±80 分别 0.69–0.79），不带框 0.563；左右对称。代价是 front 通道变敏感（不擦干扰 +32.4% vs base +20.1%），但训练货位闭环只差 2.3%（test8）/ 11.3%（val8）。⇒ off-lane 用 M6 + 画框，训练货位用 base（或统一用 M6）。
- 图像规范化 + 动作平移（canon_shift）已尝试并失败：腕部相机保留真实位置信息，补正重复计数（0.0991 → 0.2319）。
- **坐标 token 路线已被数据否掉（M7）**：把检测框写成 6 维 `observation.environment_state` 重训一版（47 条，30k 步），离线动作 0.09747（比 base 好 2%，比 M6 差 9%）；关键探针里**只改 env 坐标**时预测差 1e-5、位移增益 0.000 —— 与 state 通道一样被稀释掉。因此位置泛化只能走图像通道（relocate 增强 / marker）或视觉伺服，不能指望坐标 token。
- **闭环起点更弱**（§4.22 探索性探针，只改 front）：episode 起始（手臂在 home）M6 的位移响应只有 **0.27–0.54**（中段 0.69–0.79），base 仍为 −0.03–0.15；而且该探针里腕部图仍是数据集原图（瓶子在原货位），系统性低估 M6。⇒ **off-lane 能力只能由真机判定，离线不追加定量结论**；真机上建议先 lane servo 粗定位再交 M6。
- **路由确实可达了（修在选择门）**：刚接路由时 `decide()` 还在选择阶段把 lane 外目标判成 `ask_user`，off-lane 分支永远走不到（2080Ti 合成场景实测 `IMAGE_CHECK NO_ACTION`）。现在 `decide(..., allow_offlane=)` 只在引擎加载了 `--offlane_ckpt` 时放行「离最近训练货位 ≤ 160 px」的目标（`decision=grasp, reason=off_lane`），更大距离仍交给 Agent ask_user；同一场景复测得到 `policy=offlane / lane_ok=False / align err_px=-128.4 / delta 已限幅 0.1 rad / actions (50,16)`。**这是 off-lane 预案能落地的前提**，周一自检命令见 checklist §12。
- **路由已落到引擎里**（2026-10-31 补）：`PickEngine(offlane_ckpt=...)` 每帧按 lane 距离自动选模型——on-lane 用 on-lane 默认权重（2026-11-01 08:3x 起为 M14；`--ckpt ckpt/base` 后备）+ erase，off-lane 用 relocate 模型（M6/M13）+ 画绿框，并在返回里附带 `align`（`jcr-mmr-002_lane_servo.plan_step` 的粗定位建议）供 Agent 决定是否先伺服；`jcr-mmr-002_decide.policy_for()` 三分支单测通过（`test_offlane_routing.py` → ALL_OK）。机器相关路径改为环境变量（`JCR-MMR-002_CKPT/JCR-MMR-002_YOLO/JCR-MMR-002_REFS/JCR-MMR-002_REFS_NEG/JCR-MMR-002_ROOT/JCR-MMR-002_LEROBOT_SRC/JCR-MMR-002_OFFLANE_CKPT`），4090/AGX 上换机不改代码。

### 5.4 腕部尺度（最高优先级部署风险）

| 腕部缩放 | 未修正 | TTA(1.0,1.1,1.2) |
|---|---|---|
| 1.1× | +14.9% | +8.4% |
| 1.2× | +41.7% | +24.2% |
| 1.3× | +70.5% | +45.1% |
| 1.0×（clean） | 0 | +2.6% |

- 判据：夹爪闭合 ±10 帧内活动臂腕部目标瓶宽度 ≈120 px（右 120.3 / 左 120.5），jcr-mmr-002_calib_check.py 现场核对。
- **M9（wzoom 训练）把 1.3× 惩罚从 +70.5% 压到 +7.9%**（1.2× 从 +41.7% 到 +6.9%），且离线动作 0.08959（比 base 好 10%）——
  但闭环代理里 M9 比 base 差 ~28%（0.2566 vs 0.1997；排除夹爪维后 0.2472 vs 0.1900，终态相同 0.1684 vs 0.1670）→
  **只作「calib WARN/FAIL 时」的救援模型，不作默认**；正常情况用 M14+erase（on-lane 默认，见 §8 部署矩阵）。
- TTA 仅作“标定 WARN/FAIL 时的推理端兜底”，PASS 时不开；M9 > TTA（TTA 在 1.3× 仍 +45%、clean 还 +2.6%）。
- **位姿无关的安装尺度自检（2026-11-01 10:2x，`jcr-mmr-002_wrist_scale_check.py`，第 24 个脚本 + `wrist_scale_ref.npz`）**：用夹爪刚性锚 + 训练集 SIFT 基准，只量相机安装尺度而不依赖瓶子/位姿；训练集内跨集 right 1.0002±0.0007、left 1.0017±0.0048，合成 1.2×/1.3× 恢复 1.2033/1.3004（≤0.8%）；真实样例 wl 1.0212、wr 1.0010 → **相机安装正常，G2 FAIL 来自瓶子距离/位姿**（样例图瓶宽比 0.416/0.627）。用法：HOME 位姿、爪张开、爪前无瓶跑一次；PASS 却 G2 FAIL 就按预抓取位姿重拍，FAIL 才物理调或 `JCR-MMR-002_WRIST_RESCALE`。详见 experiments §4.39。鲁棒性（10:4x）：±3° 倾斜、±20% 亮度、±20 px 平移、σ1.5 模糊、JPEG q95 不误判；1.05–1.3× 误差 ≤2.4%；1.5× 一律 UNKNOWN。

**2080Ti 重训后的开环实测（eval_ood_wrist，test8 stride100，direct 为基准）**：

| 模型 | direct（活动臂 RMSE） | 1.2× | 1.3× | 1.5× | 1.2×+fix | 1.3×+fix |
|---|---|---|---|---|---|---|
| base-2080Ti | 0.1038 | +30.9% | +53.2% | +95.5% | +19.7% | +26.6% |
| M14（no-mark） | 0.0899 | +52.5% | +85.1% | +125.2% | +41.6% | +51.4% |
| M13（wzoom） | 0.10085 | — | +7.7% | +39.4% | — | +3.0% |
| M12（只 wzoom） | 0.09575 | — | +9.5% | 未测 | — | +8.5% |

- 开环口径上 **fix 只能把 base 的 1.3× 惩罚从 +53% 压到 +27%（减半，不是消除）**，M14 更差（+85%→+51%）；M13/M12 因为训练过 wzoom 本来就稳（+7.7%/+9.5%）→ 开环上救援权重优于 rescale。注意 fix 口径是「zoom 后再 fix」的**双重重采样**（偏悲观），真机只做一次下采样应更接近 direct。

**闭环证据（sim_wrist_zoom.py，test8、K=10、zoom 1.3、base+擦除）**：

| 配置 | rmse_step_active | 读法 |
|---|---|---|
| base direct | 0.2310 | 基准 |
| base zoom1.3 | 0.2617（+13.3%） | 尺度失配的闭环代价 |
| base zoom1.3 + fix | **0.2390（比 direct 只 +3.5%）** | **恢复约 73% 的损伤** |
| M13 direct | 0.2339 | 对照 |
| M13 zoom1.3 | 0.2229（还略好） | M13 本身对 1.3× 不敏感 |
| M13 zoom1.3 + fix | 0.2420（反而变差） | **M13 不要叠加 rescale**（对重采样/模糊敏感，blur1.2 已 +13%） |
| M6+mark zoom1.3 | 0.2856 | 该机未测 M6 direct；5090 的 0.2079 不可横比 |

- 结论：**引擎侧 rescale 只是「已知尺度、物理调不动」的第二选择，不是默认**；闭环只恢复约 7 成，开环 base 1.3× 仍留 +27%，1.5× 任何补救都不够。
- 救援顺序：**物理对齐（0.9–1.1）> 救援权重 M13（稳，但 clean 场景略差）> 运行时 rescale（就地、不换权重，只恢复约 7 成）**；M13 与 rescale **不要同时用**。
- 落地开关：`JCR-MMR-002_WRIST_RESCALE=<calib 打印的 engine fix option>`（gate / planb smoke / 各脚本都认）；calib `--rescale` 会把校正后的 verdict 与 `mitigation_effective` 写进 JSON，gate 在「校正后 PASS」时记 `G2 PASS (calib FAIL→WARN mitigation)`、在「校正后 WARN」时走普通 WARN 分支。

### 5.5 夹爪闭合时机（部署规则，已校准）

- 旧口径「预测夹爪 > 0.5 即闭合」**系统性偏早 6–8 帧（0.26–0.34 s）**；实测 test8/val8 两个 split 一致。
- 部署规则改为 **`pred_gripper > 0.6` 连续 2 帧才闭合**（= 阈值 0.6 + 2 帧消抖）：
  MAE 11.99→9.78 / 13.32→10.89 帧，偏差 −8.4→−1.4 / −6.4→+0.3 帧，**±5 帧命中率 0.22→0.38 / 0.23→0.35**。
- 仍是 ~0.4 s 误差 → 接近段留 0.5 s 余量；这是纯后处理，不改模型。
- **闭环交叉验证（§4.25）**：闭环代理里 base 平均比 GT 早 13.1 帧（0.52 s）合爪、M6 早 16.6 帧（最差 46 帧），方向与离线一致且量级更大；
  → 部署必须走 0.6+2 帧规则，off-lane 用 M6 时更要叠加；按品牌差异大（glass −5.8 / sprite −18.0 帧），验收要分品牌统计。

## 6. ACT+MLP 融合与 MLP 对照

- MLP（目标条件 FiLM，H=50）test8 活动臂口径 0.09823（−36.4% vs persistence）；ACT base 0.09947（−35.6%）——两者打平；离线融合 0.08072（−47.7%）但**闭环融合全部更差**（w=0.3 → 0.2259、0.5 → 0.2510、0.7 → 0.2851，ACT 单独 0.1997），原因是闭环运行点漂移使 MLP 的 3 帧 state 历史 + 冻结 spec 变 OOD。
- 结论：**融合不作为候选**，ACT 单独仍是唯一候选。

## 7. 训练实验矩阵

| 模型 | 增强 | 离线 clean | 闭环 erase | 结论 |
|---|---|---|---|---|
| base（5090, batch16） | 无 | 0.10084 | **0.1997 / val8 0.1917** | 部署首选 |
| base（2080Ti 重训, batch8） | 无 | 0.10997（eval_act 0.10688，−30.8%） | **0.2310**（K10·2 干扰，本机补跑；5090 版 0.1997） | 5090 关机后的**周一实际权重**：绝对差 ~9%，擦除 +1.7%、marker 无效、marked_follow wrong 283.8 均复现 |
| M1 | mark,jitter | 0.07410 | 0.2424 | 干扰鲁棒但闭环更差，marker 未学会跟框 |
| M2 | mark,distract,jitter | 0.07887 | 0.2117 | 接近 base，仍不如 base+erase |
| M3 | distract,jitter | 0.07665 | 0.2289 / val8 0.2111 | 离线 clean 最优、闭环最差 |
| M6 | relocate,mark,jitter,photo | 0.09057（离线动作 0.08928，−42.2%） | erase 0.2079 / **mark+erase 0.2043** | **位置跟随 0.73（带框）/0.56（不带）**；货位代价 test8 +2.3% / val8 +11.3% → off-lane 候选 |
| M6（2080Ti 重训） | 同 M6（relocate,mark,jitter,photo；batch8、JCR-MMR-002_ARM_SPLIT=32） | 0.09157（eval_act 0.09043，−41.4% / base2080 −15.4%） | 未重跑（GPU 被 M12 排队；离线排序与 5090 一致） | 2080Ti 上 relocate 增益 **0.63–0.78**（mark）/ 0.32–0.68（nomark），与 5090 的 0.73/0.56 同档；干扰成本基本消除（distract +7.0% vs base2080 +21.7%）；**唯一红灯：distract_erase 1.274×clean（base2080 1.017）** → 擦除+relocate 模型在单帧协议下互相干扰，闭环需重测 |
| M7 | env_state token（1012-env47，6 维 `observation.environment_state`） | 0.09811（eval_act 0.09747，−36.9%） | distract +23.7%、mark +11.4% | **坐标 token 在真数据上同样被忽略**：只改 env 的预测差 1e-5、增益 0.000；图像通道增益 0.17–0.34（< M6 0.73）→ 不采用 |
| M9 | mark,jitter,distract,wzoom | 0.08877（离线动作 0.08959，−42.0%） | erase 0.2566 / val8 0.2380 | **腕部尺度鲁棒：1.3× 惩罚 +7.9%（base +70.5%）**，但闭环 +28%（瞬态差、终态同）→ 仅作腕部不匹配的救援模型 |
| M10 | relocate+mark+jitter+distract+dscale+wzoom | — | — | **5090 关机，训练在 11,157/30,000 作废**；组合增强改由 M12（只 wzoom）+M6 分工验证 |
| M12 | wzoom（只做腕部缩放） | 0.10577（eval_act 0.10377，−32.8% vs persistence / 只比 base2080 好 2.9%） | **0.2576（K10·2 干扰）** | **否掉**：离线 clean 只比 base2080 好 3.8%（远不如 M6 的 16.1%），distract 成本只从 +21.8% 降到 +14.7%，`compose` 恶化到 clean 的 1.99×（历史最差）、同品牌画框 +21.6%，闭环 0.2576 比 base+erase 0.1997 差 29%（≈M9 的 0.2566）→ 单独 wzoom 既救不了腕部以外的任何维度，还伤多目标组合；唯一长处是腕部 1.3× 惩罚 +9.5%（base +70.5%，M9 +7.9%），只能当腕部失配救援模型 |
| M13 | relocate+mark+jitter+distract+dscale+wzoom（M10 替代） | 0.10357（eval_act 0.10143，−34.3% vs persistence / 比 base2080 好 5.1%、比 M6 差 12%） | **erase 0.2339 / mark+erase 0.2290** | **第一个绿框部分生效的模型**：正确框 −7.5%、错误框 +29~54%，distract ×clean 0.996（全员最好），relocate 0.741≈M6；但 clean 比 M6 差 13%、闭环比 base 差 17% → 不做 on-lane、不替换 off-lane 的 M6；腕部 1.3× +7.7% 为全员最好（1.5× +39.4% 差于 M12） |
| M14 | **relocate 但不画 mark**（relocate,jitter,photo） | **0.09030（k25 0.08110；eval_act 0.08985，−41.8% vs persistence / 比 base2080 好 15.9%，全链最好）** | **erase 0.1866（全模型最低；final 0.1716、sel 1.000、79.8 ms）** | **mark 消融分水岭**：去掉 mark 后 clean / eval_act / 闭环三线全最好，但 distract 1.249×、same 1.271× 回升（M6 1.070/1.039）→ M6 的干扰鲁棒性主要来自 mark；relocate 不带框 gain **0.696**（带框 0.652）→ **绿框不是 off-lane 必需**；预注册判据 distract>1.10 → **PARTIAL，off-lane 维持 M6+mark；on-lane 经 08:3x 三档闭环改判升为默认 `ckpt/candidate_m14`（前 20 次抓取 <70% 回退 `ckpt/base` 并重开 pilot）** |

（M4/M5/queue6 已 kill：marker 路线被 M1/M2 否掉。）

## 8. 部署栈闭环仿真

协议：虚拟关节 q 初始为 ep 第 0 帧 state；每 replan 用当前 q 检索最近邻数据集帧取图像、贴 2 个异品牌干扰瓶、真实检测器在环、按策略擦除、ACT 预测、取前 K=10 个动作 α=0.35 执行。test8 全 8 集：

| 配置 | rmse_step_active | 选中率 | 平均擦除 | 时延 |
|---|---|---|---|---|
| base + 不擦 | 0.2108 | 1.000 | 0 | 100 ms |
| base + 只画框 | 0.2173 | 1.000 | 0 | 100 ms |
| **base + 擦除** | **0.1997**（val8 0.1917） | 1.000 | 1.52 | 106 ms |
| base + 框+擦 | 0.2086 | 1.000 | 1.52 | 105 ms |
| M1 + 擦 | 0.2424 | 1.000 | 1.50 | 105 ms |
| M2 + 擦 | 0.2117（val8 0.1978） | 1.000 | 1.53 | 104 ms |
| M3 + 擦 | 0.2289（val8 0.2111） | 0.997 | 1.53 | 69 ms |
| M6 + 擦 | 0.2079（val8 0.2031） | 1.000 | 1.51 | 111 ms |
| M6 + 框+擦 | 0.2043（val8 0.2134） | 0.997–1.000 | 1.51 | 110 ms |
| M12（wzoom）+ 擦 | 0.2576 | 1.000 | 1.51 | 79 ms |
| base（2080Ti 重训）+ 擦 | 0.2310 | 1.000 | 1.52 | 171 ms（与 M14 训练共卡，偏高） |
| M13（combo）+ 擦 | 0.2339 | 1.000 | 1.51 | 79 ms |
| M13（combo）+ 框+擦 | 0.2290 | 1.000 | 1.51 | 80 ms |
| **M14（no-mark）+ 擦** | **0.1866**（final 0.1716） | 1.000 | 1.51 | 80 ms |

- **同机（2080Ti）排序：M14 0.1866 < base 0.2310 < M13 0.2339（+1.3%）< M12 0.2576（+11.5%）**。M14 最低但**未过完整 gate、单帧干扰成本更高（1.249× vs base 1.218×）**，当时 on-lane 默认仍是 **base+擦**、M14 作包内候选。**2026-11-01 08:3x 改判**：补跑同机三档干扰闭环（test8 K=10，干扰 0/1/2 瓶）base **0.2301/0.2321/0.2310**、M14 **0.1975/0.1971/0.1866**（三档全胜 14–19%，sel_rate 1.00；M14 在 d2 + K15 为 0.1889，仍取 K=10）→ **on-lane 默认改为 M14（`ckpt/candidate_m14`），base 降为后备**。5090 版 0.1997 与 2080Ti 版不可逐位横比。
- 选择段 7 组 × 8 集约 3,300 次 replan：sel_rate 1.000、sel_bad 0。
- M6（relocate 增强）两个集都只比 base 差 4–11%：test8 擦除 +4.1%、val8 +6.0%；这是「守住训练货位」的代价，换 off-lane 跟随 0.56–0.73（§5.3）。
- K 扫描：K=5 0.2070 / K=10 0.1997 / K=25 0.2070 → 部署取 K=10–15。
- 干扰瓶数 D：擦除后 D=0/1/2/4 → 0.2026/0.2005/0.1997/0.1970（不敏感）；不擦除 D=2/D=4 → +5.3%/+9.5%。
- **M12（只 wzoom）闭环 0.2576，比 base+erase 差 29%**，与 5090 上的 M9（0.2566）同档：把腕部缩放增强单独拿出来训练并不能救闭环，反而伤——和 M9 一样属「第三类增强陷阱」（离线 clean 与 base 持平或略好，闭环重规划显著变差）。→ 腕部尺度只能靠现场标定/物理对齐解决，模型侧不做增强。
- **2080Ti 重训的 M6 未跑闭环**（GPU 从 16:48 起被 M12 占用，单卡串行）：离线单帧上 2080Ti 版 M6 的 erase 条件反而变差
  （distract_erase 0.11665 / clean 0.09157 = 1.274，5090 版 1.149、base2080 1.017），而 distract 条件显著改善（+7.0% vs +21.7%）。
  两者方向不一致，说明「relocate 训练后擦除干扰」可能有交互（relocate 让 front 通道变敏感，擦掉物体本身又改变画面统计）。
  → 部署取舍不变：**训练货位用 base+erase；off-lane 才切 M6+mark**；M6 的闭环结论仍以 5090 数字为准（+2.3~4%）。

**M14 预注册判据（10-31 23:30 写死，避免结果出来后事后解释）**：M14 = relocate+jitter+photo、**不画绿框**，唯一目的是回答「off-lane 到底需不需要框」。
- **通过（改默认）**：`eval_reloc_m14_nomark` 平均增益 ≥0.60（M6 nomark 为 0.511、0.32–0.68）、`eval_mark_m14` clean ≤ base2080×1.05、distract ≤1.10×、`sim_m14_erase` ≤0.24
  → off-lane 改用 M14 + `offlane_mode="erase"`（不再画框，管线更简单；M6 仅留作带框对照）。
- **部分（保留现状）**：nomark 增益 0.40–0.60 或 clean 1.05–1.15× → 继续用 M6+mark。
- **不通过**：增益 <0.40 或 clean >1.15× 或 sim >0.24 → 只存档，不进包。
- 另测带框（`eval_reloc_m14_mark`）：若带框明显差于不带框，反向证实「框必须与 relocate 一起训」（与 M13 一致）。
**M14 判定（02:37 结果）**：gain(nomark) 0.696 PASS、clean 0.0903 = base×0.82 PASS、sim 0.1866 ≤0.24 PASS、**distract 1.249× >1.10 FAIL**、same 1.271× 也高 → **预注册判 PARTIAL：off-lane 维持 M6+mark，M14 只作备选**。带框 vs 不带框：0.652 vs 0.696 → **框不是必需，反而略差**（推翻「框必须与 relocate 一起训」的旧判读；M6 不带框 0.511 说明 M6 的 0.717 是 relocate+mark 组合效应）。

**部署矩阵（2026-11-01 02:40 定稿）**：

| 位置 | 默认权重 | 干预 | 依据 |
|---|---|---|---|
| on-lane（训练货位 ±40 px） | **candidate_m14**（包内 `ckpt/candidate_m14`，M14） | 擦除（erase） | 2026-11-01 08:3x 改判：clean 0.0903 / eval_act 0.08985 / 闭环 0.1866 全场最好；同机三档干扰闭环 0.1975/0.1971/0.1866 vs base 0.2301/0.2321/0.2310（三档全胜 14–19%）|
| on-lane 后备 | **base-2080Ti**（`ckpt/base`） | 擦除 | 旧默认（唯一完整过 gate 的历史组合，闭环 0.2310）；规则：**现场前 20 次抓取 <70% 就换回 base，换后重开 pilot 表**，不中途换权重混统计 |
| off-lane（货位外 ≤160 px） | **M6-2080Ti**（`ckpt/offlane`） | 画框+擦除（`--offlane_mode mark`） | 预注册 PARTIAL；M6 干扰/同品牌最稳（1.070/1.039） |
| 腕部尺度失配 · 第一选择 | 物理对齐 | —（不改权重） | calib 瓶宽比 0.9–1.1；这是唯一能同时便宜且稳的解法 |
| 腕部尺度失配 · 救援权重 | **M13-2080Ti**（`ckpt/rescue_m13`） | 同 on-lane | 开环 1.3× 仅 +7.7%（base 1.3× +53.2%）；闭环 1.3× 0.2339；1.5× 仍 +39%，只能救 1.2–1.3× |
| 腕部尺度失配 · 运行时 rescale | 仍是 base（或 M6） | `JCR-MMR-002_WRIST_RESCALE=<calib engine fix>` | 就地、不换权重：闭环 base 1.3× 0.2617→0.2390（恢复约 7 成），开环仍 +27%；1.5× 无效；**M13 不要叠加**（0.2229→0.2420 变差） |

- **切换链路已实测（2026-11-01 03:2x，包内权重 CPU/GPU 混合）**：候选三步（engine_image_check 单帧 → adapter `--replay-ep 6` → rehearsal）均通过：candidate_m14 replay `grasped` 26 iters + wrist setpoint_ok、rehearsal 1/1 ok；off-lane 备选 M14+erase 也能出动作（IMAGE_CHECK OK）。**2026-11-01 08:3x 因三档闭环矩阵改判：on-lane 默认 = M14（`export JCR-MMR-002_CKPT=$HOME/jcr-mmr-002agx/ckpt/candidate_m14`，包内零配置已指向它）；回退 base 用 `--ckpt ckpt/base`。**
- **M13（combo）闭环 0.2339 / 框+擦 0.2290**：比 base+erase 差 17%、比 M6+erase 差 13%，但仍好于 M12/M9（0.2576/0.2566）。
  它的主要价值不在闭环，而在「绿框通道首次部分生效」（mark 0.925×clean、错框 1.29–1.54×clean）与全员最好的干扰鲁棒性（distract 0.996×clean）。
  → 部署用 M14+erase（on-lane，08:3x 改判）/ M6+mark（off-lane），M13 作为腕部 1.3× 失配的第一救援模型候选（+7.7%）。
- **腕部尺度失配的补救顺序（2026-11-01 04:2x 定）**：物理对齐 >（二选一，不叠加）救援权重 M13 / 运行时 rescale；rescale 优点是不换权重、就地生效，缺点是只恢复约 7 成且 1.5× 无效；M13 在 1.2–1.3× 更稳，但 clean 场景比 M6 差、1.5× 仍 +39%。gate 在「校正后 PASS」时把 G2 记为 PASS+WARN（mitigation），报告必须写「工程补救、非物理对齐」。
- 局限：代理按构造不产生无界漂移、无接触物理、无相机域差、只 8+8 条；不可用它证明真机稳定性。
- **训练集内整链一致性（2026-11-01 07:1x，63 集全链回放真 adapter 路径 + 腕部复核加固）**：品牌 **63/63 = 100%**（单侧 Wilson LB 95.9%，判据 ≥61 达标）、链内抓取代理（ok 且 setpoint_ok）**61/63 = 96.8%**（LB 90.9%，判据 ≥56 达标），failures 0；只剩 ep50/ep52 fanta setpoint 超差（动作误差）。加固内容 = `wrist_verify` 选「离腕部设定点最近」的框 + 0.2 无框时 0.12 低置信回退 + adapter 默认 `--wrist-vote 5` 闭爪前多帧投票（闭爪帧单帧复核 57→60/63，189 帧 88.9%→94.2%）。这是训练集内一致性证据（不是泛化、也不是真机成功率），详见 experiments §4.34/§4.35。；09:0x 用周一默认权重 M14 复核，结果一致（品牌 63/63、抓取代理 61/63、failures 0），见 experiments §4.37。

## 9. 安全网：腕部品牌复核

| 方向 | 结果 |
|---|---|
| 正确抓取（63 集合，数据本身全对） | episode 级 OK 59/63 = 93.7%，错品牌 2（fanta↔glass），UNVERIFIED 2 |
| **错抓注入（把别的品牌的腕部图喂给复核，声明错误品牌）** | 61/63 判 WRONG_BRAND、0/63 误判 OK、2/63 UNVERIFIED → **检出即 100% 拦截** |
| 对照（声明真实品牌） | OK 58/63 = 92.1% |

部署规则：夹爪闭合后 +5 帧跑一次；match → OK；mismatch → ask_user/放下重试；UNVERIFIED → 不否决但记风险。**“错抓说成对”这一最危险方向离线未出现。**

**腕部设定点（新的空抓早期信号）**：63 条数据量出夹爪闭合瞬间目标瓶在活动腕视图里的位置很紧——右臂 (dx,dy) = (+14.7,+6.7) ± (11.3,32.2) px、左臂 (−20.7,−31.1) ± (23.3,32.6) px、瓶宽 ≈125 px。`wrist_verify()` 现在同时返回 `offset_px`/`bottle_w`/`setpoint_ok`（X ±60 / Y ±80 px；该组合在真值抓取上 **0/56 误报重试**，(60,60) 会多 3 次；2 例品牌误判的偏移全被标出），闭合时超限 → 判为「空抓/抓偏」，不搬运、回 home 重试；shadow 日志汇总 `wrist_setpoint.setpoint_ok_rate`。它的副产品是：腕视图里存在一个可用的抓取设定点，为将来做腕部视觉伺服（off-lane 兜底）提供了目标位姿。

## 10. 验收状态 vs 目标

- 正确品牌 ≥ 90%：离线 95.2%（指令选择性），且“同品牌双瓶”用 lane 先验后 97.8%；仿真闭环选中率 100%。**离线达标，真机待测。**
- 抓取成功 ≥ 80%：闭环仿真给出 grasp 决策 90.2%（test8）/ 90.4%（val8）。**必须注意口径：这是决策占比
  （返回动作块 vs hold），不是抓取成功率**；离线/仿真没有真机抓取反馈，动作 RMSE、选目标准确率、闭合时机
  都只是代理。**抓取成功率只能由周一真机试次表（60 pilot / 150 正式）判定。**
- 未达标项：目标不在训练货位（需伺服或补数据）、场景/腕部尺度与数据集不一致（需现场标定）、真机动作接口（B2/B3/B4 未核对）。

### 10.1 验收的统计口径（预注册，避免“60 次看着像达标”）

两个指标都是比率，**必须预先定样本量与判据**，否则结论只能算 anecdote。判据用单侧二项检验（H0：真实成功率 ≤ 目标；拒绝 H0 才可宣称达标，α=0.05）：

| 试验次数 n | 品牌 ≥90% 需要 k | 对应点估计 | 抓取 ≥80% 需要 k | 对应点估计 |
|---|---|---|---|---|
| 60（pilot） | 59 | 98.3% | 54 | 90.0% |
| 100 | 96 | 96.0% | 87 | 87.0% |
| **150（正式）** | **142** | **94.7%** | **129** | **86.0%** |
| 200 | 188 | 94.0% | 170 | 85.0% |

- 这些阈值等价于「单侧 95% 置信下限 ≥ 目标」，因此**比点估计严格得多**：60 次里 57 次品牌正确（95%）的下限只有 88.1%，仍不能宣称 90%。
- 检验功效（真实值 95% 时能通过的概率）：n=60 只有 0.19，n=150 是 0.66；抓取真实 85% 时 n=150 功效 0.42。→ **没通过阈值不等于没达标**，必须同时报 Wilson 区间。
- 因此采用两段式：
  1. **Day-1 pilot 60 次**（右/左 × 4 品牌交替随机）：目标是暴露失败模式与估上限；门槛=品牌点估计 ≥90%、抓取点估计 ≥80%、且无同一原因的系统性失败 >20%；不达标直接修问题，不做正式验收。
  2. **Day-2 正式 150 次**：预注册判据 品牌 ≥142/150、抓取 ≥129/150；即使差 1–2 次也如实报告区间，不用“再补几次”凑数。
- 工具：`trial_log.py new --n 150` 生成随机表；现场填 `picked_brand_ok / grasp_ok / notes`；`trial_log.py summary` 自动给 Wilson 区间、单侧判据与分品牌/分臂拆分；`trial_log.py plan` 打印上面这张阈值表。
- 分层：150 次按 8 个（臂×品牌）格子各 ~19 次，只够发现“某品牌明显差”；单格差异 >15pp 时先看失败原因，不直接判定品牌不可用。

## 11. 周一真机验证计划（dry run → shadow → 闭环）

前置（任一不过不得上电）：
0. **部署包**：AGX 开机后从 2080Ti 取 dist/ 里最新的包（以 `ls -t jcr-mmr-002agx_bundle_*.tar.gz | head -1` 为准；约 1.15 GB / 79 files、24 个脚本，含 on-lane 默认 M14（`ckpt/candidate_m14`）+ 后备 base + off-lane M6 + 腕部救援 M13 + monday gate v3（含腕部 rescale 复查 G2 语义；脚本含试次执行器 `jcr-mmr-002_trial_runner.py`、周一 wrapper `jcr-mmr-002_monday_run.sh`、数据集体检 `jcr-mmr-002_data_check.py`、验收报告 `jcr-mmr-002_accept.py`、前视几何自检 `jcr-mmr-002_front_lane_check.py`、腕部安装尺度自检 `jcr-mmr-002_wrist_scale_check.py`）+ 10 份文档（入口 `docs/20261101_final_delivery.md`）；脚本会自动找包内 ckpt/weights/refs，**零配置可跑**；最新包已做逐文件 sha 校验 + strict/allow 两种闸门演练 + 候选权重冒烟 + Plan B smoke），
   解包到 ~/jcr-mmr-002agx 并按包内 README 设 env 变量（JCR-MMR-002_CKPT/JCR-MMR-002_OFFLANE_CKPT/JCR-MMR-002_RESCUE_CKPT/JCR-MMR-002_YOLO/JCR-MMR-002_REFS/JCR-MMR-002_REFS_NEG）；不在 AGX 上重训；一条命令闸门见 §11 步骤 0；
0.5 **环境预检**：`jcr-mmr-002_preflight.py`（27 项，含 shadow log / adapter 语法）FAIL=0，覆盖 torch/CUDA、依赖 import、ckpt 三件套、YOLO 权重、refs、数据集、指令解析、decide/稳定性/路由自检；另有 `jcr-mmr-002_calib_check.py` 腕部宽度比 0.9–1.1 PASS；
    若比值 WARN/FAIL 且物理调不到 0.9–1.1，三条路（按推荐顺序，别叠加）：
    ① 物理对齐（唯一根治，缩放 0.9–1.1，调高度/俯角/镜头）；
    ② 运行时 rescale：calib 会打印 `engine fix option: --wrist_rescale 0.627 (wrist_right)`，用 `JCR-MMR-002_WRIST_RESCALE=0.627 bash jcr-mmr-002_monday_gate.sh` → gate 记 `G2 PASS (calib WARN)` 或 `G2 PASS (calib FAIL→WARN mitigation)`；效果见 §5.4（闭环 base 1.3× 0.2617→0.2390 恢复约 7 成；开环仍 +27%；1.5× 无效；**M13 不要叠加** 0.2229→0.2420）；报告写「工程补救、非物理对齐」；
    ③ 救援权重：`JCR-MMR-002_CKPT=$JCR-MMR-002_RESCUE_CKPT JCR-MMR-002_ALLOW_CALIB_FAIL=1 bash jcr-mmr-002_monday_gate.sh`（工程验证模式，记录超差）；救援权重**不能把 G2 变 PASS**（G2 只量瓶宽、不经过 ACT），只能减轻 ACT 误差（M13：1.3× +7.7%、1.5× 仍 +39%、clean 场景差约 5%）；
0.6 **契约自检**：`jcr-mmr-002_pick_engine.py --self-test` + `jcr-mmr-002_robot_adapter_template.py` 的 DatasetIO 回放自检跑通；
0.7 **软件在环 rehearsal**：`jcr-mmr-002_rehearsal.py --episodes 6,14,20,28,34,47,48,57`（数据集回放整条 loop，不碰硬件）→
    已在 2080Ti 上用 CPU 跑过：**8/8 ok（100%）、mean iters 22.5、腕部复核 8/8 OK**、单步延迟 p50 417–459 ms（CPU；GPU 应 ≈100 ms）；
    逐集产物 `act_eval_artifacts/rehearsal_cpu8/`（shadow_ep*.jsonl + rehearsal_summary.json）；这一步能把「循环代码写错」这类问题在拿机器人之前消灭；
0.8 **环境兜底（Plan B）**：若 AGX 装不上 lerobot/torch，用 `jcr-mmr-002_policy_service.py` 把策略留在 2080Ti（HTTP，AGX 只需 python3+numpy；cv2 可选，没有时客户端自动用 PNG）；
    已自测：起服务 → 数据集 ep6 走完整 HTTP 往返 → hold×2 → grasp×2、actions (50,16)（CPU 5.1 s）；
    另有不依赖数据集/机器人的 `jcr-mmr-002_engine_image_check.py`（三张现场图 + state → `IMAGE_CHECK OK`，2080Ti 实测 390 ms/帧），
    适合 AGX 开机第一天先验证环境；
    **机器人侧端到端也验过**：`jcr-mmr-002_policy_client.py`（只依赖 numpy + 标准库、cv2 可选，无 torch/lerobot）+
    `jcr-mmr-002_robot_adapter_template.py --policy-url ...` → 26 次迭代抓到、wrist_verify OK glass、offset [18.3,44.9]、
    bottle_w 119.0、setpoint_ok=True、clipped=0（全程 HTTP）；
    腕部复核走 HTTP 也验过：接近帧 `setpoint_ok=False`，夹爪闭合帧（`--wrist_frame 259`）`verdict OK glass / offset [19.7,48.2] / setpoint_ok=True`；
    AGX 侧实现 `RobotIO`（相机取图 + timed_chunk 发动作），同网段往返 <1 ms，2.5 Hz 重规划完全够；
    **03:3x 复核（2026-11-01，包内权重）**：`/health` OK；`/step` p50 81.6 ms / p95 89.3 ms（预算 400 ms/次）；off-lane HTTP `policy=offlane / align.err_px=-128.3`；
    新增 `scripts/jcr-mmr-002_planb_smoke.sh` 一条命令自检（health→ep6 回放→off-lane→汇总，实测 PASS）；G7 实测 PASS。
    修掉 3 个阻断 bug：off-lane 返回 ndarray 使 `/step` 500（已 `_jsonable()`）、`--selftest` 漏传 offlane_mode/tta_wrist、解包目录 import `offline_annot`/`ultralytics` 失败（已 `_ensure_import_paths()`）。
0.9 **off-lane 路由自检（有 M6 时做一次，不用搬瓶子）**：`jcr-mmr-002_make_offlane_probe.py` 把三张现场图里的目标瓶合成到货位之间，
    再用 `jcr-mmr-002_engine_image_check.py --offlane_ckpt $JCR-MMR-002_OFFLANE_CKPT` 跑；期望 `reason=off_lane / policy=offlane / lane_ok=False`、
    `align.err_px` 符号与位移方向一致；不给 `--offlane_ckpt` 时应退回 `ask_user/target_outside_taught_lane`。
    2080Ti 已用替身权重验过这条链路（`err_px=-128.4`、delta 已按 0.10 rad 限幅）。
1. P1–P9：先 `python jcr-mmr-002_robot_adapter_template.py --probe-io 3 --live` 做 P1–P4 只读自检（`PROBE_IO: PASS`：三相机 480×640×3 uint8 且 std>0、state16 有限、两臂夹爪可读）；再核关节顺序/符号/零位/rad 与夹爪刻度、选臂预检，空载单步回放误差 ≤0.02 rad；
2. 动作通道：/jcr-mmr-002/execution/timed_chunk/submit，chunk=10，control_hz=25；
3. 动作权：确认 RESS VLA relay 不再占权（B4）；
4. 相机：三路图来自部署位姿；腕部标定 jcr-mmr-002_calib_check.py --arm，判据宽度比 0.9–1.1 PASS；
5. 目标放该臂训练货位（右 428/545、左 180/292 px 附近 ±40）。

步骤：
0. 闸门：`cd ~/jcr-mmr-002agx/scripts && bash jcr-mmr-002_monday_gate.sh` 一条命令跑完 preflight/calib/单帧/off-lane/rehearsal/shadow 汇总（`--list` 只看命令，`--skip-gpu` 只查环境）；通过后再做下面 1–5。
   闸门已在 2080Ti 上用包内 scripts 做离线演练（2026-10-31 18:05，CPU）：G1/G3/G4/G5/G6 全通过，并据此修掉三个真机必踩的 bug——①ultralytics 只装在源码目录时自动补 PYTHONPATH；②脚本以绝对路径调用时 `offline_annot` 不在 sys.path（gate 导出 `PYTHONPATH=$ROOT:$ROOT/scripts`）；③G2 旧逻辑在 calib overall=FAIL 时仍打印 "G2 PASS"、却把汇总记成 FAIL=1 且继续跑（周一必踩），现在改为 **G2 overall=FAIL 当场停（exit 4）**并给"物理调相机"与"工程验证模式（救援权重+ALLOW）"两条路（救援不能把 G2 变 PASS）；WARN 记 WARN 继续。G2 用数据集抽帧会 FAIL 属预期：现场必须换当天相机实拍图；只做离线演练才加 `JCR-MMR-002_ALLOW_CALIB_FAIL=1`（此时 G2 记 PASS(FAIL→WARN) 继续，汇总 FAIL=0 WARN=1）。2026-10-31 23:30 实测：allow 模式 G1–G6 全过 RC=0，strict 模式 G2 FAIL exit 4。2026-11-01 凌晨在封版包上复验：gate 默认路径（IMGS=$ROOT/check_imgs、logs 写 $ROOT/logs，从 scripts/ 目录直接跑）与救援工程验证模式（JCR-MMR-002_CKPT=$JCR-MMR-002_RESCUE_CKPT + allow）均 G1–G5 PASS，strict 仍在 G2 硬停。
1. shadow 模式（只算不发）：同一帧跑 20 次，检查 select_target / tracker / erase / ACT 时延与决策；
   **必须开 `--shadow-log logs/shadow_<date>.jsonl`**（jcr-mmr-002_shadow_log.py 每次重规划记一条，跑完 `--summary` 出 grasp/abort/lane_ok/时延/目标分布）；
   判读门槛见部署清单 §3.2（grasp ≥85%、abort 0、lane_ok ≥90%、时延 p95 ≤250 ms）；
2. 单步安全闭环：每 10 步重规划、只执行首个动作、±0.05 rad 限幅、急停可用；
3. 完整 pick：近货位 → 同品牌双瓶 → 异品牌干扰 → 空抓/漏检注入；每次记录 target_spec、决策、动作、wrist verdict；
3.5 **off-lane 试点（可选，需 M6）**：引擎已自动路由（离货位 ≤160 px → `policy=offlane` + 画框 + 返回 `align`），
    把瓶子放在货位之间 ±40 / ±80 px 试 20 次；先按返回的 `align.delta` 人工判断方向，再决定是否放开自主执行。
    记录每次重规划后位置误差是否按 0.3 倍衰减（期望 3–5 次重规划收敛）；不收敛就退回「只支持训练货位」，
    再用 `jcr-mmr-002_lane_servo` 做粗定位兜底。
4. **两段式验收**（口径见 §10.1）：Day-1 pilot 60 次（右/左 × 4 品牌交替随机，trial_log.py 生成表）→ 过了再做 Day-2 正式 150 次（判据 品牌 ≥142、抓取 ≥129）；
5. 失败即停条件：E_TARGET_EXPIRED、ambiguous_lane 无消歧、单步误差超限、wrist WRONG_BRAND、任何碰撞/超程。

### 11.1 时间盒（建议，按 1 天算）

| 时段 | 做什么 | 通过闸门（不过就停在这一步修） |
|---|---|---|
| 09:00–09:40 | 取包 + 解包 + env + **`bash jcr-mmr-002_monday_gate.sh`**（G1 preflight→G2 calib→G3 单帧→G4 off-lane→G5 rehearsal→G6 shadow 汇总，首个 FAIL 停） | preflight FAIL=0；image check OK；rehearsal 8/8 ok |
| 09:40–10:30 | P1–P9 关节/夹爪/选臂核对 + 空载单步回放 | 单步误差 ≤0.02 rad、16 维顺序符号一致 |
| 10:30–11:00 | timed_chunk + 动作权 + calib_check | chunk 10 步按 25 Hz 执行、relay 不占权、腕部宽度比 0.9–1.1 |
| 11:00–11:40 | shadow（只算不发，记 JSONL） | grasp ≥85%、abort 0、时延 p95 ≤250 ms |
| 11:40–12:30 | 单步安全闭环（只执行首个动作） | 无碰撞/超程，急停可用 |
| 13:30–15:00 | 完整 pick：近货位 → 同品牌双瓶 → 异品牌干扰 | 每类连续 5 次成功 |
| 15:00–16:30 | Day-1 pilot 60 次 | 品牌 ≥90%、抓取 ≥80%、无同一原因系统性失败 >20% |
| 次日 | Day-2 正式 150 次 | 品牌 ≥142、抓取 ≥129（预注册判据） |

托盘摆放：每个试次按 trial_log 表把目标放到该臂训练货位（右 428/545、左 180/292 px 附近），干扰瓶放另一货位；
**不要为了“试试看”先把瓶子放到货位之间**——off-lane 只走 §11 步骤 3.5 的专项 20 次。

## 12. 剩余风险与数据计划

| 风险 | 缓解 |
|---|---|
| 场景不兼容（B1）：工位/相机/腕部尺度 | 现场 calib_check；>1.3× 先补 20–30 条该机位数据 |
| 动作接口不一致（B2） | 空载单步回放核对，≤0.02 rad 才继续 |
| 控制通路慢（B3） | timed_chunk 10–25 步；不走逐点 RobotPosture |
| 动作权冲突（B4） | 关 relay 或改端口 |
| 目标不在训练货位 | 摆到货位（首选）；否则 M6+画框（跟随 0.73，闭环重规划收敛）或 jcr-mmr-002_lane_servo（计划级 69/69 收敛：正确极性 3.3 步、反极性 8.1 步） |
| 相邻瓶遮挡 | 遮挡 ≤20% 可用；>35% 交 ask_user |
| 同品牌双瓶同货位 | ambiguous_lane → ask_user |
| 数据量不足（每格 7–8 条） | 补 200 条：多瓶 + 随机货位 + 同品牌对 + 腕部尺度对齐（3 天）；数据到位后一条命令跑完 validate→标注→sidecar→训练→评测（`jcr-mmr-002_onboard_dataset.py`） |
| 抓空/抓偏无早期信号 | 腕部设定点检查（§9）：夹爪闭合瞬间目标应落在腕视图 (dx,dy)=右(+15,+7)/左(−21,−31)±(60,80) px；离线 0/56 误报、2/2 品牌误判被标出；超限 → 不搬运、回 home 重试 |

## 13. 复现命令（5090 / 2080Ti）

环境：python = /home/<site-user>/miniforge3/envs/jcr-mmr-002act312/bin/python；CUDA_VISIBLE_DEVICES=0；HF_HUB_OFFLINE=1。

    # 检测段
    cd ~/jcr-mmr-002
    $PY eval_instruction_swap.py --stride 80 --distract 2
    $PY eval_ambig.py --stride 40 --scale_match 1
    $PY eval_overlap.py --episodes 6,14,20,28 --stride 60
    # 动作段
    $PY eval_mark.py --ckpt runs/act_train47/checkpoints/030000/pretrained_model --episodes test8
    $PY eval_relocate.py --mark --shifts=-80,-40,-20,0,20,40,80
    $PY eval_cam_ablation.py
    $PY eval_ood_wrist.py --tta 0 --out runs/wrist_tta_off.json
    # 闭环仿真
    $PY sim_deploy_loop.py --mode erase --K 10 --distract 2 --episodes test
    # 端到端（含检测器与 ACT）
    $PY jcr-mmr-002_target_pipeline.py --self-test --ckpt runs/act_train47/checkpoints/030000/pretrained_model --mode erase
    $PY jcr-mmr-002_robot_adapter_template.py --replay-ep 6 --instruction 拿一瓶玻璃瓶 --arm right --K 10
    # 软件在环（8 集整条 loop 回放；2080Ti CPU 实测 8/8 ok）
    $PY jcr-mmr-002_rehearsal.py --episodes 6,14,20,28,34,47,48,57 --ckpt $JCR-MMR-002_CKPT --device cpu --out-dir logs/rehearsal_cpu8
    # 策略 HTTP 服务（Plan B：AGX 只做相机/机器人 RPC；起服务后 AGX 用 PolicyClient）
    $PY jcr-mmr-002_policy_service.py --port 8770 --mode erase --K 10 --device cuda
    $PY jcr-mmr-002_policy_service.py --selftest --ep 6 --instruction 拿一瓶玻璃瓶 --arm right --device cpu

## 14. 算力变更：5090 关机 → 2080Ti 接管（2026-10-31 10:20）

- 事故：5090 被同事关机（非网络故障）；base/M6/M9 的 checkpoint 在 5090 磁盘，M10 训练在 11,157/30,000 作废；数据集、评测 JSON、脚本、文档本地都有备份，无信息损失。
- 接管：2080Ti（<site-ip>，11 GB，24 核，31 GB 内存）已跑通训练/评测/检测/部署管线：
  - 训练 batch 8、2.95 step/s（30k 步 ≈ 2.8 h），数据集完整 1012-color 本机已有；
  - 0.6.1 训练脚本没有 image_augmentation 机制 → 手动打钩子（`batch = next(dl_iter)` 之后调 `JCR-MMR-002_AUG` + `apply_aug`）；
  - eval_act / eval_mark / eval_relocate / eval_ood_wrist / sim_deploy_loop 全部验证可跑；
  - YOLO-World + DINOv2 检测在 ep6 fr0 判 glass conf 0.9（正确）；
  - jcr-mmr-002_target_pipeline.py --self-test 通过 → **检测+ACT 整套部署栈可在 2080Ti 上跑，作为周一 contingency**。
- 队列实况（10-31 23:10）：
  - **base 训练 13:02:50 完成**（2 h 51 m / 30k 步，2.92 step/s），评测 13:17:53 完成（BASE2080_EVAL_DONE）：
    离线动作 arm-only **0.10688 vs persistence 0.15442（−30.8%）**，eval_mark clean 0.10997、distract +21.7%、**erase +1.7%**、
    pairwise 擦除恢复 87.1%、marked_follow wrong 283.8 px、夹爪 close MAE 11.25 帧 → 与 5090 版**定性完全一致**，绝对差 ~9%。
  - 13:17:53 起 M6 重训（runs/act_m6_2080，relocate+mark+jitter+photo，30k），ETA ≈16:10；
    之后 queue_2080ti.sh 自动跑 eval_act / eval_mark / eval_relocate → M6_2080_EVAL_DONE；
    16:48–19:54 **M12（wzoom）** 训练+评测完成（2 h 49 m / 30k，2.97 step/s）：离线 clean 0.10577（−3.8%）、distract +14.7%、erase +3.4%、pairwise erase 1.33%、compose 1.99×（最差）、marked_follow wrong 282.1 px；腕部 1.3× 惩罚 **+9.5%**；
    闭环 erase **0.2576**（base+erase 0.1997）→ **M12 否掉**（细节见 §7/§8）。
  - 19:55:04–23:07:36 **M13（full combo）** 训练+6 评测完成（2 h 51 m / 30k，2.92 step/s）：clean 0.10357（比 base2080 好 5.1%、比 M6 差 13%）、
    distract 0.996×clean（全员最好）、**绿框首次部分生效（mark 0.925×、错框 1.29–1.54×）**、relocate 0.741≈M6、腕部 1.3× **+7.7%**（全员最好）、
    闭环 erase **0.2339** / 框+擦 0.2290（比 base 差 17%、比 M12 好 9%）→ **M13 不做默认，仅腕部救援候选**（细节见 §7/§8）。
  - 23:08:09–**02:37:47 M14**（relocate,jitter,photo，**不画 mark**）训练 3 h 11 m（2.58 step/s）+ eval_act/eval_mark/eval_relocate(带与不带 mark)/sim erase 全 rc=0：
    回答「位置跟随需不需要绿框」——**不需要**（不带框 gain 0.696、带框 0.652）；clean **0.09030**、eval_act **0.08985（−41.8%）**、闭环 **0.1866** 三项全场最好，
    但 distract 1.249×/same 1.271×（M6 1.070/1.039）→ 预注册 **PARTIAL**：off-lane 维持 M6+mark；M14 于 08:3x 升为 **on-lane 默认**（`ckpt/candidate_m14`，三档闭环矩阵 14–19% 全胜）。
  - 队列终态：base → M6 → M12 → M13 → M14 全 rc=0，2080Ti 已无队列进程（queue4 自然退出）。
  - 当前交付：部署包（base+M6(rescue)+M13(rescue)+M14(candidate)）已按上述矩阵重打并校验（见 §11 前置 0）。
- 权重来源（周一）：优先 2080Ti 重训 base（同数据同超参，batch 8 vs 16）；若 5090 能开机则拷回原 checkpoint（batch16 版，指标已全量验证）优先使用。
- 注意：batch 16→8 改变有效学习率与梯度噪声，**新数字只能与同机 base 比相对差值**，不能与 5090 版逐位横比。
- **11-01 10:50 5090 已恢复上线**（<site-ip> / <site-ip>，用户 `<site-host>`，2×RTX 5090 空闲，`/home/<site-user>/jcr-mmr-002` 的脚本/数据/队列/env 完整）；本轮仅用它做 Plan B 客户端跨主机验证（experiments §4.41 / migration §6.26），未重跑训练。周一若 2080Ti 被占或故障，可把策略服务迁到 5090。

## 15. 相关文档

- 20261031_instruction_grasp_report.md：阶段报告（结论速览 + 各段证据）
- 20261031_target_cond_act_experiments.md：全部实验细节（§4.1–§4.41，含 base/M6/M12/M13/M14 的 2080Ti 复现、腕部 rescale 闭环矩阵、三档干扰闭环矩阵与推理预算、腕部安装尺度自检与鲁棒性矩阵、Plan B 跨主机验证）
- 20261031_deploy_checklist.md：周一 dry run 清单（P1–P9、安全包络、循环模板、off-lane 预案）
- 20261031_data_collection_plan.md：补数据计划（200 条 3 天）
- 20261031_2080ti_migration.md：5090 关机后的算力迁移、0.6.1 打补丁、重训队列与权重来源
- 20261031_envtoken_dataset.md：env_state 数据集变体
- 20261031_mlp_repro.md：MLP 复现与融合实验
- 20261031_sim_closed_loop.md：闭环回放仿真方法
