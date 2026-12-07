# 来源登记 · Pixel Code Policy

> 访问日 2026-12-07（Australia/Perth）。对应[调研报告](../../reports/20261207-pixel-code-policy.md)与[实验设计](../../experiments/20261207-pixel-code-policy/design.md)。

## R1 论文

Jiang, Hanxiao；Hong, Chenhao；Yu, Qinxi；Gong, Yuwen；Wang, Shenlong；Li, Yunzhu. *Pixel Code Policy: Discovering Simple Visuomotor Programs from Demonstrations*. arXiv:2611.40331v1，2026-11-30；预印本。阅读全文 §§I–V、表 I–III 和补充材料 A–C。复算表 S3 50 项均值及 PCP 对 π₀.₅ 的胜／平／负。定量结果及其适用范围依论文协议，作者实机和仿真均为作者自报。版本 [arXiv v1](https://arxiv.org/abs/2611.40331v1) · [PDF](https://arxiv.org/pdf/2611.40331v1) · [预印本 DOI](https://doi.org/10.48550/arXiv.2611.40331)。

## R2 固定版本源码与维护状态

`Jianghanxiao/PixelCodePolicy` `40cc4d5e27d2d4557546d7d0b4d50d5721dd3703`，提交于 2026-12-06 UTC（珀斯为 2026-12-07）。GitHub API 树和原始源码核对，目录树完整返回，计 501 个 tracked blob。抽样源码用于确定真实接口、开发与发布边界，未检查全部 73 个策略包的每个实现。 [代码树](https://github.com/Jianghanxiao/PixelCodePolicy/tree/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703) · [固定提交](https://github.com/Jianghanxiao/PixelCodePolicy/commit/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703) · [MIT](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/LICENSE)。

| 阅读范围 | 版本固定证据 |
|---|---|
| 主仓库、流程、包结构和依赖 | [README](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/README.md) · [requirements](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/requirements.txt) |
| 提示词与示教读取 | [提示词](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/prompt/pixel_code_policy_prompt.md) · [技术接口](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/prompt/technical_interface.md) · [Zarr 读取器](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/pixel_policy/demonstrations.py) · [Observation](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/pixel_policy/observation.py) |
| 公开策略 runner 与烟测 | [pcp_runtime](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/scripts/pcp_runtime.py) · [run_policy](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/scripts/run_policy.py) · [check_policies](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/scripts/check_policies.py) |
| 实体策略抽样 | [Reveal Ball](https://github.com/Jianghanxiao/PixelCodePolicy/tree/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/real_world/reveal_ball/policy) · [Small-pin Insertion](https://github.com/Jianghanxiao/PixelCodePolicy/tree/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/real_world/small_pin_insertion/policy) · [实机目录](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/real_world/README.md) |
| RoboTwin 策略抽样 | [RoboTwin 目录](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/robotwin/README.md) · [Stack Blocks Two](https://github.com/Jianghanxiao/PixelCodePolicy/tree/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/robotwin/stack_blocks_two/policy) · [Turn Switch 拟合脚本例外](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/robotwin/turn_switch/policy/fit.py) |
| 后续仿真 | [已发布的任务](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/sim_tasks/README.md) · [环境与评测入口](https://github.com/Jianghanxiao/PixelCodePolicy/tree/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/claude_exploration_setup) · [Push-T 源码](https://github.com/Jianghanxiao/PixelCodePolicy/blob/40cc4d5e27d2d4557546d7d0b4d50d5721dd3703/claude_exploration_setup/push_t/eval_pusht.py) |
| 维护证据 | [历史](https://github.com/Jianghanxiao/PixelCodePolicy/commits/main/) · [Issues](https://github.com/Jianghanxiao/PixelCodePolicy/issues) · [PR](https://github.com/Jianghanxiao/PixelCodePolicy/pulls) · [Releases](https://github.com/Jianghanxiao/PixelCodePolicy/releases) · [Tags](https://github.com/Jianghanxiao/PixelCodePolicy/tags)。访问时 GitHub API 返回 5 commits，issues、PR、tags、releases 各 0。 |

## R3 项目页

作者的演示与适配案例。浏览相关说明和发布目录，视频仅作为例子，不用于重算或独立验证成功率。 [项目页](https://jianghanxiao.github.io/pixel-code-policy/)。

## R4 RoboTwin 2.0

官方文档和任务集合用于核查 benchmark 语境。表 S3 中神经基线为 PCP 附录引用的 2026-11-20 榜单快照；实时榜单与论文口径可不同。 [官方文档](https://robotwin-platform.github.io/doc/) · [官方仓库](https://github.com/RoboTwin-Platform/RoboTwin) · [榜单](https://robotwin-platform.github.io/leaderboard/)。

## R5 Code as Policies

Liang 等，*Code as Policies: Language Model Programs for Embodied Control*，arXiv:2209.07753。用于确认编程策略与预定义感知/控制原语的比较范围。阅读摘要和官方方法介绍。 [arXiv](https://arxiv.org/abs/2209.07753) · [项目页](https://code-as-policies.github.io/)。

## R6 Diffusion Policy

Chi 等，*Diffusion Policy: Visuomotor Policy Learning via Action Diffusion*，arXiv:2303.04137。用于核对视觉连续动作学习范式；Push-T 的 LeRobot 数字采用上游发布时的引用口径。阅读摘要和项目概述。 [arXiv](https://arxiv.org/abs/2303.04137) · [项目页](https://diffusion-policy.cs.columbia.edu/)。

## R7 SmolVLA

Shukor 等，*SmolVLA: A Vision-Language-Action Model for Affordable and Efficient Robotics*，arXiv:2506.01844。阅读摘要及作者公开项目概述，用于比较低算力 VLA 的定位。此处 PiPER X 实际训练与评估来自 J2。 [arXiv](https://arxiv.org/abs/2506.01844) · [模型卡](https://huggingface.co/lerobot/smolvla_base)。

## J1 JCHENG 感知与系统

- 感知 `36c29171063f3c9828bea3518b68da1029340e22`。阅读留持观察协议、主函数和证据记录，以及双视角/时间契约。 [RETENTION_OBSERVABILITY](https://github.com/JCHENG-Robotics/jcheng-perception/blob/36c29171063f3c9828bea3518b68da1029340e22/docs/RETENTION_OBSERVABILITY.md) · [observe L180](https://github.com/JCHENG-Robotics/jcheng-perception/blob/36c29171063f3c9828bea3518b68da1029340e22/ros2_ws/src/jcheng_perception_core/jcheng_perception_core/retention.py#L180) · [留持合成测试](https://github.com/JCHENG-Robotics/jcheng-perception/blob/36c29171063f3c9828bea3518b68da1029340e22/evidence/20261206_retention_observer/README.md) · [相机时钟与 TF](https://github.com/JCHENG-Robotics/jcheng-perception/blob/36c29171063f3c9828bea3518b68da1029340e22/docs/TIMESTAMP_AND_TF.md)。
- 系统 `0db8566df34ad7fcefe1c937a55bd2db8a969b62`。读取主线工位状态、受监控抓取边界和学习意图准入。 [PiPER 主线记录](https://github.com/JCHENG-Robotics/jcheng-system/blob/0db8566df34ad7fcefe1c937a55bd2db8a969b62/docs/PIPER-MAINLINE-STATUS.md) · [Skill intake](https://github.com/JCHENG-Robotics/jcheng-system/blob/0db8566df34ad7fcefe1c937a55bd2db8a969b62/docs/SKILL-INTAKE.md) · [系统实现](https://github.com/JCHENG-Robotics/jcheng-system/blob/0db8566df34ad7fcefe1c937a55bd2db8a969b62/ros2_ws/src/jcheng_system_core/jcheng_system_core/skill_intake.py)。

## J2 JCHENG 数据、学习与回放

学习 `f345c23c0354d94c7a1aa3cf5636902033147ad3`。阅读数据库存、M2 正式运行与评估记录、`replay_observation` 实现及 DTC 覆盖记录。 [数据清单](https://github.com/JCHENG-Robotics/jcheng-learning/blob/f345c23c0354d94c7a1aa3cf5636902033147ad3/docs/data-collection-inventory.v1.json) · [M2 正式训练](https://github.com/JCHENG-Robotics/jcheng-learning/blob/f345c23c0354d94c7a1aa3cf5636902033147ad3/evidence/20261130_m2-formal-train/README.md) · [回放入口](https://github.com/JCHENG-Robotics/jcheng-learning/blob/f345c23c0354d94c7a1aa3cf5636902033147ad3/src/jcheng_learning/replay/offline_replay.py#L142) · [51 集回放摘要](https://github.com/JCHENG-Robotics/jcheng-learning/blob/f345c23c0354d94c7a1aa3cf5636902033147ad3/evidence/20261206_dtc/batch_replay.json)。

## J3 JCHENG 技能消费和场景基准

- 技能库 `d2985dc875514ba3e93a74fe4c8e489b9c837576`。阅读离线职责和已登记的留持定义。 [README](https://github.com/JCHENG-Robotics/jcheng-skills/blob/d2985dc875514ba3e93a74fe4c8e489b9c837576/README.md) · [verify_retention](https://github.com/JCHENG-Robotics/jcheng-skills/blob/d2985dc875514ba3e93a74fe4c8e489b9c837576/skills/verification/verify_retention.yaml)。
- 接口 `0dc7f730924fd0a92d8033868240e20337dced95`，阅读已接受的 M4 Skill Consumer schema、版本边界及应用消费设计。 [契约决策](https://github.com/JCHENG-Robotics/jcheng-interfaces/blob/0dc7f730924fd0a92d8033868240e20337dced95/docs/proposals/skill-consumer-contract-v1.md) · [schema](https://github.com/JCHENG-Robotics/jcheng-interfaces/blob/0dc7f730924fd0a92d8033868240e20337dced95/schemas/skill-consumer.v1.schema.json) · [应用侧](https://github.com/JCHENG-Robotics/jcheng-applications/tree/48419e719266940ff67488121baac8e7939692f1)。
- 调研 `c7ca71ca632562606cfc26f16bc10be8df600cd8`，基准 `8955d47a7a33b87ab04e64c27bce193733055aac`，场景 `aa2d2114a082b7ca4e1c9f665a1d7b65614485f5`。阅读 SGC 离线跑法、预注册门槛、复跑总结和场景目录。 [SGC](https://github.com/JCHENG-Robotics/jcheng-research/tree/c7ca71ca632562606cfc26f16bc10be8df600cd8/experiments/20261206-sgc-offline-e2e) · [复跑报告](https://github.com/JCHENG-Robotics/jcheng-benchmark/blob/8955d47a7a33b87ab04e64c27bce193733055aac/evidence/benchmark_20261206_sgc_e2e_r2/report.md) · [场景目录](https://github.com/JCHENG-Robotics/jcheng-scenarios/tree/aa2d2114a082b7ca4e1c9f665a1d7b65614485f5/scenarios)。
- 调研模板与门禁，读取固定版本规范与模板。 [AGENTS](https://github.com/JCHENG-Robotics/jcheng-research/blob/c7ca71ca632562606cfc26f16bc10be8df600cd8/AGENTS.md) · [模板](https://github.com/JCHENG-Robotics/jcheng-research/blob/c7ca71ca632562606cfc26f16bc10be8df600cd8/templates/research-report.md)。

## J4 JCHENG 设备与其余生态层

对照固定快照中的设备表及各仓库职责。 [设备登记](https://github.com/JCHENG-Robotics/jcheng-devices/tree/e9be887ccf1c1e73947ad90410eace590a0c66e5/registry/devices) · [mobile](https://github.com/JCHENG-Robotics/jcheng-mobile/tree/fcbfd6e1f757f8d9f8e1d2b4dbf7b106610a8ab1) · [simulation](https://github.com/JCHENG-Robotics/jcheng-simulation/tree/020483d460d15f8952381f009b68cf859cfd16b5) · [studio](https://github.com/JCHENG-Robotics/jcheng-studio/tree/e0ee9e0f1142c0c743c8b8b95b6e7a0bc2e97e89) · [teleop](https://github.com/JCHENG-Robotics/jcheng-teleop/tree/acff7b403750e21b2840ff4ee8a66fbca3651355) · [ops](https://github.com/JCHENG-Robotics/jcheng-ops/tree/ee19d7cd5b6fd8d38cf0edd87eaf4d2a0b855ca0)。
