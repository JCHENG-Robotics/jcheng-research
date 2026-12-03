# Piper X — π₀.₅ + RL Token（RLT）第 1 阶段工作树

- **类型**：同事工作树审计（只读快照，静态阅读；未运行训练、未加载权重、未复现指标）
- **访问日期**：2026-12-03
- **来源**：`ums-5090@192.168.5.37` 的 `~/rjx/rlt_piper_x/`（以及依赖的
  `~/rjx/piper_x/`、`~/rjx/pi0.5_checkpoint/`、`~/dataset/1123-50/`）
- **版本**：**该工作树没有 git 历史**（`~/rjx/piper_x` 的 `master` 分支无任何提交，
  全部文件为未跟踪状态）。因此以文件 SHA-256 标识，见
  `3P1_renew/phase1-piperx-absorb/manifest/5090.sha256`（812 文件）
- **阅读范围**：`rlt/` 全部 6 个模块、`configs/`、`README.md`、`项目架构.md`、
  `指标记录.md`、`contract.md` 全文；`runs/v1..v4` 的 `metrics.json`/`probe.json`。
  **未**读 `cache*/`（18–30 GB memmap）、**未**加载 `token.pt`、**未**核对
  `pi0.5_checkpoint` 内部张量

## 1. 这套东西是什么

π₀.₅（2B+300M）在 PiPER X 单臂任务上的数据集，加一个**论文式的 RL token 提取**
（论文 §IV-A：用 encoder 把 π₀.₅ prefix 压成 `z_rl`，用 decoder 复述 prefix 来监督）。
在线 actor-critic（§IV-B）与真机系统不在本阶段。

- VLA：`~/rjx/pi0.5_checkpoint/003000/pretrained_model`；先用 `ema_final` 起
- 数据：`1123-50`（50 局 / 45,363 帧 / 30 Hz / 3 相机 / 14 维双臂）；早期 30 局为
  `piper_20261119_133901`（27,673 帧）
- 硬件：2× RTX 5090，`~/miniforge3/envs/lr`
- 产物：`runs/v6/token.pt`（encoder 8.9M + decoder，合计 18.9M）

## 2. 三个工程发现（代码级，A 级）

### 2.1 视觉塔键名不匹配 —— 策略曾经是"瞎的"

`ema_final` 的视觉塔键是 `vision_tower.embeddings.*` / `vision_tower.encoder.*`，
lerobot 期望 `vision_tower.vision_model.*`（432 键）。

- `from_pretrained(strict=True)` → 整份 state_dict 抛异常，异常被调用方吞掉，
  **模型保持随机初始化**；
- `from_pretrained(strict=False)` → LLM / action expert 正确，**视觉塔仍随机**。

修复（`rlt/vla.py::load_policy` 先 `strict=False` 建结构，再 remap + `strict=True`
复载）后，预测动作与示范的相关系数 **0.9987**。作者据此怀疑"π₀.₅ 仿真 0/30、
DSRL 只到 4%"与此有关，但**未回头复核**（B 级推断）。

已吸收到 `jcheng-learning`（`inference/pi05_weights.py` + `policies/pi05.py` +
`tests/test_pi05_weights.py` + `docs/m3/02-PI05-LOADER.md`）。

### 2.2 teacher forcing 让 decoder 绕过瓶颈（论文式 2 的缺陷）

decoder 输入 `[z_rl, z_{1:i-1}]` 且用真实历史 token 时，decoder 只靠"上一帧 token"
就能重建，`z_rl` 完全不被使用（`perm_ratio = 1.01`，打乱 `z_rl` 损失不变）。

### 2.3 修复：逐样本丢整条历史（`prev_dropout`，工程偏离）

以概率 p 把某个样本的整条历史置零，该样本只能靠 `z_rl` 重建。论文里没有这一步，
作者在文档中标为偏离。效果：`perm_ratio` 从 1.014 → 1.119。

## 3. 作者报告的验收指标（**B 级**：文档记载，本次未复现）

