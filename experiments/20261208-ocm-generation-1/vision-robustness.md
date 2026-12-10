# OCM 渲染 RGB-D 视觉扰动复核

2026-12-08 · 固定虚拟标记和相机，L2 仿真离线回放。

通过现有观察器的渲染入口回放 10 组同步双相机 RGB-D 帧，覆盖一个名义工况和四个冻结留出工况，每组物理运行取最开始的两次闭环观测。记录原始帧、码源和试次摘要哈希。19 档输入包含无扰动对照。扰动组由像素、深度数组或观察器校准矩阵构造，真值只在估计结束后用于评分。该回放产生 190 条估计结果和 0 条控制指令。无扰动帧逐组复现了物理运行日志里的位姿。噪声、需遮挡的图像区域和亮度档位是诊断假设。

| 配对输入 | 门禁接纳 | 接纳输出最大相对 XY 误差 |
|---|---:|---:|
| 无扰动双视图 | 10/10 | 0.366 mm |
| 仅侧视有深度 | 10/10 | 0.038 mm |
| 仅顶视有深度 | 0/10 | 无输出 |
| 侧视局部红标记遮挡 | 10/10 | 0.366 mm |
| 两视图局部红标记遮挡 | 0/10 | 无输出 |
| 水平模拟模糊 5 / 11 / 21 px | 10/10、10/10、9/10 | 0.368 / 0.370 / 0.369 mm |
| 独立深度噪声 σ=0.1 / 0.5 / 1 mm | 10/10、0/10、0/10 | 0.398 mm（σ=0.1） |
| 深度随机缺失 25% / 75% / 全部 | 10/10、10/10、0/10 | 0.368 / 0.391 mm（25% / 75%） |
| RGB 亮度保留 70% / 40% | 10/10、0/10 | 0.367 mm（70%） |
| 顶视外参沿世界 X 偏移 0.5 / 2.5 mm | 10/10、0/10 | 0.494 mm（0.5 mm） |
| 顶视外参偏移 2.5 mm，同时遮断侧视深度 | 0/10 | 无输出 |

0.5 mm 外参偏移时，三个混合视图帧的相对 XY 估计误差超过 0.4 mm。全部 10 帧通过观察器输出与不确定度门禁。无扰动时，同一批中的这三个帧也采用顶视托盘与侧视槽口，最大误差为 0.366 mm。试次提示先独立验证侧视同时看到托盘和槽口的策略，并把跨相机外参误差纳入 C5 余隙预算。仅侧视结果来自相同场景与视角，被夹爪遮挡后的现场可用性尚无覆盖。

更强的噪声、暗光、红标记遮挡或 2.5 mm 外参冲突都可使整个姿态作废。模拟水平模糊仅处理 RGB，深度还保持原始对齐。深度随机缺失的样本与真实成片遮挡有不同的空间结构。该实验未覆盖无标记托盘、实际照明或纹理、物理相机同步与动态闭环性能。0.4 mm 是原 C4 水平目标，在此用于比较相对位姿误差，C5 动作仍以完整前置条件为准。

## 复现

在 Simulation 冻结提交 `868e196b880e63da6da47f06964e48f9b1383316` 下使用 MuJoCo 3.17.0、NumPy 2.5.5 和原批准 rjx 模型资产。先生成原始 RGB-D 帧。变量 `SIM` 为冻结工作树，`CAP` 为一个新的绝对输出目录。

```bash
cd "$SIM"
export MUJOCO_GL=egl
mkdir -p "$CAP"
python scripts/ocm_mujoco.py nominal --controller B3 --capture --out "$CAP/review-nominal"
for scenario in held_xy_yaw held_xy_smooth held_friction_yaw held_yaw_smooth; do
  python scripts/ocm_mujoco.py heldout --scenario "$scenario" --controller B3 \
    --capture --out "$CAP/robustness-captures-$scenario"
done
```

然后在 Research 仓库运行回放。该脚本校验渲染帧、试次文件和观察代码的 SHA-256，并复核未扰动的估计是否与物理运行中的估计一致。全部原始数组保留在本地捕获目录。

```bash
python experiments/20261208-ocm-generation-1/ocm-vision-robustness.py \
  --simulation "$SIM" --capture-root "$CAP" --out /tmp/ocm-vision-robustness.json
```

[回放脚本](ocm-vision-robustness.py) · [190 行结果及原始产物指纹](data/vision-robustness.json) · [OCM 总报告](../../reports/20261208-ocm-generation-1.md)
