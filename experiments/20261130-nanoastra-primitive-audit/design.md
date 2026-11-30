# nanoAstra 语义动作原语的表达能力审计 — MVE-0 设计

- **状态**：pre-registered，**未运行**（截至 2026-11-30）。
- **关联报告**：[nanoAstra 调研](../../reports/20261130-nanoastra-vlm-manipulation.md)
- **来源记录**：[nanoastra.md](../../references/manipulation/nanoastra.md)
- **决策对象**：是否把 nanoAstra 的语义步 schema（`progress` + `steps`，
  `move/rotate/gripper/point/home/wait`）作为 JCHENG 的标注/意图候选格式；
  不采用其模型、不复制其训练配方。

## 约束

- 只读、离线、CPU；无 ROS、DDS、设备、相机或运动；不发送任何运动命令。
- 数据前置：`own-real-piper_x-20261129-000004`（51 episodes / 25,541 frames，
  `root_sha256: sha256:262318c9…`，`jcheng-learning/configs/m2/piper-x-own-real-v1.yaml`）。
  数据在 Orin 上，需只读访问；原始数据不进入本仓库。
- 容差来源：nanoAstra `nanoastra/robotwin/env.py:106`
  `REACH_TOLERANCE = (1.5, 8.0)`（cm/deg）。这是模拟器判定"到达目标"的容差，
  不是 Piper X 的实机精度要求；报告必须分开说明。
- 本实验只测**表示能力**，不测策略质量、不测闭环成功率、不测实机行为。

## MVE-0 — 语义原语能否表示我们的示教轨迹？

1. **假设**：nanoAstra 的单臂子集（`move x|y|z <cm>`、`rotate roll|pitch|yaw <deg>`、
   `gripper <0..1>`、`point`、`home`、`wait`）能在 1.5 cm / 8° 内重建冻结数据集的
   实测末端轨迹，且所需段数不超过人工分段的 2 倍。
2. **基线**：原始实测轨迹重放（按定义误差为 0，作为下界）；固定 1 s 窗口线性
   拟合（作为段数上界）。
3. **变量**：分段规则（夹爪转换 + 速度阈值 vs 人工标注）；原语集（基础集 vs
   增加 pour/tilt 预设）；容差（1.5 cm/8° 与更严的 0.5 cm/3°）。控制：同一
   episode 集、同一坐标系、同一夹爪读数来源。
4. **环境**：离线 CPU；Python 标准库 + numpy；只读数据集；无 GPU、无 ROS。
5. **指标**：逐 episode 可表示率；末端位置误差（cm）与姿态误差（deg，四元数夹角）；
   段数比（自动/人工）；5 个 phase（approach/grasp/transport/place/retreat）的覆盖率；
   人工标注耗时。按 episode 聚合，报告 median 与 p95；不报告成功率。
6. **验收**：≥95% episodes 可表示；median 位置误差 ≤1.5 cm 且姿态误差 ≤8°；
   段数比 ≤2；所有人工标注 phase 均被至少一个原语覆盖。
7. **失败判据**：>10% episodes 超容差；或任一 phase（如连续倾倒、接触式插入）
   在原语集中没有对应表达 → 停止并把该 phase 列为 schema 缺口，不通过加长
   段数掩盖。
8. **记录**：`design.md`（本文件）、`data/`（逐 episode JSON，不含图像/原始数据）、
   `logs/`、`result.md`；脚本放在本目录，参数与数据哈希写入 result。
9. **回退**：不需要（只读分析）；不改变 M2 配置、训练或评测协议。

## 设计细节

- **输入**：数据集中的实测末端位姿与夹爪 measured/commanded（`truth_source=bus_read`）；
  不重新采集、不使用 `/joint_states` 命令缓存。
- **分段**：按夹爪开合转换、停顿和显著速度/角速度变化切分（与 nanoAstra 的行为
  决策点一致）；另做一份人工 phase 标注作为对照，两者独立。
- **拟合**：每段用 `move xyz` 的笛卡尔直线与 `rotate rpy` 绕参考点旋转拟合；
  夹爪用一步 0..1；若单段超容差，允许拆分，但总段数不得超过人工分段的 2 倍。
- **误差分离**：把数据集本身的标定/零位误差与 schema 的表达误差分开报告；
  若实测轨迹本身不满足直线/定轴假设，记录为 schema 缺口而不是数据错误。
- **统计**：逐 episode 计算，报告中位数、p95 与失败 episode 列表；不做显著性
  检验（样本量固定为 51，目标是可行性而非效应量）。

## 边界

- MVE-0 不能证明语义原语在闭环控制中有效；它只检查"我们的轨迹能否被这套
  语法描述"。
- 数据不可达时，MVE-0 保持未运行；不得用合成轨迹替代并写成已验证。
- 即使 MVE-0 通过，采用该 schema 仍需 Cartesian→IK→关节轨迹层、lease/stop
  latch 与操作员授权；本实验不授权任何运动。

## MVE-1 — 纯提示接口探针（阻塞，未运行）

1. **假设**：base Qwen3.5-9B + nanoAstra system prompt 在 100 帧固定样本上
   输出可解析 JSON 的比例 ≥90%，步骤类型与人工标注一致率 ≥70%。
2. **基线**：同模型无 system prompt 的自由文本输出（预期不可解析）。
3. **变量**：模型（base vs nanoAstra-9B，若可获得）；提示（完整 system prompt vs
   精简版）。控制：帧、任务说明、采样参数（thinking off）。
4. **环境**：需要一台已验证可服务 9B 的主机。本机 RTX 3060 不能以 bf16 容纳
   18.8 GB 权重；AGX Orin 曾以 llama.cpp 跑通 Qwen3-VL-8B，但 Qwen3.5-9B 与
   nanoAstra 的 vLLM 路径（`vllm==0.27.1`，官方不支持 Jetson）未验证。
5. **指标**：JSON parse validity、step-type agreement、每轮延迟；不执行运动。
6. **验收**：parse validity ≥90% 且 agreement ≥70%；否则判定该接口在无微调
   条件下不可用。
7. **失败判据**：无法获得 9B 服务主机，或模型输出无法稳定解析 → 保持阻塞，
   不以小模型结果替代。
8. **记录**：提示、采样参数、逐帧输出、解析结果；不含权重。
9. **回退**：不改变 M2 计划；不引入运行时依赖。
