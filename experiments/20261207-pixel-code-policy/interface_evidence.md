# 上游三包灰帧冒烟 — 接口证据

- **日期**：2026-12-07
- **日志**：[logs/upstream-synthetic-smoke.jsonl](logs/upstream-synthetic-smoke.jsonl)（sha256 `d3891efd…`）
- **环境**：Python 3.12.3、NumPy 1.26.4、SciPy 1.11.4、OpenCV 4.6.0、Pillow 10.2.0（本机 CPU，非 Ryzen 9 7950X）
- **证据等级**：**接口证据（A，限“能加载并返回调用”）**；不是性能证据，也不是实机证据。

## 1. 记录

| 包 | 加载 | 决策次数 | 预测中位 | 输入 | 退出/状态 |
|---|---|---|---|---|---|
| `real_world/reveal_ball/policy` | 0.297 s | 3 | 1.56 ms | 合成灰帧；中性位姿状态 | exit 0 / loaded / ok |
| `real_world/small_pin_insertion/policy` | 0.198 s | 3 | 1.58 ms | 合成灰帧；`parameters.npz:actions` 状态 | exit 0 / loaded / ok |
| `robotwin/stack_blocks_two/policy` | 0.193 s | 3 | 1.13 ms | 合成灰帧；中性位姿状态 | exit 0 / loaded / ok |

三包均声明 `version 1.0`、相机 `head`，返回的调试键覆盖 execution prefix、feature state、issued count 等；日志没有记录动作 shape，动作 shape 的核对在调研报告 §6 的冒烟段落，二者应分开引用。

## 2. 能支持什么

- 三个固定提交的包能在本机 Python 3.12 环境**导入、加载并完成 3 次调用**，退出码 0；
- 声明参数哈希校验通过（报告 §6 记录）；
- 返回结构包含作者声明的调试键，说明接口和调用路径存在；
- 这支持“可以做离线接口级复现”，不支持任何 PiPER 留持结论。

## 3. 不能支持什么

- **不是延迟预算**：每包 3 次调用、灰帧、本机 CPU；`predict_ms_median` 1.13–1.58 ms 不能外推为 p95/p99，也不能替代原版 5 Hz 门槛（p95 ≤100 ms、p99 ≤200 ms）。作者报告的 <19 ms 是 Ryzen 9 7950X 的另一项测量，同样不是本实验的预算。
- **不是感知证据**：灰帧可能只走等待/保持分支；没有物体、遮挡、滑移或留持画面。
- **不是实机证据**：没有相机、DDS、设备或 PiPER 运动；没有标签。
- **不是候选生成记录**：没有提示词、拟合参数或人工/token 预算；这些在 C 生成时才记录。

## 4. 对实验状态的影响

**零。** 上游冒烟只把“接口可加载”记为接口证据；PiPER X 的真实留持状态仍为
**Inconclusive**（0 个独立标签、0 次留持回放，见
[data_audit.md](data_audit.md)）。该日志不进入 B/C 评分，也不改变原版
[design.md](design.md) 的门槛。