| 版本 | z_dim | prev_dropout | val loss | 解释方差 | 历史置零+打乱 z_rl |
|---|---|---|---|---|---|
| v1 | 512 | 0 | 0.5847 | 29.1% | 1.014（无效） |
| v2 | 512 | 0.7 逐位置 | 0.7332 | 10.9% | 1.004（无效） |
| v3 | 512 | 0.5 逐样本 | 0.5998 | 27.3% | 1.093 |
| v4 | 1024 | 0.4 逐样本 | 0.5527 | 33.0% | 1.119 |
| v6 | 1024 | — | 0.3130 | 53.8% | 1.155（历史置零）/ 1.467（置零 z_rl） |

v6 附加：关节线性探针 R² 0.928（9/14 维有效）、动作探针 0.993、进度 0.951；
prefix+encoder 单帧延迟 **36.6 ms**（30 Hz 预算 33 ms，需共享 prefix）。

## 4. 作者自己写的局限（值得保留）

1. 打乱 `z_rl` 只让损失升 12%，瓶颈信息增量有限——主因是**场景基本静止**，968 个
   token 里大部分是背景，重建目标被静态部分稀释。
2. "关节/进度探针 R² 很高"部分来自**混淆**：π₀.₅ 的 token 本就含关节 token，且关节
   与进度强相关；不能单独证明 `z_rl` 懂"物体在哪"。
3. 建议下一步加辅助头（预测 action 或 state delta，`L = L_ro + λ·L_aux`）提升任务
   相关性。

## 5. 数据集标签与物理左右相反（A 级，影响所有下游）

50 局实测：标签 `left_joint1..6` + `left_gripper`（索引 0..6）实际是**物理右臂**
（活动臂，50/50 局在动）；`right_*`（索引 7..13）是物理左臂，`std ≈ 0` 完全静止。
作者的约定是**代码里一律用索引，不用左右字面**；第 2 阶段 actor 只输出 7 维
（`ACTIVE_IDX=[0..6]`），空闲臂从 VLA 参考块透传并 `clamp(home ± 2%)`。

## 6. 接口契约（`contract.md`，第 1→2 阶段冻结项）

| # | 接口 | 值 |
|---|---|---|
| 1 | `z_rl` 维度 | 1024，float16 存储 |
| 2 | 观测 | 3 相机 224²（内部 resize）+ 14 维关节百分比，走 π₀.₅ preprocessor，**观测保留 14 维不裁剪** |
| 3 | 动作 | VLA 仍输出 14 维；actor 只输出 7 维活动臂；动作块 `C=10`，单位 %，范围 [-100,100] |
| 4 | 推理 API | `encode(raw) -> (prefix (B,968,2048), pad)` → `encoder(prefix,pad) -> z_rl (B,1024)` |
| 5 | 延迟预算 | prefix + encoder 36.6 ms；30 Hz 周期 33 ms，需与动作推理**共享 prefix** |

## 7. 与 JCHENG 的关系

| 内容 | 落位 | 状态 |
|---|---|---|
| 视觉塔键名修复 | `jcheng-learning`（已吸收） | 已提交，键集合级回归全部通过 |
| RL token 训练侧（encoder/decoder/`prev_dropout`） | 本记录 + 吸收台账 A2 | 仅记录，**未入仓**（会产出可加载权重，不适合 `jcheng-learning` 的 admission） |
| 数据集左右标签相反 | 本记录 §5 | **对所有 PiPER X 数据导入生效**：`jcr-mmr` 的导入/校验须按索引处理，不得按左右字面 |
| prefix padding 口径 | [piper-x-thor-deploy.md](../system/piper-x-thor-deploy.md) §3 | 跨机部署注意项 |

## 8. 已读 vs 未读

- **已读**：`rlt/*.py` 全部、4 篇文档全文、v1–v4 指标 json。
- **未读**：`cache*/`、`token.pt`、`piper_x/rl_grasp`（另见台账 A5）、
  `piper_rl/`（只有 `rl/{learner,replay,model}.py`，无 README）。
- **未执行**：任何训练、加载、探针复算。
