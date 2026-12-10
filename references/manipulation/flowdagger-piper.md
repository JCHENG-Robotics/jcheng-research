# FlowDAgger on PiPER（`flowdagger-piper`）

- **类型**：本人工作树审计（只读快照；未运行训练、未加载权重、未下发运动指令）
- **访问日期**：2026-12-06
- **来源**：`ums-piper@192.168.5.19` 的 `~/PycharmProjects/DAgger/`（Microsoft
  FlowDAgger 论文 arXiv:2607.08877 的 LeRobot π₀.₅ + 单臂 PiPER 移植；上游参考代码
  另存 `FlowDAgger_ref/`，未混入实现）
- **版本**：**该工作树没有 git 历史**（`git log` 无输出），以 SHA-256 标识，
  manifest 待补；本地快照 `3P1_renew/phase1-piperx-absorb/ums-piper/PycharmProjects/DAgger/`
- **阅读范围**：`README.md` 全文、`docs/integrate_agilex.md`、`flowdagger/` 24 个模块名、
  `scripts/` 40 个脚本名、`runs/task1_s25/*.json` 的三个评估数组。
  **未**读 `flowdagger/*.py` 正文、`FlowDAgger_ref/`、`report/*.pptx`、`runs/` 里的
  frames/DATA（1.3 G，未搬）

## 1. 它解决的问题

π₀.₅ 把标准正态潜变量 `w` 经 N 步 Euler 积分映射成动作块 `a`。人在环修正只能给出
**动作空间**的纠正，但 steering net 要在**潜空间**学习，所以必须先反演：

```
a*  --反演采样器-->  w*  --训练--> steering net  --部署-->  w  --冻结采样器--> a
```

N 步 Euler 不可闭式反演，实现把每步反演成不动点
`x_k = x_{k+1} + (1/N)·v(x_k, t_k)`。作者在 `scripts/test_contract.py` 里验证：
前向与 LeRobot `euler_integrate` 逐位一致，逐步不动点把潜变量恢复到 **5e-7**，
而单次反向 Euler 留 **7.7e-2** 偏差。

**收敛前提**：不动点迭代只在步长下速度场收缩时收敛；Euler 步可逆本身不足以保证这一点
（例如 `N=10`、`v(x)=20x` 时前向给出 `x_next=-x`，但其反演迭代
`x = x_next + 2x` 会发散）。移植到其他策略或采样器前必须加 residual/收敛门，
并在该采样器上重新验证，不能从 Euler 可逆性推断"任何 Euler/DPM 采样器"通用。

## 2. 规模（作者按 `outputs/pi05_1119_ema_rtc/ema_final` 点算）

| 组件 | 参数 | 是否训练 |
|---|---|---|
| PaliGemma（SigLIP 0.4B + Gemma 3.0B，18L×2048） | 3.45 B | 否 |
| Gemma action expert（18L×1024） | 691.3 M | 否 |
| action_in_proj / out_proj / time_mlp | 2.0 M | 否 |
| **SteeringNet**（相机 CNN + MLP → latent，线性头） | **301,148** | **是** |

可训练占比 0.0073%；去噪循环（10 步 Euler 覆盖 50×32）、968-token prefix 与 KV cache
均不改动，唯一差异是 `x_1` 的来源（`randn` → steering net，18 个填充维仍从先验重抽）。

## 3. 结构

`flowdagger/` 24 个模块，除论文算法层（`contract`/`inverter`/`normalize`/
`steering_net`/`buffer`/`windows`/`pipeline`/`policy_inject`/`loaders`/`recorder`）外，
还有**人机接管层**：`clutch*`（离合式接管）、`mirror*`（镜像）、`auto_takeover`、
`key_toggle`、`web_strategy`、`preview`、`engine_patch`，以及两个 CLI 注入入口
`cli_hook.py` / `cli_hook_flashrt.py`。

`scripts/` 40 个：`test_contract`（数学契约）、`diag_inversion`（数据上的反演残差，
作者标为 gate）、`build_targets`、`train_steering`(+`_pca`)、`dagger_rounds`（多轮聚合
重训）、`eval_steering_decision`、`plot_chunk_trace`，以及一批 `probe_*`
（延迟/数值/SNR/接管信号/按键字段/臂侧）。

## 4. 接入真机的三个点（`docs/integrate_agilex.md`）

1. **推理后端 RTC → sync**：steering net 在**无条件采样器**上学习，RTC 让
   `noise → action` 依赖上一 chunk 与实测延迟，映射不再成立。作者实测
   turnaround ≈ 375 ms、`n_action_steps=50` 对应 1.67 s 执行，故 sync 不会饿死循环。
2. **入口换成 hook**：`lerobot-rollout` 在引擎内部自行 `from_pretrained`，没有注入口，
   改用 `python -m flowdagger.cli_hook`；`FLOWDAGGER_CKPT` 为空时与原始命令**完全等价**，
   同一份启动脚本即可做 A/B。
3. **两个环境变量**：`FLOWDAGGER_CKPT`（steering 权重）、`FLOWDAGGER_ENABLED`
   （`0` = 挂上但走基座，同进程对照）。

## 5. 已有证据（`runs/`，本次只搬 `*.pt`/`*.json`/`*.npz`/`*.log`）

`runs/task1_s25/` 的 `decision_eval*.json`（30 帧抽样，误差为潜空间重建距离）：

| 数组 | `inverted`（反演真值） | `pred`（steering 预测） | `randn`（基线） |
|---|---|---|---|
| `decision_eval.json` 均值 | 0.0885 | **0.1849** | 0.5401 |
| `decision_eval_baseline.json` 均值 | 0.0885 | **0.2433** | 0.5401 |

即 steering net 把潜变量误差压到随机基线的约 1/3，但仍高于反演真值约 2 倍。
训练日志（`steering_focus2.json`）显示 val mse 从 0.707 降到 0.66 量级、
`val_var_ratio` 0.82→0.77。

## 6. 与 JCHENG 的关系

| 内容 | 落位 | 状态 |
|---|---|---|
| 反演数学（逐步不动点） | 本记录 | 纯数学、可单测；仅在不动点迭代收敛且该步长下可逆时适用（需 residual/收敛门），已测采样器之外不保证可移植 |
| `flowdagger` 包 + 40 个脚本 | 吸收台账 A21 | 仅快照，**未入仓**；依赖真机 + lerobot 0.7.1 + FlashRT |
| `policy_inject` / `cli_hook` 模式 | `jcheng-learning` 策略运行时 | 与既有 `PolicyRunner` 注入点形状相近，可作为"不改 base 换采样初值"的参考 |
| steering 权重（`runs/**/steering*.pt`） | 吸收台账 A21 | 每个约 1–2 MB，已随快照搬运 |

## 7. 已读 vs 未读

- **已读**：README、接入文档、模块与脚本书名、三个评估 JSON。
- **未读**：`flowdagger/*.py` 正文、`FlowDAgger_ref/`、`report/*.pptx`、
  `runs/{task1,task1_s25,task1_20261205,DATA}/` 的图像与帧数据（合计约 1.3 G，未搬）。
- **未执行**：任何训练、推理、接管、探针。
