# JCR-MMR-002 Agent 层设计：工具契约、状态机、失败恢复与文献对照

> **项目**：JCR-MMR-002 双臂机器人（Jetson Thor）× 1012-color 示教数据集（LeRobot v3.0）
> **文档版本**：v1.0（2026-10-27）· **作者**：Agent 架构设计（向 Team Lead 汇报）· **对应任务**：task-1
> **交付路径**：`jcr-mmr-002_agent/docs/agent_layer_design.md`（本文件）
> **上游依赖**：`jcr-mmr-002_agent/offline_annot/` 下的 `HANDOFF.md`、`README.md`、`config.yaml`、`detector.py`、`qa.py`；`YOLO-World/stream.py`、`YOLO-World/predict.py`
> **状态**：设计稿。代码尚未实现。**文中凡未标注"本机实测"的延迟、成功率、吞吐数字，都是预算/假设/待实测项，不是实验结果。**

---

## 0. 结论摘要（TL;DR）

1. **Agent 是监督者，不是控制器。** 它只负责：解析指令 → 产生/校验 `target_spec` → 调用固定技能 → 验证结果 → 失败恢复。它**不进入 25 Hz 控制环、不输出关节目标、不做低层伺服**。
2. **闭环骨架**：`PARSE → SENSE → RESOLVE → EXECUTE → MONITOR → VERIFY → DONE`，失败走 `RETRY / ASK_USER / ABORT`。状态机是唯一权威，LLM 与规则版都只能产出"受限决策"。
3. **第一阶段（4 个已知 SKU）规则版已经够用**：任务文本 → 品牌映射 4 条规则覆盖全部 63 条 episode（本机已核对），无需 LLM。LLM 作为可插拔增强层，只用于自由指令/多目标/澄清，且必须通过严格 JSON schema 校验。
4. **推荐节奏**：感知 10–20 Hz、策略 25 Hz、Agent 决策 0.5–1 Hz、执行监控 10 Hz、验证 5 Hz 异步。三者的时间预算相差两个数量级，混在一起必然互相拖垮。
5. **最大风险不在 Agent，而在感知**：现有标注子集中 fanta 的 `margin<0.05` 占比 49.2%（HANDOFF 记录全量约 0.79），透明玻璃瓶低置信、双 prompt 重复框都是已知问题；**上层货架的易拉罐还会被误判成 fanta/sprite**（Lead 在 eps0–7 发现；本机 **5,167 帧子集**复核：fanta 保留框 80.0% 位于 y2<80 的上层带，sprite 的 18 个框全部在上层带；**全量 38,067 帧尚未重跑，比例待复算**）。Agent 只能"过滤/重试/换帧/问人"，**修不了检测器**。→ 目标选择规则见 §3.5。
6. **三个必须先定的前置问题**（本文件 §9.5）：① 单臂选择由谁决定（数据里 ep0–31 右臂、ep32–62 左臂，但任务文本不携带臂信息）；② 货架 slot 编号与像素坐标的对应关系；③ 在线检测参数必须与离线特征同一 `perception_profile`（HANDOFF §7 一致性红线）。

### 0.1 关键事实与数字（本机 2026-10-27 复核）

| 事实 | 数值 | 来源 |
|---|---|---|
| episodes / 总帧 / fps | 63 / 38,067 / 25 | 本机读 `meta/info.json` + `episodes/file-000.parquet` 实测 |
| 每条 episode 长度 | 408–815 帧（16.3–32.6 s），均值 604.2 帧（24.2 s） | 同上 |
| 双臂分布 | 右臂 ep0–31（32 条，408–689 帧，均值 545.8；最短 ep17、最长 ep1）；左臂 ep32–62（31 条，527–815 帧，均值 664.6；最短 ep51、最长 ep47） | 本机按 action[14]/action[15] 变化幅度判定，按臂分组实测 |
| 夹爪闭合事件 | 63/63 恰好 1 次；闭合时刻 11.24–24.36 s，均值 16.87 s | 本机按 `config.yaml` 的 hi=0.3/lo=0.1/hold=20 复算 |
| state/action 布局 | 16 维：左臂 7 + 右臂 7 + 左夹爪(14) + 右夹爪(15)；action=关节目标位置 | `meta/info.json` |
| action 与 state 相关性 | 全维 lag0 相关 0.9944 | 本机实测（与交接事实一致） |
| 任务文本 | 4 条，每品牌 16/16/15/16 条；按 8 条一段成块采集 | 本机读 `meta/episodes` |
| 现有 front 标注 | 5,167 帧 / 25,047 框；其中 82.7% 为 `neg_hit`；保留品牌框 4,345 个 | 本机读 `out/annot_front.jsonl` |
| 保留框置信度 | det_conf p5/p50/p95 = 0.228 / 0.539 / 0.852；margin = 0.016 / 0.138 / 0.225 | 同上 |
| 品牌歧义（子集） | fanta 1,145 框、`margin<0.05` 占 49.2%；coke 24.2%；glass 3.8%；sprite 0%（仅 18 框，样本太小） | 同上（HANDOFF 记录全量 fanta ≈0.79，需重跑确认） |
| 货架分带（5,167 帧子集；全量待复算） | fanta 保留框 **80.0% 位于 y2<80 的上层带**（上层带内：y 中心中位 30.1、det_conf 0.508、margin 0.03；全部 fanta 框中位 conf 0.492/margin 0.051）；glass 0%、coke 8.2% 在上层；sprite 18 框全在上层；瓶装目标在中层 y≈160–350 | 本机读 `annot_front.jsonl` 复核；与 Lead 的 eps0–7 观察一致；**全量 38,067 帧尚未重跑** |
| 候选支持帧数（子集） | fanta 的 17 个 40 px 网格簇中 11 个 <15 帧；glass 前两簇 1,269/1,230 帧 | 同上；用于校准 `min_support_frames=15` |
| 离线检测吞吐 | 桌面 GPU 上 yolov8m@1280 + DINOv2 约 20–60 fps；Thor 未实测 | `HANDOFF.md` §4（口径引用，不是 Thor 数据） |
| 现有产物完整性 | front 仅 eps 0–8；wrist 各 189 帧；`detections.parquet` 仅 front 152 帧；无 `qa_report.json` | 本机读 `out/detections_meta.json` |

> **引用纪律**：本文件第 6 节的外部文献链接均于 2026-10-27 用 web_fetch 打开 arXiv 摘要页核对过标题与摘要；本地数字均来自上述文件或本机脚本实读。凡"示意/构造示例"都会显式标注。

---

## 1. 职责边界与运行节奏

### 1.1 三层架构与数据流

~~~
┌──────────────┐   任务文本/澄清     ┌────────────────────────────┐
│ 用户 / GUI    │ ─────────────────▶ │ Agent（本文件）             │
│ 上位机        │ ◀───────────────── │ 0.5–1 Hz 决策 · 10 Hz 监控  │
└──────────────┘   ask_user/结果     │ 状态机 + 工具契约 + 恢复策略 │
                                     └───────┬────────────┬───────┘
                    detect_targets / verify  │            │ execute_pick(异步启动)
                                             ▼            ▼
                              ┌──────────────────┐  ┌──────────────────┐
                              │ Perception        │  │ Policy (MLP)      │
                              │ 10–20 Hz          │  │ 25 Hz 固定节拍     │
                              │ YOLO-World+DINOv2 │  │ 输出 16 维关节目标 │
                              └────────┬─────────┘  └────────┬─────────┘
                                       │ candidates/evidence  │ action[16]
                                       ▼                      ▼
                              ┌──────────────────────────────────────┐
                              │ 低层控制器 / 伺服 / 安全 watchdog      │
                              │ （Agent 只读状态，绝不直写关节）        │
                              └──────────────────────────────────────┘
~~~

**所有权原则：同一时刻只有一个组件能向机器人写控制指令——策略（Policy）或低层技能（home/reset），二者互斥；Agent 永远只有读权限 + 技能触发权。** 这是本设计最重要的一条安全约束。

### 1.2 Agent 做什么

| 职责 | 具体内容 | 失败时的对外表现 |
|---|---|---|
| 指令解析 | 任务文本 → 结构化意图（品牌、目标描述、约束）；规则版优先，LLM 可选 | `E_PARSE_FAILED` → ask_user |
| 目标获取 | 调 `detect_targets`，把检测结果聚合为候选列表（去重、时序平滑、slot 聚类） | 0 候选 → 重试/降阈值/问人 |
| 目标消歧 | 多候选/低置信/品牌歧义时排序或提问，产出唯一 `target_spec` | 无法消歧 → ask_user |
| 执行编排 | 调 `execute_pick` 启动策略；维护 episode 生命周期；必要时 `cancel_execution` | 启动失败 → 换臂/重试/放弃 |
| 过程监控 | 10 Hz 读 `get_robot_state`：心跳、超时、关节越界、急停 | 异常 → 取消 + 回 home |
| 结果验证 | 调 `verify_grasp`：腕相机品牌、货架库存消失、闭合时刻对齐 | 抓空/抓错 → 分类恢复 |
| 失败恢复 | 按 §3.4 的表执行重试/换目标/换臂/问人/放弃；写审计日志 | 预算耗尽 → ABORT + 报因 |
| 人机交互 | `ask_user` 提供有限选项；回报证据与建议 | 超时 → 默认 abort |

### 1.3 Agent 不做什么

- **不下发关节角、速度、力矩**；不直接操作伺服；不绕过策略写 `action`。
- **不进入 25 Hz 控制环**；不作为安全层（急停、限位、碰撞检测由低层/硬件 watchdog 负责）。
- **不做标定**（手眼、外参、关节零位）；只消费标定后的像素坐标与关节状态。
- **不修改数据集/标注**；不训练模型；不在线更新 refs。
- **不在一次任务里并发执行多个 pick**（串行化，见 §3.2 的并发约束）。
- **不承诺成功率**；成功率只能由整机评测给出，本设计不含实验结论。

### 1.4 为什么不能进入 25 Hz 控制环

| 约束 | 数字 | 推论 |
|---|---|---|
| 策略控制周期 | 25 Hz = **40 ms** | 任何一次检测（约 50–300 ms 待实测）、LLM（0.5–3 s）、RPC 抖动都超过 1 个周期 |
| 动作表示 | 动作=16 维关节**目标位置**，且 action 与 state lag0 相关 0.9944 | 低层是"跟踪目标序列"，对输入时序连续性敏感；Agent 插一脚会制造抖动/停顿 |
| 动作块 | 策略以动作块（chunk）方式输出（策略脚手架定 H=25 → 1.0 s；以策略组最终参数为准） | 块内必须一次算完、按时下发；Agent 的异步决策无法嵌入块内 |
| 失败后果 | Agent 崩溃/超时 | 控制环不能停；策略一旦启动必须能自主跑完或由 watchdog 安全停止 |
| 确定性 | 验证/日志/重试都是秒级事件 | 把秒级逻辑放进 40 ms 环会破坏实时性与可复现性 |

> 一句话：**25 Hz 是"肌肉"的节拍，Agent 是"前额叶"，两者用 episode 边界和状态事件通信，不用控制周期通信。**

### 1.5 推荐运行节奏

| 层/循环 | 频率 | 单次预算（p95） | 运行时机 | 超时后 |
|---|---|---|---|---|
| Policy 控制环 | **25 Hz** | 40 ms | 从 `execute_pick` 启动到结束 | 低层 watchdog 停车 |
| Perception（front） | **10–20 Hz** | 50–150 ms（待实测） | SENSE / MONITOR / VERIFY 期间 | 丢帧继续，不阻塞 |
| Perception（wrist，动作臂） | **25 Hz** | 50–150 ms（待实测） | 仅闭合事件窗口 `-1.0 s..+1.5 s`（`config.yaml`） | 同上 |
| Agent 决策 | **0.5–1 Hz** | 1–2 s | 状态迁移、消歧、恢复决策 | 进入下一状态的兜底分支 |
| 执行监控 | **10 Hz** | 20–50 ms（只读状态） | EXECUTE/MONITOR 期间 | 连续丢心跳判定超时 |
| 验证轮询 | **5 Hz** | 异步，总预算 8 s | VERIFY 状态 | 判 `UNVERIFIED` |

**为什么是这些数**：货架是静态场景，10–20 Hz 的 front 检测已能覆盖瓶子被取走前后的变化；25 Hz 全帧检测纯属浪费算力，而且会与离线特征参数不一致（见 §2.10 的 `perception_profile`）。策略必须保持 25 Hz 不变（数据集就是 25 fps 遥操作）；Agent 的决策天然是秒级（人读一句话、看几个候选、决定重试都要时间），0.5–1 Hz 对应 1–2 s 的"思考周期"，与任务 16.3–32.6 s 的时长匹配。

### 1.6 与相邻章节的接口（给 Team Lead 的分工边界）

| 接口 | 提供方 | 消费方 | 契约 |
|---|---|---|---|
| `detect_targets` / `verify_grasp` | 感知章节 + 本文件 §2 | Agent | 返回 candidates/evidence，字段与错误码固定 |
| `perception_profile` | 感知章节 | Agent、策略训练 | 检测参数指纹（imgsz/conf/iou/refs 版本），离线在线必须一致 |
| `execute_pick` / heartbeat | 策略章节（MLP） | Agent | 启动即返回 episode_id；10 Hz 心跳；动作块语义由策略章节定义 |
| `get_robot_state` / `home_reset` | 机器人/低层 | Agent | 16 维 state/action 布局与 `info.json` 一致；home 位姿需标定给出 |
| `target_spec` | Agent | 策略 | 目标条件的唯一载体（品牌 + 像素 bbox + slot），策略不得自行改目标 |

---

## 2. 工具 API 契约

### 2.1 通用约定

- **传输**：本机优先进程内 Python 调用（同进程或 `multiprocessing`）；跨进程用 Unix domain socket / localhost HTTP。**禁止把工具调用放在策略进程的实时线程里。**
- **信封**：所有请求/响应共用一个 JSON 信封；工具参数在 `args`，业务数据在 `data` 或 `error`。
- **版本**：`v: "1.0"`；每个工具另有 `schema_id`（如 `jcr-mmr-002.tool.detect_targets/1`），不兼容变更必须升版本。
- **幂等**：写类工具（`execute_pick`、`home_reset`）必须带 `idempotency_key`；同一 key 重放返回同一结果，不重复启动。
- **时间**：所有时间戳用机器人单调时钟（`t_mono_ms`），可另带墙钟；跨设备时钟误差必须 < 50 ms（验证用闭合事件窗口 ±0.6 s，50 ms 误差可接受）。
- **单位**：bbox 为**像素** `[x1,y1,x2,y2]`（front 640×480，原点左上）；关节为弧度（rad）；夹爪为归一化开度（与数据一致）；时间毫秒。
- **并发**：同一机器人同时只允许 1 个 `execute_pick`；`detect_targets` 可并发只读；`home_reset` 与执行互斥。
- **超时**：请求带 `deadline_ms`；服务端超时返回 `E_TIMEOUT`，客户端不得无限等待。
- **严格性**：`additionalProperties: false`；未知字段拒绝（`E_BAD_REQUEST`），防止 LLM 幻觉字段悄悄流入。

**统一信封（请求）**

~~~json
{
  "v": "1.0",
  "request_id": "req-20261027-000123",
  "tool": "detect_targets",
  "idempotency_key": null,
  "deadline_ms": 5000,
  "args": { "description": "Pick up the dark Coca-Cola bottle with the red label." }
}
~~~

**统一信封（成功）**

~~~json
{
  "v": "1.0",
  "request_id": "req-20261027-000123",
  "ok": true,
  "data": { "...": "工具特定" },
  "meta": { "server_ts_mono_ms": 812345, "latency_ms": 87.4, "perception_profile": "jcr-mmr-002-annot-v1" }
}
~~~

**统一信封（失败）**

~~~json
{
  "v": "1.0",
  "request_id": "req-20261027-000123",
  "ok": false,
  "error": {
    "code": "E_TARGET_NOT_FOUND",
    "message": "front 相机未检出任何候选（已过滤 neg_hit）",
    "retryable": true,
    "details": { "n_candidates": 0, "conf_floor_used": 0.2, "camera": "front" }
  },
  "meta": { "server_ts_mono_ms": 812432, "latency_ms": 91.0 }
}
~~~

**错误码总表**（所有工具共用；工具特定错误码见各节）

| code | 含义 | retryable | Agent 的默认动作 |
|---|---|---|---|
| `E_BAD_REQUEST` | 参数缺失/类型错/未知字段 | false | 修参数一次，仍失败则 ABORT（视为实现 bug） |
| `E_TIMEOUT` | 超过 deadline_ms | true | 重试 1 次（同参数），再失败按工具语义处理 |
| `E_INTERNAL` | 服务内部异常 | true | 重试 1 次，记录堆栈；连续 2 次 ABORT |
| `E_TARGET_NOT_FOUND` | 没有候选目标 | true | 降阈值重试 1 次 → ask_user |
| `E_LOW_CONFIDENCE` | 有候选但最优低于阈值 | true | 重试 1 次 → ask_user |
| `E_AMBIGUOUS_BRAND` | 候选品牌 margin 不足/颜色兜底 | false | 让用户确认或换帧重测 |
| `E_ROBOT_BUSY` | 机器人正在执行其他 episode | true | 等 0.5 s 重试，最多 3 次 |
| `E_ARM_UNAVAILABLE` | 指定臂不可用/已在用 | false | 换另一臂或 ask_user |
| `E_POLICY_UNAVAILABLE` | 策略未加载/崩溃 | true | 重启策略一次，再失败 ABORT |
| `E_EXEC_TIMEOUT` | 执行超过 `execute_timeout_s` | false | 取消 + home + 重试 1 次 |
| `E_VERIFY_FAILED` | 验证未通过（见 verdict） | false | 按 §3.4 恢复表处理 |
| `E_SAFETY_STOP` | 急停/限位/看门狗触发 | false | **立即 ABORT，不自动重试**，要求人工复位 |
| `E_USER_ABORT` | 用户取消 | false | 结束任务，回 home |

> 约定：`retryable=false` 的错误**不允许 Agent 自动重试**，只能走 ask_user 或 ABORT。这防止"检测不到就无限重试"的典型失控。

### 2.2 get_robot_state

**用途**：只读查询机器人状态；监控心跳、判断忙闲、取验证所需的夹爪开度与关节位置。

**JSON Schema**

~~~json
{
  "$id": "jcr-mmr-002.tool.get_robot_state/1",
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "include_last_action": { "type": "boolean", "default": true }
  }
}
~~~

**请求示例**

~~~json
{ "v": "1.0", "request_id": "req-1001", "tool": "get_robot_state",
  "args": { "include_last_action": true } }
~~~

**响应示例**（字段布局来自 `meta/info.json`；数值为示意）

~~~json
{
  "v": "1.0", "request_id": "req-1001", "ok": true,
  "data": {
    "t_mono_ms": 812500,
    "mode": "idle",
    "estop": false,
    "active_episode_id": null,
    "heartbeat_age_ms": 42,
    "state": [0.01, -0.42, 0.15, 0.33, -0.08, 0.22, 0.04,
              0.02, -0.38, 0.11, 0.29, -0.05, 0.19, 0.03,
              0.78, 0.81],
    "last_action": [0.01, -0.42, 0.15, 0.33, -0.08, 0.22, 0.04,
                    0.02, -0.38, 0.11, 0.29, -0.05, 0.19, 0.03,
                    0.78, 0.81],
    "gripper": { "left": { "dim": 14, "value": 0.78, "closed": false },
                 "right": { "dim": 15, "value": 0.81, "closed": false } },
    "joint_limits_ok": true
  },
  "meta": { "server_ts_mono_ms": 812500, "latency_ms": 8.2 }
}
~~~

**错误码**：`E_TIMEOUT`、`E_INTERNAL`、`E_SAFETY_STOP`（如处于急停，正常返回 `estop=true`；通信层失败才报错）。

**实现要点**：读取缓存的最新状态（状态回调写环形缓冲），**不要**在调用时同步读总线，避免 10 Hz 监控把总线拖慢。夹爪 `closed` 判定沿用 `config.yaml`：值 < 0.1 且持续 ≥20 帧（离线定义）→ 在线可先按 <0.1 计"闭合候选"。

### 2.3 detect_targets

**用途**：把自然语言描述 + 品牌提示转成候选目标列表；内部封装两阶段检测（YOLO-World 找瓶 + DINOv2/HSV 认品牌），并做多帧聚合与重复框合并。

**JSON Schema**

~~~json
{
  "$id": "jcr-mmr-002.tool.detect_targets/1",
  "type": "object",
  "additionalProperties": false,
  "required": ["description"],
  "properties": {
    "description":  { "type": "string", "minLength": 3, "maxLength": 200 },
    "brand_hint":   { "type": ["string", "null"],
                      "enum": ["coke", "fanta", "glass", "sprite", null] },
    "camera":       { "type": "string", "enum": ["front"], "default": "front" },
    "conf_floor":   { "type": "number", "minimum": 0.05, "maximum": 0.9, "default": 0.2 },
    "merge_dup_iou":{ "type": "number", "minimum": 0.5, "maximum": 1.0, "default": 0.9 },
    "observation_window_s": { "type": "number", "minimum": 0.6, "maximum": 3.0, "default": 1.5 },
    "min_support_frames":   { "type": "integer", "minimum": 5, "maximum": 75, "default": 15 },
    "include_debug":{ "type": "boolean", "default": false }
  }
}
~~~

参数说明：
- `description`：原样传入的任务文本或子句；用于日志与可选的开放词汇 prompt 扩展。**当前检测器的品牌分类是闭集**（refs 四类），`description` 不会自动学会新品牌（见 §8）。
- `brand_hint`：规则版映射得到的品牌；有 hint 时优先返回该品牌的候选，其他品牌作为 `others` 上下文返回，便于发现"抓错品牌"。
- `conf_floor`：默认 0.2（`config.yaml` 的 `conf: 0.2`）；只允许在"低置信重试"时降到 0.15（下限写死，防止把噪声当目标）。
- `observation_window_s`：观测窗长度（默认 1.5 s），服务端在窗口内以 10–20 Hz 采样、按 track 关联、取簇的中位 bbox、最大 det_conf、最小 margin。**这是观测时间，不是单次计算时间**：每次检测仍是 50–150 ms（待实测），总延迟 ≈ 窗口长度。
- `min_support_frames`：候选在 **25 Hz 原生帧时间轴**上被持续看到的最少帧数（默认 15 帧 = 0.6 s）。在线检测若是 12 Hz，则用 `support_s ≥ 0.6 s` 与 `hit_rounds ≥ ceil(0.6 × detect_hz)` 等价判定；允许中间丢 1 轮。**低支持候选不丢弃**，返回时标 `low_support=true`，由 Agent 的 `select_target` 过滤（§3.5）——感知层不做业务过滤。
- `merge_dup_iou`：合并双 prompt 产生的重复框（HANDOFF §6/§9 已知行为；原始数据里 ep0 fr0 就有 2 个几乎重合的框）。

**请求示例**

~~~json
{ "v": "1.0", "request_id": "req-2001", "tool": "detect_targets",
  "deadline_ms": 5000,
  "args": { "description": "Pick up the clear BE WTR bottle with black text.",
            "brand_hint": "glass", "camera": "front", "conf_floor": 0.2,
            "observation_window_s": 1.5, "min_support_frames": 15,
            "include_debug": false } }
~~~

**响应示例**（bbox/det_conf/margin/y_center 取自 `out/annot_front.jsonl` 的 ep0/fr0 真实检测：同一瓶有 2 个重复框 + 4 个 neg_hit 货架框；support/reach/arm_affinity 为构造示例）

~~~json
{
  "v": "1.0", "request_id": "req-2001", "ok": true,
  "data": {
    "camera": "front",
    "candidates": [
      {
        "candidate_id": "cand-front-glass-0001",
        "brand": "glass", "brand_idx": 2,
        "bbox": [497.1, 161.5, 590.7, 348.4],
        "det_conf": 0.605, "margin": 0.142, "via_color": false,
        "y_center": 255.0,
        "shelf_band": "middle_bottle",
        "support": { "support_frames": 37, "support_s": 1.48, "hit_rounds": 18,
                     "detect_hz": 12.0, "first_seen_t": 812190, "last_seen_t": 813670 },
        "low_support": false,
        "reachable": true, "reach_score": 0.93,
        "arm_affinity": { "left": 0.31, "right": 0.87 },
        "slot": { "cluster_id": 2, "cx": 543.9, "cy": 255.0, "rank": 0 },
        "track_id": 17,
        "t_mono_ms": 812340
      }
    ],
    "others": [],
    "scene": {
      "n_boxes_raw": 6, "n_kept": 1, "n_neg_hit": 4, "n_dup_merged": 1,
      "observation_window_s": 1.5, "detect_hz": 12.0,
      "shelf_bands": { "upper_can": [0, 90], "middle_bottle": [150, 380], "lower": [380, 480] },
      "perception_profile": "jcr-mmr-002-annot-v1",
      "inference_ms_per_frame": 87.4
    }
  },
  "meta": { "server_ts_mono_ms": 812430, "latency_ms": 91.0 }
}
~~~

**错误码**：`E_TARGET_NOT_FOUND`（0 候选）、`E_LOW_CONFIDENCE`（最优 < conf_floor 或 < `min_conf`）、`E_AMBIGUOUS_BRAND`（见下）、`E_TIMEOUT`、`E_INTERNAL`。

**实现要点**
1. 复用 `detector.TwoStageShelfDetector.detect_frame()`（`jcr-mmr-002_agent/offline_annot/detector.py`），其返回字段为 `{xyxy, det_conf, cls_idx, brand, margin, via_color, neg_hit}`；`neg_hit=true` 一律不进 candidates，只计入 scene。
2. 在线用 `stream.py` 的 `track(persist=True)` 拿 `track_id`，或用"中心距 < 20 px 且 IoU > 0.9"的贪心关联；两者都要保证同一瓶跨帧 id 稳定。
3. 品牌歧义判定与离线一致：`margin < 0.05` 或 `via_color=true` → 标 `ambiguous=true`（HANDOFF 的 fanta 风险）。**不要**在工具内偷偷改阈值；阈值在 `config` 的 `agent.min_margin`。
4. 支持帧按 §3.5 定义统计；**不要**在感知层直接丢掉低支持候选——Agent 需要它们做 ask_user 的上下文，也需要统计"该场景是否只有瞬时误检"。
5. 货架带由 `y_center` 与可配置阈值判定（默认 `upper_can=[0,90]`、`middle_bottle=[150,380]`、`lower=[380,480]`，**占位值，需感知章节按实际相机安装确认**）；上层带正是 Lead 在 eps0–7 看到的易拉罐误分类区域（本机子集 fanta 80% 落在这里）。
6. 响应附 `perception_profile`，其值由"权重哈希 + imgsz + conf + iou + refs 目录哈希"生成；**训练/回放/在线三处必须相同**（HANDOFF §7 红线）。

### 2.4 execute_pick

**用途**：以 `target_spec` 为条件启动目标条件策略（MLP 输出动作序列/动作块），异步执行一次抓取；立即返回 episode_id，不阻塞 Agent。

**JSON Schema**

~~~json
{
  "$id": "jcr-mmr-002.tool.execute_pick/1",
  "type": "object",
  "additionalProperties": false,
  "required": ["target_spec", "idempotency_key"],
  "properties": {
    "target_spec": { "$ref": "jcr-mmr-002.spec.target_spec/1" },
    "arm":         { "type": "string", "enum": ["auto", "left", "right"], "default": "auto" },
    "timeout_s":   { "type": "number", "minimum": 5, "maximum": 60, "default": 40 },
    "policy_hint": { "type": ["string", "null"], "enum": ["mlp_target_cond", null] },
    "idempotency_key": { "type": "string", "minLength": 8, "maxLength": 80 }
  }
}
~~~

**请求示例**（target_spec 来自上一条 detect_targets 响应；构造示例）

~~~json
{ "v": "1.0", "request_id": "req-3001", "tool": "execute_pick",
  "deadline_ms": 2000, "idempotency_key": "task-7-attempt-1",
  "args": {
    "target_spec": {
      "spec_id": "spec-20261027-0001",
      "candidate_id": "cand-front-glass-0001",
      "brand": "glass", "brand_idx": 2,
      "bbox": [497.1, 161.5, 590.7, 348.4],
      "camera": "front",
      "slot": { "cluster_id": 2, "cx": 543.9, "cy": 255.0 },
      "shelf_band": "middle_bottle", "reachable": true, "support_frames": 37,
      "det_conf": 0.605, "margin": 0.142,
      "t_detect_mono_ms": 812340,
      "perception_profile": "jcr-mmr-002-annot-v1"
    },
    "arm": "right",
    "timeout_s": 40,
    "policy_hint": "mlp_target_cond"
  } }
~~~

**响应示例**

~~~json
{
  "v": "1.0", "request_id": "req-3001", "ok": true,
  "data": {
    "started": true,
    "episode_id": "exec-20261027-0001",
    "arm": "right",
    "policy": { "name": "mlp_target_cond", "control_hz": 25, "action_h": 25 },
    "t_start_mono_ms": 812600,
    "timeout_s": 40,
    "state_topic": "jcr-mmr-002/exec/exec-20261027-0001/state",
    "heartbeat_topic": "jcr-mmr-002/exec/exec-20261027-0001/heartbeat"
  },
  "meta": { "server_ts_mono_ms": 812600, "latency_ms": 121.5 }
}
~~~

**错误码**：`E_ROBOT_BUSY`、`E_ARM_UNAVAILABLE`、`E_POLICY_UNAVAILABLE`、`E_TARGET_EXPIRED`（target_spec 超过 10 s 或已被消费）、`E_BAD_REQUEST`（bbox 越界/品牌不在枚举）、`E_SAFETY_STOP`。

**实现要点**
- 策略是唯一写动作的组件；`execute_pick` 只做"启动 + 句柄返回"，**不等待完成**。
- `arm="auto"` 时的臂选择**尚未定**（§9.5 Q1）；在定之前建议显式传 `left/right`。
- 策略必须发布心跳（≥10 Hz）与状态（running/finished/aborted/fault）；Agent 的 MONITOR 依赖它们。
- 目标条件是"像素 bbox + 品牌 + slot"，策略如何编码由策略章节定义；Agent 只保证字段不变。

### 2.5 verify_grasp

**用途**：抓取后验证"是否抓对品牌、是否抓空"。三路证据：动作臂腕相机品牌检测（闭合窗口）、货架库存消失、闭合时刻对齐。逻辑直接复用 `qa.py` 的离线判据，保证离线 QA 与在线验证同源。

**JSON Schema**

~~~json
{
  "$id": "jcr-mmr-002.tool.verify_grasp/1",
  "type": "object",
  "additionalProperties": false,
  "required": ["brand", "target_spec", "episode_id"],
  "properties": {
    "brand":        { "type": "string", "enum": ["coke", "fanta", "glass", "sprite"] },
    "target_spec":  { "$ref": "jcr-mmr-002.spec.target_spec/1" },
    "episode_id":   { "type": "string", "minLength": 4 },
    "arm":          { "type": "string", "enum": ["left", "right"] },
    "timeout_s":    { "type": "number", "minimum": 2, "maximum": 15, "default": 8 },
    "wrist_window_frames": { "type": "integer", "minimum": 5, "maximum": 50, "default": 15 }
  }
}
~~~

**请求示例**

~~~json
{ "v": "1.0", "request_id": "req-4001", "tool": "verify_grasp",
  "deadline_ms": 8000,
  "args": { "brand": "glass",
            "target_spec": { "spec_id": "spec-20261027-0001", "brand": "glass",
                             "bbox": [497.1, 161.5, 590.7, 348.4], "camera": "front",
                             "slot": { "cluster_id": 2, "cx": 543.9, "cy": 255.0 },
                             "shelf_band": "middle_bottle", "reachable": true, "support_frames": 37,
                             "candidate_id": "cand-front-glass-0001",
                             "brand_idx": 2, "det_conf": 0.605, "margin": 0.142,
                             "t_detect_mono_ms": 812340,
                             "perception_profile": "jcr-mmr-002-annot-v1" },
            "episode_id": "exec-20261027-0001", "arm": "right",
            "timeout_s": 8 } }
~~~

**响应示例**（数值为构造示例，判据与 `qa.py`/`config.yaml` 一致）

~~~json
{
  "v": "1.0", "request_id": "req-4001", "ok": true,
  "data": {
    "ok": true,
    "verdict": "OK",
    "evidence": {
      "close_frame": 357, "close_t_mono_ms": 831000,
      "wrist": { "camera": "wrist_right", "brand": "glass", "det_conf": 0.64,
                 "margin": 0.19, "frame": 359, "in_window": true },
      "gripper": { "dim": 15, "value": 0.08, "closed": true },
      "shelf": { "slot_present_after": false, "disappeared_brand": "glass",
                 "delta_t_s": 0.42 },
      "timing_ok": true
    },
    "verification_profile": "qa.py:v1(cluster_r=50,loc_r=60,wrist_conf=0.3,drop_tol=[-2.0,2.5])"
  },
  "meta": { "server_ts_mono_ms": 839500, "latency_ms": 1840.0 }
}
~~~

`verdict` 取值与含义：

| verdict | 含义 | 后续 |
|---|---|---|
| `OK` | 腕相机见目标品牌 且 货架 slot 消失 且 时刻窗内 | DONE |
| `WRONG_BRAND` | 腕相机见**其他**品牌，或消失的是其他品牌 | ABORT + ask_user（不自动重试同目标） |
| `EMPTY_GRASP` | 夹爪闭合但腕相机无目标品牌 **且** slot 仍在 | RETRY（重新检测/换候选） |
| `PARTIAL` | 证据互相矛盾（如 slot 消失但腕相机没看到） | ask_user 或人工复核 |
| `UNVERIFIED` | 超时/相机不可用/证据不足 | 降级：人工确认，或按失败处理 |

**错误码**：`E_NO_EXECUTION`（episode 不存在/已结束）、`E_VERIFY_TIMEOUT`、`E_TIMEOUT`、`E_SAFETY_STOP`。

**实现要点**：闭合窗口 ±15 帧（0.6 s）来自 `qa.py`；`wrist_check_conf=0.3` 来自 `config.yaml`；货架 slot 用起始窗口 1.0–3.0 s 的框中心贪心聚类（半径 50 px），终止窗口 -3.0..-1.0 s 判断 60 px 内是否仍有该品牌框。**注意**：wrist 检测只看动作臂，非动作臂可能出现瓶子（HANDOFF §9）。**并且**：验证只看 `target_spec.slot` 对应位置（不是全局品牌计数），因此上层易拉罐误检不会污染"目标瓶消失"判定（§3.5）。

### 2.6 ask_user

**用途**：在无法自动消歧/连续失败时向人求助；只给有限选项，避免开放式问答拖死任务。

**JSON Schema**

~~~json
{
  "$id": "jcr-mmr-002.tool.ask_user/1",
  "type": "object",
  "additionalProperties": false,
  "required": ["question", "options"],
  "properties": {
    "question": { "type": "string", "minLength": 5, "maxLength": 300 },
    "options": {
      "type": "array", "minItems": 2, "maxItems": 4,
      "items": {
        "type": "object", "additionalProperties": false,
        "required": ["id", "label"],
        "properties": {
          "id":    { "type": "string", "enum": ["retry", "retry_low_conf", "pick_other", "skip", "abort"] },
          "label": { "type": "string", "minLength": 1, "maxLength": 60 },
          "description": { "type": "string", "maxLength": 160 }
        }
      }
    },
    "default_option": { "type": "string", "default": "abort" },
    "timeout_s": { "type": "number", "minimum": 5, "maximum": 120, "default": 30 },
    "context": { "type": "array", "items": { "type": "string" }, "maxItems": 8 }
  }
}
~~~

**请求/响应示例**

~~~json
{ "v": "1.0", "request_id": "req-5001", "tool": "ask_user", "deadline_ms": 30000,
  "args": { "question": "检测到 2 个 fanta 候选且品牌余量仅 0.03，无法确定目标，请选择：",
            "options": [
              { "id": "retry", "label": "换个角度重测", "description": "重新采集 1.5 s 观测窗并检测" },
              { "id": "pick_other", "label": "选左边那个", "description": "slot 0（cx≈210）" },
              { "id": "abort", "label": "放弃本次任务" }
            ],
            "default_option": "abort", "timeout_s": 30,
            "context": ["episode 目标：fanta（orange Fanta）",
                        "候选A：cx=210 conf=0.44 margin=0.03",
                        "候选B：cx=512 conf=0.41 margin=0.03"] } }
~~~

~~~json
{ "v": "1.0", "request_id": "req-5001", "ok": true,
  "data": { "choice": "retry", "source": "gui", "elapsed_ms": 4200 },
  "meta": { "server_ts_mono_ms": 900000, "latency_ms": 4200 } }
~~~

**错误码**：`E_TIMEOUT`（超时按 `default_option` 处理，Agent 侧视为用户放弃）、`E_USER_ABORT`。

### 2.7 home_reset

**用途**：恢复位形、退出执行、为下一次抓取做准备。**不参与 25 Hz 控制**，由低层技能执行并保证限位/碰撞安全。

**JSON Schema**

~~~json
{
  "$id": "jcr-mmr-002.tool.home_reset/1",
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "mode": { "type": "string", "enum": ["home", "retract", "fold"], "default": "home" },
    "arm":  { "type": "string", "enum": ["both", "left", "right"], "default": "both" },
    "max_duration_s": { "type": "number", "minimum": 3, "maximum": 30, "default": 10 },
    "idempotency_key": { "type": "string", "minLength": 8, "maxLength": 80 }
  }
}
~~~

**请求/响应示例**（关节值为示意，必须来自标定后的 home 位形）

~~~json
{ "v": "1.0", "request_id": "req-6001", "tool": "home_reset",
  "deadline_ms": 12000, "idempotency_key": "home-7",
  "args": { "mode": "home", "arm": "right", "max_duration_s": 10 } }
~~~

~~~json
{ "v": "1.0", "request_id": "req-6001", "ok": true,
  "data": { "done": true, "arm": "right", "duration_ms": 6100,
            "joints_after": [0.0, -0.30, 0.10, 0.25, -0.05, 0.15, 0.02,
                             0.0, -0.30, 0.10, 0.25, -0.05, 0.15, 0.02,
                             0.90, 0.90] },
  "meta": { "server_ts_mono_ms": 921000, "latency_ms": 6110 } }
~~~

**错误码**：`E_ROBOT_BUSY`（有活跃 episode）、`E_HOME_UNREACHABLE`、`E_SAFETY_STOP`、`E_TIMEOUT`。

**实现要点**：home 位形必须来自机器人配置/标定，**不允许 Agent 凭空生成**；`home_reset` 与 `execute_pick` 互斥；调用前 Agent 必须先 `cancel_execution`（若有）。

### 2.8 cancel_execution

**用途**：安全取消正在执行的 episode（超时、急停前、用户取消）。这是 §2 必需工具之外的补充工具，没有它 MONITOR 的超时分支无法闭环。

**JSON Schema**

~~~json
{
  "$id": "jcr-mmr-002.tool.cancel_execution/1",
  "type": "object",
  "additionalProperties": false,
  "required": ["episode_id", "reason"],
  "properties": {
    "episode_id": { "type": "string", "minLength": 4 },
    "reason": { "type": "string", "enum": ["timeout", "user_abort", "safety_stop", "verify_failed", "policy_fault"] },
    "idempotency_key": { "type": "string", "minLength": 8, "maxLength": 80 }
  }
}
~~~

**响应示例**

~~~json
{ "v": "1.0", "request_id": "req-7001", "ok": true,
  "data": { "canceled": true, "final_state": "aborted", "t_stop_mono_ms": 941200 },
  "meta": { "server_ts_mono_ms": 941210, "latency_ms": 10.0 } }
~~~

**错误码**：`E_NO_EXECUTION`（已结束，幂等成功也可返回 `canceled=false`）、`E_SAFETY_STOP`。

### 2.9 target_spec：目标条件的唯一载体

`target_spec` 是 Agent 与策略之间**唯一**的目标契约，必须在进入 EXECUTE 前冻结。

~~~json
{
  "$id": "jcr-mmr-002.spec.target_spec/1",
  "type": "object",
  "additionalProperties": false,
  "required": ["spec_id", "candidate_id", "brand", "bbox", "camera", "t_detect_mono_ms", "perception_profile"],
  "properties": {
    "spec_id":  { "type": "string", "minLength": 8 },
    "candidate_id": { "type": "string", "minLength": 4 },
    "brand":    { "type": "string", "enum": ["coke", "fanta", "glass", "sprite"] },
    "brand_idx":{ "type": ["integer", "null"], "minimum": 0, "maximum": 3 },
    "bbox":     { "type": "array", "items": { "type": "number" },
                  "minItems": 4, "maxItems": 4 },
    "camera":   { "type": "string", "enum": ["front"] },
    "slot":     { "type": ["object", "null"],
                  "additionalProperties": false,
                  "properties": { "cluster_id": { "type": "integer" },
                                  "cx": { "type": "number" }, "cy": { "type": "number" } } },
    "shelf_band": { "type": "string", "enum": ["upper_can", "middle_bottle", "lower", "unknown"] },
    "reachable": { "type": "boolean" },
    "support_frames": { "type": "integer", "minimum": 0 },
    "det_conf": { "type": "number" },
    "margin":   { "type": "number" },
    "t_detect_mono_ms": { "type": "integer" },
    "perception_profile": { "type": "string" }
  }
}
~~~

**生命周期规则**
1. 只能在 RESOLVE 状态生成；由候选 + 当前帧时间戳构造。
2. **不可变**：执行失败后不允许改 target_spec 里的小数点（否则策略与日志对不上）；重试 = 重新检测 → 新 spec。
3. **10 s 过期**：从 `t_detect_mono_ms` 起算；过期后 `execute_pick` 返回 `E_TARGET_EXPIRED`，必须重测。
4. 消费一次即失效（同一 spec 不能启动第二个 episode）。
5. `home_reset` 或取消执行后，所有 spec 失效。

**坐标系约定**：bbox 是 front 相机像素（640×480，原点左上）；Agent 不做像素→3D 反投影，该转换属于策略/标定层。slot 的 `cx,cy` 也是像素，由检测框中心聚类得到，**不是**货架物理编号（§9.5 Q2）。

### 2.10 工具实现映射（复用现有代码）

| 工具 | 复用/新增 | 具体落点 |
|---|---|---|
| `detect_targets` | 复用 | `TwoStageShelfDetector.detect_frame/detect_batch`（`detector.py`）+ 观测窗多帧聚合 + IoU 去重 + 支持帧/货架带/可达性；`stream.py` 的 `track` 提供 track_id；品牌顺序取 `out/annot_front.brands.json` = [coke, fanta, glass, sprite] |
| `execute_pick` | 新增 | 策略服务（MLP，策略章节）；Agent 只发 spec + 收心跳；`arm` 选择待定 |
| `verify_grasp` | 复用 | `qa.py` 的 `cluster_centers`（50 px）、`present_series`（60 px）、wrist 窗口 ±15 帧、`wrist_check_conf=0.3`、`drop_match_tol_s=[-2.0,2.5]` |
| `get_robot_state` | 新增薄层 | 读机器人状态/动作环形缓冲；16 维布局见 `meta/info.json` |
| `home_reset` | 新增薄层 | 低层技能/控制器；home 位形由标定提供 |
| `ask_user` | 新增 | GUI 或终端；超时默认 abort |
| `perception_profile` | 新增 | 由权重/refs/imgsz/conf/iou 哈希；离线 `annotate.py` 与在线服务共用同一函数 |

---

## 3. 显式状态机

### 3.1 状态图

~~~mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> PARSE: task_received
    PARSE --> SENSE: intent_ok
    PARSE --> ASK_USER: unmapped / ambiguous_instruction
    SENSE --> RESOLVE: candidates_ok
    SENSE --> RETRY: E_TIMEOUT / detector_error
    SENSE --> ASK_USER: target_not_found / low_confidence
    RESOLVE --> EXECUTE: target_spec_ready
    RESOLVE --> ASK_USER: multiple_candidates_tie / brand_ambiguous
    RESOLVE --> SENSE: need_refresh (spec stale)
    ASK_USER --> SENSE: retry
    ASK_USER --> EXECUTE: pick_other (new spec)
    ASK_USER --> ABORT: abort / timeout
    EXECUTE --> MONITOR: started
    EXECUTE --> ABORT: E_ROBOT_BUSY(3x) / E_POLICY_UNAVAILABLE / E_ARM_UNAVAILABLE
    MONITOR --> VERIFY: episode_finished
    MONITOR --> ABORT: heartbeat_gap>1s / exec_timeout / safety_stop
    VERIFY --> DONE: verdict=OK
    VERIFY --> RETRY: EMPTY_GRASP / UNVERIFIED
    VERIFY --> ASK_USER: WRONG_BRAND / PARTIAL
    RETRY --> SENSE: attempts_left / need_redetect
    RETRY --> ASK_USER: attempts_exhausted
    RETRY --> ABORT: task_budget_exceeded
    DONE --> IDLE
    ABORT --> IDLE: home_reset_done
~~~

### 3.2 状态表（含超时/重试/放弃阈值）

| 状态 | 进入条件 | 动作 | 超时 | 重试 | 失败去向 |
|---|---|---|---|---|---|
| `IDLE` | 无任务 | 等任务；可选定时自检 | — | — | — |
| `PARSE` | 收到任务文本 | 规则映射；LLM（可选）解析成 intent；校验品牌枚举 | 2 s（LLM 3 s） | 1（规则兜底） | `ASK_USER` / `ABORT` |
| `SENSE` | intent 有品牌 | 调 `detect_targets`（1.5 s 观测窗、10–20 Hz 采样、统计支持帧）；交给 `select_target` | 5 s | 1（可降 conf_floor 到 0.15 / 扩窗 3 s） | `RETRY` / `ASK_USER` |
| `RESOLVE` | 有候选 | 按 §3.5 硬过滤 + 打分 + top-k；歧义判定；冻结 `target_spec` | 2 s | 0（只重排序） | `ASK_USER` / `SENSE` |
| `EXECUTE` | spec 就绪 | `execute_pick` 启动；校验 episode_id | 2 s | 2（`E_ROBOT_BUSY` 退避 0.5 s） | `ABORT` / `MONITOR` |
| `MONITOR` | episode 已启动 | 10 Hz 读状态/心跳；检查执行时长 | 40 s（=最长 episode 32.6 s + 22.7%） | 0 | `VERIFY` / `ABORT` |
| `VERIFY` | episode 正常结束 | `verify_grasp`（异步轮询 5 Hz） | 8 s | 0（内部重采样） | `DONE` / `RETRY` / `ASK_USER` |
| `RETRY` | 可恢复失败 | 决定换目标/换臂/重测；退避 1 s | 1 s | 最多 2 次/目标（共 3 次尝试） | `SENSE` / `ASK_USER` / `ABORT` |
| `ASK_USER` | 无法自动决策 | 给 2–4 个选项；默认 abort | 30 s | 最多 2 次/任务 | 按选择回 `SENSE`/`EXECUTE`/`ABORT` |
| `DONE` | verdict=OK | 写审计日志；回 IDLE | — | — | — |
| `ABORT` | 预算耗尽/安全/用户取消 | `cancel_execution`（如需）→ `home_reset` → 报告 | home 10 s | 0 | `IDLE` |

**并发与串行约束**：同一机器人同时只允许一个 `EXECUTE`；`VERIFY` 可与下一次 `PARSE` 重叠（验证异步），但下一次 `EXECUTE` 必须等上一次 `VERIFY` 出结论（否则"上一次是否抓空"会污染库存判断）。

### 3.3 迁移守卫（实现时可直接编码）

| 迁移 | 守卫条件 |
|---|---|
| PARSE→SENSE | intent.brand ∈ {coke,fanta,glass,sprite} 且 intent.task_id 非空 |
| SENSE→RESOLVE | candidates 非空 且 (best.det_conf ≥ `agent.min_conf` 或 brand_hint 匹配) |
| RESOLVE→EXECUTE | spec 冻结 且 best 通过 §3.5 的 H1–H5（含 `support_frames ≥ 15`、`shelf_band != upper_can`、`reachable`）且 (best.margin ≥ `agent.min_margin_by_brand` 或 用户已确认) 且 age(spec) < 10 s |
| EXECUTE→MONITOR | 收到 started=true 且 episode_id 非空 |
| MONITOR→VERIFY | 收到 finished（reason=normal）且 elapsed < timeout_s |
| MONITOR→ABORT | 心跳间隔 > 1.0 s 或 elapsed ≥ timeout_s 或 estop=true 或 joint_limits_ok=false |
| VERIFY→DONE | verdict=OK 且 shelf.slot_present_after=false |
| VERIFY→RETRY | verdict ∈ {EMPTY_GRASP, UNVERIFIED} 且 attempts < 3 |
| VERIFY→ASK_USER | verdict ∈ {WRONG_BRAND, PARTIAL}（不自动重试，防止连续抓错） |
| RETRY→ASK_USER | 同一失败分类连续出现 2 次 或 尝试次数达 3 |
| 任意→ABORT | task_budget 超 120 s 或 安全事件 或 用户取消 |
| ABORT→IDLE | home_reset 返回 done=true（若 home 失败，保持 ABORT 并告警，不自动重试） |

> 说明：`min_conf` / `min_margin` 默认值（0.35 / 0.05）需要感知章节用全量数据标定后再定稿；现有子集里 fanta 的 `margin<0.05` 占 49.2%，如果照搬 0.05 会把一半 fanta 候选打成"歧义"，必须用品牌分档阈值（见 §3.4 备注）。

### 3.4 失败分类与恢复表

| # | 失败分类 | 触发判据（可执行） | 典型原因 | 恢复动作 | 最大次数 | 升级/落点 |
|---|---|---|---|---|---|---|
| F1 | **目标不存在** | `detect_targets` 0 候选（conf_floor=0.2） | 目标被挡、品牌未上架、检测漏检（透明玻璃） | 降 conf_floor 到 0.15 重测 1 次（新帧）；仍无则 ask_user 选项 {换个角度重测 / 跳过 / 放弃} | 2 | ASK_USER → ABORT |
| F2 | **多候选** | 同品牌候选 ≥2 且 §3.5 打分分差 < 0.1 | 货架同品牌多瓶、重复框未合干净 | 先按打分 top1；分差 <0.1 时 ask_user 列出 top2 的 slot/cx/conf/support；保留 top-k=3 供重试 | 1 | ASK_USER |
| F3 | **检测置信度低** | 最优 `det_conf < 0.35`（玻璃可降到 0.25） | 透明瓶、反光、曝光漂移、远距离 | 重测（新观测窗）取最大；仍低则 ask_user {降阈值尝试 / 放弃} | 2 | ASK_USER → ABORT |
| F4 | **品牌歧义** | `margin < 0.05` 或 `via_color=true` | fanta/coke 颜色相近、refs 不足、HSV 兜底 | 不直接执行：先 ask_user 确认；若用户确认则把 spec.brand 固定并记录 `user_confirmed=true` | 1 | ASK_USER |
| F4b | **上层易拉罐误分类** | 候选 `shelf_band=upper_can`（默认 y2<90）且任务目标是瓶装饮料 | YOLO-World+DINOv2 把上层易拉罐判成 fanta/sprite（Lead eps0–7；本机 5,167 帧子集 fanta 80% 在上层带、sprite 100%，全量待复算） | §3.5 H3 直接剔除；不消耗重试次数；用户显式要求易拉罐才放开 | 0 | 不进重试，直接选下一候选 |
| F5 | **抓空** | `verify_grasp` verdict=`EMPTY_GRASP` | 目标位置偏差、策略未到位、瓶子被碰倒 | 按 §3.5 恢复顺序：**先换 top-k 第 2 候选（不重测）**→ 再重测重建候选 → 最后 ask_user；退避 1 s | 2 | ASK_USER → ABORT |
| F6 | **抓错品牌** | verdict=`WRONG_BRAND` 或 shelf 消失的是其他品牌 | 检测选错、相邻瓶被带倒、策略抓偏 | **不自动重试同目标**；cancel + home；ask_user {换目标重试 / 人工复位 / 放弃} | 1 | ASK_USER |
| F7 | **执行超时** | elapsed > 40 s 或心跳间隔 > 1 s 或 policy 报 fault | 策略卡住、通信断、机械受阻 | cancel_execution(reason=timeout) → home_reset → 重测重试 1 次 | 2 | ABORT + 告警 |
| F8 | **检测服务错误** | E_TIMEOUT/E_INTERNAL | 进程崩溃、显存不足 | 重试 1 次（同参数）；连续 2 次则 ABORT | 2 | ABORT |
| F9 | **策略不可用** | E_POLICY_UNAVAILABLE | 模型未加载/崩溃 | 重启策略 1 次；仍失败 ABORT | 1 | ABORT |
| F10 | **臂不可用** | E_ARM_UNAVAILABLE | 指定臂故障/占用 | 换另一臂重试（若任务允许）；否则 ask_user | 1 | ASK_USER |
| F11 | **安全事件** | E_SAFETY_STOP / estop / 关节越界 | 碰撞、限位、看门狗 | **立即 ABORT**；不自动重试；home 仅在安全后执行 | 0 | 人工复位 |
| F12 | **用户取消** | E_USER_ABORT / ask_user 超时 | 人为干预 | cancel → home → 记录 | 0 | IDLE |

**阈值备注（重要，避免拍脑袋）**
- `min_conf=0.35`：现有子集保留框 p5=0.228、p50=0.539，0.35 大致落在 p20–p30（未精算），会把一部分真实瓶打成低置信；玻璃任务依赖降低阈值。**最终值必须由感知章节按品牌给出**（建议配置成 `min_conf_by_brand`）。
- `min_margin=0.05`：沿用 `detector.MARGIN` 与 HANDOFF；但 fanta 子集 49.2% 的框低于它，直接套用会让 fanta 大量进 ASK_USER。**根因主要是上层易拉罐误分类**（本机 5,167 帧子集：fanta 框 80% 在上层带、margin 中位 0.03；中层 fanta 框 margin 中位 0.149；全量待复算）。因此先用 §3.5 的 shelf_band 硬过滤，再谈阈值；过滤后 fanta 的有效歧义率需要重算，不能继续引用 49.2%。
- **重试不是免费的**：每次重试 = 27–33 s 执行 + 验证 2–8 s；3 次尝试接近 2 分钟。因此必须有 `task_budget_s=120` 硬上限，超限直接 ABORT，不许无限试。

### 3.5 目标选择与消歧规则（`select_target`，可执行）

> **依据（Lead 补充的感知事实）**：本机在 eps0–7 标注上发现，YOLO-World+DINOv2 会把**上层货架的易拉罐**误分为 fanta（bbox `y1≈0, y2≈60`，y 中心≈30，conf≈0.5，常只持续 2–3 帧），而**瓶装饮料在中层（y≈160–350）**。本机在现有 5,167 帧子集上复核（**全量 38,067 帧尚未重跑，以下比例待复算**），分布特征与之一致：fanta 保留框 **80.0% 位于 y2<80 的上层带**（上层带内：y 中心中位 30.1、det_conf 0.508、margin 0.03；全部 fanta 框中位 conf 0.492/margin 0.051），sprite 的 18 个框全部在上层带；glass 0%、coke 8.2% 在上层；中层 fanta 框的 margin 中位为 0.149。→ **候选必须带位置/支持帧/可达性信息，选择必须"先硬过滤、再打分、留 top-k"。**

#### 3.5.1 输入与输出

- 输入：`candidates`（`detect_targets` 返回，含 `y_center/shelf_band/support/reachable/arm_affinity/ambiguous`）、`target_brand`、`idle_arm`（由 `get_robot_state` 判断当前空闲臂，未标定时可置 `unknown`）、Agent 配置。
- 输出：`ranked_ok`（通过硬过滤、按分数降序、最多 `top_k_candidates=3` 个）、`rejected`（每个带剔除原因）、`decision ∈ {use_best, ask_user, retry_observe, abort}`。
- 约束：`select_target` 是**纯函数**（无副作用、无 IO），便于用回放数据做单元测试。

#### 3.5.2 硬过滤（顺序固定，任一不通过即剔除并记录原因）

| 过滤 | 条件 | 不通过时的处理 |
|---|---|---|
| H1 品牌 | `candidate.brand == target_brand` | 其他品牌放 `others`，仅作"是否抓错"的上下文 |
| H2 支持帧 | `support.support_frames ≥ min_support_frames`（默认 15 = 0.6 s @25 Hz）且 `support.support_s ≥ 0.6` | 标 `reject:low_support`；**不丢**，留给 ask_user/扩窗重测 |
| H3 货架带 | `shelf_band != "upper_can"`（瓶装任务；默认 `allow_upper_can=false`） | 标 `reject:upper_band`；**默认永不自动选择**（这是对"上层易拉罐误分类"的硬防线） |
| H4 可达性 | `reachable == true`（y 在可工作区间、bbox 宽高在合理范围） | 标 `reject:unreachable` |
| H5 歧义 | `ambiguous == false`（`margin ≥ min_margin_by_brand` 且 `via_color=false`）或 `user_confirmed` | 标 `reject:ambiguous`；进 ask_user 候选池 |

> H2 的 15 帧是**原生 25 Hz 帧时间轴**上的持续可见帧数，不是在线检测轮数。在线检测若为 `detect_hz`（10–20），等价判据是 `support_s ≥ 0.6` 且 `hit_rounds ≥ ceil(0.6 × detect_hz)`，中间允许丢 1 轮。这个换算必须写死在 `perception.py` 里，避免"检测降频后 15 帧变 0.75 s"的隐性漂移。

#### 3.5.3 打分（仅对通过 H1–H5 的候选）

~~~text
support_score = min(support_frames, 75) / 75
reach_score   = clamp(1 - |y_center - reach_y_mid| / reach_y_half, 0, 1)
arm_score     = clamp(1 - |cx - idle_arm_x| / image_w, 0, 1)
score = 0.45*det_conf
      + 0.25*support_score
      + 0.20*reach_score
      + 0.10*arm_score
      - 0.30*(shelf_band != "middle_bottle")     # 非中层带惩罚：上层罐 / 下层杂物
      - 0.20*via_color                            # 颜色兜底惩罚
~~~

- 权重、`reach_y_mid/reach_y_half`、`idle_arm_x` 全部进配置（§9.2），默认值是初始建议，上线前用离线标注回放调一轮。
- `idle_arm_x` 未标定时不要猜：用 `arm_affinity` 的启发式（图像左右半区）并把 `arm_affinity_source="heuristic"` 写进日志；标定后改为真实末端投影。

#### 3.5.4 歧义判定

- `ranked_ok` 为空 → 恢复顺序 R1（见 3.5.5）。
- top1 与 top2 分差 < 0.1 → 默认 `ask_user`，展示 top2 的 `slot/cx/conf/support/shelf_band`；若 `unattended=true`（无人值守），执行"**先试最近候选**"：只试 top1 一次，失败立即 ask_user / abort，**不自动试 top2**（避免连续抓错）。
- 分差 ≥ 0.1 → `use_best`，冻结 `target_spec`。

#### 3.5.5 失败恢复顺序（与 §3.4 F5/F6 配套）

1. **先换候选，不重测**：`EMPTY_GRASP` 时取 `ranked_ok[1]`（同一次观测的 top-k 第 2 个）执行；省一次 1.5 s 观测窗，且能覆盖"目标位置偏一点/被邻瓶挡住"的情况。
2. **top-k 用尽 → 重测重建候选**：重新调 `detect_targets`（新观测窗，旧 spec 作废）；若 best 变化，日志记 `candidate_changed=true`（提示目标被移动或上次选错）。
3. **扩窗一次**：若 H2 把所有候选都滤掉，把 `observation_window_s` 从 1.5 s 提到 3.0 s 重测一次；仍全是低支持 → 第 4 步。
4. **问人**：`ask_user` 选项 {试低支持候选 / 换目标 / 人工复位 / 放弃}；只有用户选"试低支持"才允许越过 H2（以及 H3，如果用户明确说"就是要上层那个"），日志记 `user_override=true`。
5. **永不自动试上层带**：任何自动路径都不把 `shelf_band=upper_can` 的候选放进执行；这是硬约束，不是打分偏好。
6. **抓错品牌（WRONG_BRAND）不继续换候选**：先 `cancel_execution` + `home_reset` + ask_user；因为错抓已经改变货架状态，继续换候选会让库存验证失真。
7. **预算闸门**：1–4 合计仍受 `max_attempts_per_target=3` 与 `task_budget_s=120` 约束，超限 ABORT。

#### 3.5.6 真实数据对照（本机 5,167 帧子集；全量待复算）

| 候选类型 | 本机观测 | 通过 H2? | 通过 H3? | select_target 行为 |
|---|---|---|---|---|
| 中层玻璃瓶（ep0 真实例） | y 中心 255.0、det_conf 0.605、margin 0.142、37 帧 | 是 | 是（middle_bottle） | 通过 → use_best |
| 上层易拉罐（Lead eps0–7） | y 中心≈30、y2≈60、conf≈0.5、仅 2–3 帧 | 否 | 否 | H2+H3 剔除，不执行、不重试 |
| 上层 fanta 误检（本机子集，占 fanta 框 80%） | 上层带内 y 中心中位 30.1、conf 0.508、margin 0.03 | 多数否 | 否 | 双层剔除；不进入 ask_user 的"可执行"池，仅作 context |
| 中层 fanta 真瓶（本机子集，229 框） | conf 中位 0.282、margin 中位 0.149 | 视簇而定 | 是 | 通过过滤；conf 偏低 → 可能走 F3 重测/问人 |
| 低支持短簇（任意） | support_frames < 15 | 否 | — | 扩窗重测一次，仍低 → 问人 |

#### 3.5.7 伪代码（可直接落到 `select_target()`）

~~~python
def select_target(cands, brand, idle_arm, cfg):
    ok, rejected = [], []
    for c in cands:
        if c.brand != brand:
            rejected.append((c, "other_brand")); continue
        if c.support.support_frames < cfg.min_support_frames or c.support.support_s < 0.6:
            rejected.append((c, "low_support")); continue
        if c.shelf_band == "upper_can" and not cfg.allow_upper_can:
            rejected.append((c, "upper_band")); continue
        if not c.reachable:
            rejected.append((c, "unreachable")); continue
        if c.ambiguous and not c.user_confirmed:
            rejected.append((c, "ambiguous")); continue
        ok.append((score(c, idle_arm, cfg), c))

    ok.sort(key=lambda x: -x[0])
    topk = [c for _, c in ok[: cfg.top_k_candidates]]
    if not topk:
        return Select(decision="retry_observe", rejected=rejected, topk=[])
    gap = (ok[0][0] - ok[1][0]) if len(ok) > 1 else 1.0
    if len(ok) > 1 and gap < 0.1:
        return Select(decision="ask_user", topk=topk, rejected=rejected,
                      reason="ambiguous_rank", gap=gap)
    return Select(decision="use_best", topk=topk, rejected=rejected, best=topk[0])
~~~

---

### 3.6 重试预算公式

~~~
attempts_per_target = 3            # 1 次初始 + 2 次重试
max_ask_user_per_task = 2
task_budget_s = 120                # 硬上限
execute_timeout_s = 40             # > 最长示教 32.6 s
verify_timeout_s = 8
sense_timeout_s = 5
retry_backoff_s = 1

# 理论最坏路径（全部超时）：
worst_case_s ≈ 3*(40 + 8) + 2*ask_user_timeout + home_reset*2
             = 144 + 60 + 20 = 224 s  > 120 s → 由 task_budget 提前截断
~~~

结论：**task_budget 是最终闸门**；状态机在每个状态入口检查 `elapsed_task > task_budget_s` 就转 ABORT，而不是等状态自己超时。

### 3.7 日志与可观测性（审计字段）

每次任务写一条 JSONL（`jcr-mmr-002_agent/logs/agent_runs.jsonl`，新文件，不改现有产物）：

~~~json
{
  "task_id": "task-20261027-0007",
  "task_text": "Pick up the dark Coca-Cola bottle with the red label.",
  "parse": { "mode": "rule", "brand": "coke", "task_id": 1 },
  "attempts": [
    { "n": 1, "candidate_id": "cand-front-coke-0003", "det_conf": 0.71, "margin": 0.11,
      "spec_id": "spec-...", "episode_id": "exec-...", "arm": "right",
      "verdict": "EMPTY_GRASP", "evidence": { "...": "..." }, "t": 812600 }
  ],
  "final": { "status": "ABORT", "reason": "attempts_exhausted", "elapsed_s": 96.4 },
  "perception_profile": "jcr-mmr-002-annot-v1",
  "agent_version": "agent-0.1.0"
}
~~~

必须字段：`task_id/task_text/parse/attempts[].verdict/final.status/final.reason/perception_profile/agent_version`。没有这些字段，后续无法做失败归因，也无法和离线 `qa_report.json` 对齐。

---

## 4. 提示词与规则兜底

### 4.1 第一阶段到底要不要 LLM

**结论：第一阶段不用。** 理由：

1. **任务集合是闭集且只有 4 条**，规则映射 4/4 覆盖（本机已用 63 条 episode 的 `tasks` 验证，见 §4.5），LLM 在这里只增加故障面。
2. **LLM 不能替代感知**：品牌判定来自 refs/DINOv2，不是语言模型；LLM 看到的是候选列表，不是像素（若把图像给 VLM，延迟和不可控性都会上升）。
3. **LLM 的输出必须经过状态机二次校验**，否则一次幻觉 `execute_pick` 就可能让机械臂抓错；校验成本接近规则版。
4. **延迟预算**：Agent 决策 0.5–1 Hz，LLM 单次 0.5–3 s 已占满一个周期；本地 VLM 在 Thor 上的实际延迟**未实测**，不能作为第一阶段依赖。

**LLM 的可插拔使用条件**（满足任一才启用）：指令超出 4 条模板（如"把可乐和雪碧都拿下来"）、需要多步组合、需要向用户解释/澄清、需要把新品牌描述映射到 refs（仍需人工加 refs）。启用时 LLM 只负责 `PARSE` 与"下一步调用哪个只读工具"，**不直接产出 execute_pick 参数**（target_spec 必须来自检测器，见 §4.4）。

### 4.2 系统提示词骨架（启用 LLM 时）

~~~text
你是 JCR-MMR-002 双臂货架取物机器人的任务编排器。你只做四件事：
(1) 把用户指令解析成品牌与目标描述；
(2) 在给定候选列表时选择最符合指令的候选；
(3) 决定下一步调用哪个只读工具（detect_targets / ask_user）；
(4) 用一句话向用户说明当前判断。

【硬约束】
- 只输出一个 JSON 对象；不要 markdown、不要代码块、不要解释性前后缀。
- 品牌只能是 coke / fanta / glass / sprite 之一；无法确定时用 ask_user，禁止猜测。
- 候选带 shelf_band / support_frames / reachable；support_frames<15 或 shelf_band=upper_can 的候选不得选择（用户明确要求易拉罐除外）。选择由状态机的 select_target 执行，你只负责解释与提问。
- 不得输出关节角、速度、力矩、夹爪开度等控制量；不得写 Python/伪代码。
- 不得发明 bbox、置信度、slot、episode_id；这些只能来自工具返回。
- 每次只允许一个工具调用；execute_pick / verify_grasp / home_reset 由状态机调用，你无权直接调用。
- 若工具返回 ok=false，按错误码决定 retry/ask_user/abort，不要重复同样的失败调用超过 1 次。
- 输出必须满足给定 JSON Schema；多余字段一律视为错误。

【当前上下文】
- 机器人：JCR-MMR-002 双臂，16 维 state/action（左臂 7、右臂 7、左夹爪 14、右夹爪 15）。
- 货架：固定 4 种瓶装饮料；目标品牌由任务文本决定。
- 已知风险：透明玻璃瓶置信度偏低；fanta 与 coke 颜色相近，margin 可能 <0.05。
- 货架分带：上层是易拉罐（常被 YOLO-World+DINOv2 误判成 fanta/sprite），瓶装饮料在中层 y≈160–350；选目标必须先按货架带与支持帧过滤（见设计文档 §3.5）。

【输出】严格按 schema 输出一个 JSON 对象。
~~~

**少样本示例（放在 system 之后、user 之前）**：给 2 个例子即可，一个正常（glass）、一个歧义（fanta），覆盖"不猜"和"ask_user"两种行为。示例中的数字要标注"示例"，避免模型把示例当实时数据。

### 4.3 严格 JSON 输出 schema（AgentDecision）

~~~json
{
  "$id": "jcr-mmr-002.agent.decision/1",
  "type": "object",
  "additionalProperties": false,
  "required": ["decision", "tool_call", "speak", "confidence", "reason"],
  "properties": {
    "decision": {
      "type": "string",
      "enum": ["call_tool", "ask_user", "finish", "abort"]
    },
    "tool_call": {
      "type": ["object", "null"],
      "additionalProperties": false,
      "required": ["name", "args"],
      "properties": {
        "name": { "type": "string", "enum": ["detect_targets", "ask_user"] },
        "args": { "type": "object" }
      }
    },
    "speak":     { "type": "string", "maxLength": 200 },
    "confidence":{ "type": "number", "minimum": 0, "maximum": 1 },
    "reason":    { "type": "string", "maxLength": 300 }
  }
}
~~~

**示例输出（正常路径）**

~~~json
{
  "decision": "call_tool",
  "tool_call": {
    "name": "detect_targets",
    "args": { "description": "Pick up the clear BE WTR bottle with black text.",
              "brand_hint": "glass", "camera": "front" }
  },
  "speak": "目标为透明 BE WTR 瓶，先检测货架候选。",
  "confidence": 0.92,
  "reason": "任务文本含 'BE WTR'，规则映射为 glass；尚未有候选，必须先检测。"
}
~~~

**示例输出（歧义路径）**

~~~json
{
  "decision": "ask_user",
  "tool_call": {
    "name": "ask_user",
    "args": {
      "question": "两个 fanta 候选的品牌余量都只有 0.03，选哪一个？",
      "options": [
        { "id": "pick_other", "label": "左边（cx≈210）" },
        { "id": "pick_other", "label": "右边（cx≈512）" },
        { "id": "retry", "label": "重测一次" },
        { "id": "abort", "label": "放弃" }
      ],
      "default_option": "abort"
    }
  },
  "speak": "两个候选无法区分，需要你确认。",
  "confidence": 0.35,
  "reason": "margin=0.03 < 0.05，且颜色兜底；按硬约束不得猜测。"
}
~~~

> 注意：`ask_user` 选项 id 的枚举里 `pick_other` 需要附带具体候选标识，否则状态机无法知道选哪个。实现时在 `args` 里加 `candidate_id` 字段，或在 `context` 里给出候选编号；schema 的 `options.items` 允许扩展 `candidate_id`（见 §2.6 的扩展位，定稿前统一）。

### 4.4 LLM 输出的校验、修复与降级

~~~text
LLM 原始文本
  │ 1. JSON.parse 失败？ ──是──▶ 修复提示（原样返回+错误位置，最多 1 次） ──仍失败──▶ 规则版
  │ 2. 不符合 decision schema？ ──是──▶ 同上
  │ 3. tool name 不在白名单？ ──是──▶ 拒绝，规则版
  │ 4. args 不符合该工具 schema？ ──是──▶ 拒绝，规则版
  │ 5. 交叉校验：brand ∈ 枚举；bbox 越界；不得携带控制量字段
  │ 6. 通过 ──▶ 交给状态机执行（仍受状态机守卫与超时约束；候选选择由 §3.5 select_target 完成，LLM 不直接挑 bbox）
  ▼
规则版兜底（永远不会失败，最坏是 ask_user）
~~~

**关键原则：LLM 不能直接构造 target_spec 或 execute_pick 参数。** 即使 LLM 想"直接执行"，也必须先经过 `detect_targets` 返回候选，由状态机冻结 spec。这样"语言幻觉"最坏只会导致一次无效检测，不会直接驱动机械臂。

### 4.5 规则版兜底（来自 `config.yaml`，已核对）

`offline_annot/config.yaml` 已有：

~~~yaml
brands: [coke, fanta, glass, sprite]
task_brand_rules:
  "BE WTR": glass
  "Coca-Cola": coke
  "Fanta": fanta
  "Sprite": sprite
~~~

**映射算法**（与 `common.py` 的 `task_to_brand` 相同，大小写不敏感子串）：

~~~python
def task_to_brand(task_text: str, rules: dict[str, str]) -> str:
    low = task_text.lower()
    hits = [b for k, b in rules.items() if k.lower() in low]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        raise ParseError("E_PARSE_FAILED")
    raise ParseError("E_PARSE_AMBIGUOUS")  # 规则设计错误，应在启动时发现
~~~

**本机核对结果**（读 63 条 episode 的 `tasks[0]` 跑上述逻辑）：4 条任务文本全部唯一命中，映射为 glass / coke / fanta / sprite，**63/63 无未命中、无冲突**。任务文本与 episode 的对应关系：

| 任务文本 | 品牌 | 右臂 episode | 左臂 episode |
|---|---|---|---|
| Pick up the clear BE WTR bottle with black text. | glass | 0–7 | 32–39 |
| Pick up the dark Coca-Cola bottle with the red label. | coke | 8–15 | 40–47 |
| Pick up the orange Fanta bottle with the orange label. | fanta | 16–23 | 48–54 |
| Pick up the green Sprite bottle with the green label. | sprite | 24–31 | 55–62 |

> **重要提醒**：上表的"右臂/左臂"是**数据采集时的臂**，不是任务语义。新指令里没有臂信息（§9.5 Q1）。规则版只映射品牌，不映射臂。

**启动自检**（Agent 进程启动时执行，失败即拒绝启动）：
1. 4 条任务文本各自唯一命中；
2. 规则 key 之间不存在一个 key 是另一个 key 的子串且指向不同品牌；
3. 映射结果 ∈ `brands`；
4. 检测器的 `out/annot_*.brands.json` 顺序与 `brands` 一致（否则 brand_idx 错位，会把 coke 当 sprite）。

### 4.6 LLM 安全护栏（启用时）

| 护栏 | 规则 |
|---|---|
| 工具白名单 | LLM 只能调用 `detect_targets` / `ask_user`；其余工具由状态机调用 |
| 输出长度 | response ≤ 800 tokens；`speak` ≤ 200 字符 |
| 温度/采样 | temperature=0（或 ≤0.2），不允许随机性导致重试不一致 |
| 超时 | 3 s；超时直接走规则版，不重试 LLM |
| 输入最小化 | 只给候选摘要（brand/conf/margin/slot），不给原始图像；避免 VLM 延迟与不可控 |
| 输出审计 | 原始文本 + 校验结果写日志；解析失败不得静默降级 |
| 循环保护 | 连续 3 次相同工具+参数调用 → 强制转 ask_user |
| 禁止项 | 代码、关节值、URL、文件路径、系统命令 |

---

## 5. 延迟与算力预算（Jetson Thor）

### 5.1 原则

- **控制环优先**：25 Hz 策略的 40 ms 预算是硬约束，感知/Agent 的任何抖动都不能让它掉帧。做法是进程隔离 + 优先级 + 不共享 GIL。
- **不改变离线/在线一致性**：检测参数（imgsz=1280、conf=0.2、iou=0.5、refs 版本）一旦定稿，在线必须相同（HANDOFF §7）。算力不够时**降检测频率，不降 imgsz**——降 imgsz 会让在线特征和离线训练特征漂移。
- **所有 Thor 数字待实测**：本机是 Windows、无 GPU、无 torch，无法给出 Thor 延迟。下表是"预算"，不是"实测"。上机后必须跑 §5.2 的 benchmark，并回填真实值。

### 5.2 时间/算力预算表

| 环节 | 频率 | 单次预算 p95 | 依据 | 超预算的处置 |
|---|---|---|---|---|
| Policy 推理 + 下发 | 25 Hz | 40 ms/步（含推理与通信） | 数据集 25 fps；动作块方式下块内批量算 | 低层 watchdog 降速/停车；策略须能报"掉拍" |
| front 检测（单帧） | 10–20 Hz | 50–150 ms（待实测；桌面 GPU 口径 20–60 fps） | `HANDOFF.md` §4 | 降观测窗采样率/窗口（1.5→1.0 s）或降频；**不降 imgsz** |
| detect_targets（1.5 s 观测窗） | SENSE 一次 | 2,000 ms | 窗口是观测时间；检测计算 = 10–20 Hz × 单帧 50–150 ms（待实测） | 扩窗重试/降低采样率；**不降 imgsz**；同观测的 top-k 可直接换候选，免重测 |
| wrist 检测（单帧） | 25 Hz（仅闭合窗口） | 50–150 ms | 窗口 `-1.0..+1.5 s` ≈ 63 帧 | 只抽 10–15 帧，足够判品牌 |
| verify_grasp（总） | VERIFY 一次 | 2,000 ms | 腕部 10–15 帧 + 货架前后窗口 + 状态读取 | 异步继续，超 8 s 判 UNVERIFIED |
| execute_pick 启动 | EXECUTE 一次 | 200 ms（策略已热） | 加载/重启冷启动可能 5–30 s（待实测） | 冷启动期间状态机等待，不重试 |
| get_robot_state | 10 Hz | 50 ms | 共享内存/DDS 本地读 | 丢一次不致命，连续 3 次告警 |
| ask_user | 事件 | 人时（默认 30 s 超时） | — | 超时走 default_option |
| Agent 决策（单次） | 0.5–1 Hz | 2,000 ms | 含 1 次检测重试 | 超时进入兜底分支 |
| LLM（可选） | PARSE/RESOLVE | 3,000 ms 超时 | 未实测；本地 VLM 型号未定 | 超时/失败 → 规则版 |

**粗略算力账（用于选型，不是精确测量）**：
- 检测是主要开销：yolov8m@1280 单帧 + DINOv2-small 对 ≤8 个裁剪。桌面 GPU 上整条流水线 20–60 fps（HANDOFF 口径），即单帧 17–50 ms；Thor 的 GPU 性能/功耗模式未知，**按 2–5 倍保守预留**，预算 50–150 ms/帧。
- 策略 MLP 参数量远小于检测器，单步推理应在亚毫秒到几毫秒量级（待实测），相对检测可忽略。
- 可选 VLM 是最大不确定项：若上本地 3B 级 VLM，显存/延迟必须实测；**本设计不把它放在关键路径**。

### 5.3 部署形态建议（Thor 上）

~~~text
┌─────────────────────── Jetson Thor ───────────────────────┐
│ 进程 A：robot driver（实时，25 Hz 写关节目标；最高优先级）   │
│ 进程 B：perception service（10–20 Hz front；事件窗 wrist）  │
│ 进程 C：policy service（25 Hz 推理线程 + 10 Hz 心跳线程）   │
│ 进程 D：agent service（0.5–1 Hz 决策；10 Hz 只读监控）      │
│ 进程 E（可选）：llm service（按需加载；不常驻关键路径）      │
└───────────────────────────────────────────────────────────┘
通信：共享内存/本地 socket；机器人状态单向广播；工具调用请求-响应。
GPU：检测与策略共卡时，用 CUDA stream 隔离 + 检测限速；检测排队超过 2 帧就丢帧，绝不阻塞策略。
~~~

**部署红线**：
1. Agent 与策略**不同进程**：Agent 崩溃/GC 停顿不影响控制环。
2. 检测帧队列有界（≤2），满了丢旧帧；货架静态，丢帧无害。
3. 策略心跳独立于推理线程（推理卡住也能报心跳？不行——心跳应由看门狗监控推理线程，见策略章节；Agent 只消费"最后心跳时间"）。
4. 日志异步写（独立线程/队列），避免磁盘 IO 阻塞决策。

### 5.4 异步验证的边界

- `verify_grasp` 可以与下一次 `PARSE` 并行，但**不能**与下一次 `EXECUTE` 并行（库存判断需要上一次结果落定）。
- 验证里的货架检查天然滞后：`config.yaml` 的结束窗口是 `-3.0..-1.0 s`（episode 末尾相对），在线无法等 episode 结束才判；在线实现改为"抓取结束后 2.5 s 内"检查 slot（对应 `drop_match_tol_s` 的 +2.5 s 上界），并在最长 8 s 内给结论。
- 验证失败的证据（腕部帧、货架前后帧）必须落盘/入日志，便于人工复核（复用 `qa.py` 的复核图思路，但不改其产物）。

### 5.5 上机验收门槛（待实测后填写）

| 指标 | 门槛 | 测量方法 |
|---|---|---|
| detect_targets p95 | ≤ 500 ms | 200 次预热后连测，batch=1，imgsz 1280 |
| verify_grasp p95 | ≤ 2,000 ms | 回放 20 条 episode 的闭合窗口 |
| Agent 单次决策 p95 | ≤ 2,000 ms | 含 1 次检测的端到端 |
| 策略掉拍率 | 0（25 Hz 周期误差 > 5 ms 计掉拍） | 策略侧打点 |
| 并发压测 | 检测 10 Hz + 策略 25 Hz 同时跑 5 分钟，策略不掉拍 | tegrastats + 策略打点 |
| 内存 | 检测/策略常驻；可选 LLM 按需加载不 OOM | tegrastats 峰值 |

若达不到：先降检测频率/聚合帧数，再考虑把检测挪到独立加速器/量化；**不要**改 imgsz（破坏一致性红线）。

---

## 6. 与 SayCan / Code as Policies / Inner Monologue / VoxPoser / RoboAgent 等对照

> 外部链接均为 arXiv 摘要页，2026-10-27 用 web_fetch 核对过标题/摘要；一句话差异是我对论文机制的概括，不是论文原话。

### 6.1 对照表

| 工作 | 核心机制（一句） | 可借鉴 | 本方案不采用/差异 | 链接 |
|---|---|---|---|---|
| **SayCan**（Ahn et al., 2022） | LLM 对候选技能打分，再乘以学到的 affordance value function，选"语言上合理且当前可执行"的技能 | "技能集合 + 可执行性接地"的分层思想；语言只做选择，不做控制 | 不训练 value function；用检测器候选 + 规则/验证代替 affordance 打分 | https://arxiv.org/abs/2204.01691 |
| **Code as Policies**（Liang et al., 2022） | LLM 直接生成 Python 策略代码，调用感知/控制原语 API，few-shot 组合 | "工具即 API、LLM 编排"的接口设计 | 不允许 LLM 写代码/自由组合；只允许受限 JSON 工具调用，安全与可复现性优先 | https://arxiv.org/abs/2209.07753 |
| **Inner Monologue**（Huang et al., 2022） | 用成功检测器、场景描述、人类反馈形成文本反馈，LLM 闭环重规划 | 闭环反馈驱动重试；失败要"看见"再决策 | 反馈不是自然语言，而是结构化 JSON 证据（腕部检测/库存/时刻）；重试由状态机决定，LLM 不重规划 | https://arxiv.org/abs/2207.05608 |
| **VoxPoser**（Huang et al., 2023） | LLM 写代码调用 VLM 组合 3D value map，运动规划生成稠密 6-DoF 轨迹 | "语言→空间约束"的思路；本方案用检测 bbox/slot 承担空间约束 | 不做在线 VLM/3D 重建/轨迹优化；运动由示教训练的策略给出 | https://arxiv.org/abs/2307.05973 |
| **RoboAgent**（Bharadhwaj et al., 2023） | 语义增广 + 动作块（MT-ACT）在有限数据上训练多任务策略 | 动作块表示；有限数据下的数据效率思路 | 我们保留显式 Agent 层；暂未做语义增广（数据侧后续可加） | https://arxiv.org/abs/2309.01918 |
| **ReAct**（Yao et al., 2022） | 推理轨迹与工具动作交替，观察结果再推理 | 工具调用 + 观察循环；错误码驱动下一步 | 不把自由文本推理当控制依据；状态机是权威 | https://arxiv.org/abs/2210.03629 |
| **YOLO-World**（Cheng et al., 2024） | 开放词汇实时检测（RepVL-PAN + 区域-文本对比），零样本 | 本方案检测基座；实时性适合机器人 | 零样本检测≠品牌分类；保留 DINOv2 参考图 + HSV 二阶段（现有实现） | https://arxiv.org/abs/2401.17270 |
| **DINOv2**（Oquab et al., 2023） | 自监督通用视觉特征，无需微调即可迁移 | 参考图品牌匹配的特征来源 | 不做在线微调；refs 由人工维护 | https://arxiv.org/abs/2304.07193 |
| **RT-2**（Brohan et al., 2023） | VLM 与机器人轨迹联合微调，动作表示为文本 token，端到端 | 作为"蒸馏 VLA"路线的参照系 | 本方案不端到端；Agent 只做高层编排 | https://arxiv.org/abs/2307.15818 |
| **OpenVLA**（Kim et al., 2024） | 7B 开源 VLA，在 97 万真实机器人轨迹上预训练，可微调 | 同上；也是"是否值得上 VLA"的参照 | 算力/数据/部署成本高；JCR-MMR-002 当前 63 episodes 更适合小策略 + Agent | https://arxiv.org/abs/2406.09246 |

### 6.2 逐条说明本方案的位置

**SayCan 式"技能选择"是本方案的骨架，但接地方式不同。** SayCan 用学习到的 value function 判断技能在当前场景是否可行；JCR-MMR-002 没有可训练的价值函数，也不该为了 4 个 SKU 去训一个。我们把"可行性"拆成：检测器给出候选（能不能看见）+ 状态机守卫（能不能执行）+ 验证器（做没做成）。

**Code as Policies 的接口思想被采用，代码生成被拒绝。** CaP 的表达力来自"LLM 写任意策略代码"，代价是难以静态校验、失败难复现。JCR-MMR-002 是双臂、有物理风险、还要和离线特征对齐，因此把工具面收窄成 6 个固定 JSON 工具，LLM 只填参数。表达力换安全性与可审计性——这是本方案最重要的取舍之一。

**Inner Monologue 的"反馈闭环"被结构化。** Inner Monologue 让 LLM 读自然语言反馈再规划；我们把反馈固化成 `verify_grasp` 的 verdict + evidence（腕部品牌、货架 slot、时刻），由状态机按失败分类表处理。好处是离线 `qa.py` 与在线验证同源、可回归测试；代价是遇到表外的新失败模式时不会"创造性地"恢复，只能 ask_user。

**VoxPoser 的"语言→空间约束"被简化成检测框。** VoxPoser 需要 VLM 在线构建 3D value map + 运动规划，链路长、算力重。JCR-MMR-002 的货架是固定结构、瓶子位置由检测 bbox 给出、动作由示教策略生成，因此不需要在线 3D 规划；我们只借"目标要落到空间坐标"这一层，落到像素 bbox + slot。

**RoboAgent 的"动作块"与我们的策略层一致，但整体架构相反。** RoboAgent 把任务条件、感知、动作都放进一个策略；JCR-MMR-002 把高层决策抽出来做显式 Agent，策略只负责"看到目标后怎么动"。前者更端到端、可能更平滑；后者更可调试、更容易做失败恢复。两者不是互斥：Agent 可以作为 RoboAgent 式策略的外层监督。

**ReAct 的工具循环被保留，自由推理被去掉。** 我们采用"调用→观察→再决策"的循环和错误码，但不让 LLM 的自由文本进入控制路径；每一步决策都要过 schema 与状态机守卫。

### 6.3 本方案取舍总结

| 维度 | 选择 | 代价 |
|---|---|---|
| 高层决策 | 显式状态机（LLM 可选） | 灵活性低；新任务要改状态/规则 |
| 工具面 | 6 个固定 JSON 工具 | 不能表达复杂组合策略 |
| 感知 | 闭集 4 品牌（YOLO-World + DINOv2/HSV） | 新品牌要加 refs；透明瓶/歧义是硬伤 |
| 低层 | 示教策略输出动作块 | 依赖数据质量与标定 |
| 验证 | 视觉 + 库存 + 时刻三路证据 | 无触觉/力控，滑移不可靠 |
| 失败恢复 | 分类表 + 有限重试 + 问人 | 表外失败只能人工 |

### 6.4 什么情况下应该换方案

- 指令集合从 4 条扩到几十条、需要组合（"先拿可乐再拿雪碧"）：LLM 规划 + CaP 式代码的价值上升，但仍建议保留状态机做安全壳。
- 目标品类从 4 个扩到开放集：YOLO-World + refs 的闭集假设失效，需要开放词汇品牌识别/检索，或人工注册 refs 的流程。
- 任务从固定货架扩到非结构化环境：需要 VoxPoser 式在线 3D 约束或 VLA 的泛化能力，Agent 层反而变成负担。
- 数据显示策略本身是瓶颈（抓取成功率低）：优先级应转向数据/策略，而不是加 Agent 层。

---

## 7. 与「蒸馏 VLA」路线相比：Agent 层带来的收益与代价

> 本节只做技术取舍分析，不替 Team Lead 做路线决策。前提：用户已决定放弃蒸馏方案，正在评估"Agent + 开放词汇检测 + MLP 动作序列"。

### 7.1 收益（相对端到端蒸馏 VLA）

| # | 收益 | 具体到 JCR-MMR-002 |
|---|---|---|
| B1 | **数据效率** | 63 episodes / 38,067 帧对从零训练 VLA 偏少；Agent 路线复用检测器 + 小型目标条件策略，不需要 VLA 级数据量。 |
| B2 | **可解释、可审计** | 每次任务都有 parse → candidates → target_spec → episode_id → verdict 的结构化记录（§3.7），失败能定位到"检测漏了/抓空了/超时了"。端到端 VLA 失败通常无法归因。 |
| B3 | **可调试、可替换** | 检测器、refs、策略、验证器是四个可独立替换的模块；改 refs 不用重训策略，换策略不用改感知。 |
| B4 | **失败恢复显式化** | 抓空/抓错/超时有明确恢复路径（§3.4）；端到端模型不会"停下来问人"。 |
| B5 | **安全边界清晰** | Agent 只有读权限 + 技能触发权，不能写关节；工具面固定、参数受 schema 校验；最坏情况是"不动作"，不是"乱动作"。 |
| B6 | **复用已有资产** | 离线标注管线与 `qa.py` 的判据可以直接变成在线验证器（同源、可回归），现有 1012-color 标注/QA 工作不浪费。 |
| B7 | **延迟结构可控** | 25 Hz 策略不受 Agent 影响；LLM 可选且不在关键路径；感知可降频。端到端 VLA 的延迟由模型决定，难裁剪。 |
| B8 | **落地门槛低** | Thor 上不需要部署 7B VLA；检测器 + 小 MLP + 轻量 Agent 的显存/算力压力小得多（Thor 具体数字待实测）。 |

### 7.2 代价（必须诚实计入）

| # | 代价 | 具体影响 | 缓解 |
|---|---|---|---|
| C1 | **复合误差** | 检测错 × 策略错 × 验证错，任一环节失败都算任务失败；没有端到端联合优化 | 分环节指标（检测 recall、策略成功率、验证准确率）分别监控；失败分类归因 |
| C2 | **感知成为上限** | 透明玻璃漏检、fanta 歧义直接决定任务成功率；Agent 只能重试/问人 | refs 增补、曝光锁定（`stream.py` 已有）、失败样本回流 |
| C3 | **节拍慢、吞吐低** | 单次 pick 16–33 s，加感知/验证 2–8 s；0.5–1 Hz 决策，串行执行 | 只适用于低频取物；不要拿它做高频分拣 |
| C4 | **工程面更大** | 多进程、IPC、时钟同步、schema 校验、状态机、失败注入测试，都是新增缺陷面 | 契约先行（本文件）、单元测试 + 回放测试（§9.3） |
| C5 | **验证与选择同源** | 选目标和验目标都用同一套检测器，存在相关性失败（检测器把 coke 当 fanta，选择和验证会一起错） | 三路证据（腕部不同视角 + 库存消失 + 时刻）；人工抽检；验证器可加独立 HSV 规则 |
| C6 | **语言泛化有限** | 规则版只认 4 条模板；LLM 也不能凭空识别新品牌 | 明确能力边界（§8）；新品牌走 refs 注册流程 |
| C7 | **策略仍需示教数据** | MLP 不是"无数据"方案，仍依赖 63 条遥操作的质量；数据偏差会直接体现 | 用离线 QA 白名单筛数据；先做 per-task 成功率评估 |
| C8 | **两套系统的版本耦合** | 检测 `perception_profile` 与策略训练特征必须一致，否则训练/推理错位 | profile 哈希写进每次请求与日志；CI 校验 |
| C9 | **人机交互成本** | 歧义/失败会触发 ask_user，需要有人在环 | 只在高风险场景问；选项有限；默认安全放弃 |

### 7.3 条件化建议（供 Lead 决策，不替代决策）

- 若目标是**固定货架、4 个 SKU、可接受 30–60 s/次、有人在环**：Agent 路线在工程可控性和可解释性上占优，推荐先做规则版 + 状态机，LLM 后置。
- 若目标是**开放品类、自然语言自由指令、无人长时间运行**：Agent 路线的闭集感知与规则恢复会成为瓶颈，蒸馏 VLA（或 VLA + Agent 混合）更合适；此时 Agent 层仍可作为安全壳保留。
- 若**数据继续增长到千条 episode 级**且算力允许：可以平行评估"VLA 做低层 + Agent 做高层"，但不要在没有数据前承诺端到端效果。

---

## 8. Agent 不能解决的问题（能力边界）

> 这一节是为了防止过度承诺。以下问题**不是** Agent 层能修的；Agent 最多做"检测到失败并安全退出/求助"。

| # | 问题 | 归属层 | Agent 能做什么 | Agent **不能**承诺什么 |
|---|---|---|---|---|
| N1 | 手眼/外参标定误差、关节零位漂移 | 标定 / 机器人 | 发现"检测有目标但抓空"并重试/放弃 | 修正像素→关节映射；补偿标定误差 |
| N2 | 检测漏检（透明玻璃、遮挡、反光、曝光） | 感知 | 降阈值重测、换帧、ask_user | 保证"只要货架上有就能检出" |
| N3 | 误检 / neg_hit 误杀 | 感知 | 过滤 `neg_hit`、展示 scene 计数 | 区分"真瓶子被负参考拒掉"与"真误检" |
| N3b | **上层易拉罐误分为 fanta/sprite** | 感知 / refs | 用 shelf_band 硬过滤 + 支持帧过滤（§3.5），把误检挡在执行之外 | 消除误分类本身；保证真 fanta 不被一起过滤；替代 refs 增补 |
| N4 | 品牌歧义（fanta↔coke，margin<0.05） | 感知 / refs | 标歧义、问人、验证兜底 | 提高分类准确率；替代 refs 增补 |
| N5 | 低层动作精度、抖动、轨迹平滑 | 策略 / 控制器 | 超时取消、失败重试 | 让策略抓得更准；保证关节跟踪误差 |
| N6 | 抓取物理（力控、滑移、瓶子倒了/滚了） | 硬件 / 策略 | 视觉验证抓空/抓错；安全退出 | 检测滑移；保证不碰倒邻瓶 |
| N7 | 双臂选择与协调（任务文本不含臂信息） | 策略 / 任务定义 | 显式传 arm；换臂重试 | 自动判断"该用哪只手"；双臂协同操作 |
| N8 | 新 SKU / 自由语言（refs 里没有的品牌） | 感知 / 数据 | ask_user、拒绝执行 | 零样本识别新品牌；理解任意指令 |
| N9 | 数据集质量（坏示教、标注错） | 数据 / QA | 消费离线 `qa_report.json` 白名单（待生成） | 在线修正坏数据；替代全量重标 |
| N10 | 安全认证（急停、碰撞、功能安全） | 硬件 / 系统 | 转发安全事件、立即 ABORT | 作为安全层；保证不发生碰撞 |
| N11 | 成功率/泛化结论 | 整机评测 | 记录每次尝试的 verdict | 在未跑评测前给出"成功率 X%" |

**一句话**：Agent 层解决的是"**做什么、何时停、失败了怎么办**"，不解决"**看不看得见、抓不抓得准、安不安全**"。这三件事分别属于感知、策略、硬件安全。

---

## 9. 实现清单与验收

### 9.1 建议目录（全部为新增文件，不改动现有文件与数据集）

~~~text
jcr-mmr-002_agent/
├─ agent/                       # 新增
│  ├─ __init__.py
│  ├─ config.py                 # 读 config.yaml 的 agent.* 段 + 启动自检
│  ├─ schema.py                 # 信封/工具/decision JSON Schema + 校验函数
│  ├─ rules.py                  # 任务文本→品牌规则版；启动自检
│  ├─ fsm.py                    # 状态机（纯函数式转移 + 副作用注入，便于测试）
│  ├─ orchestrator.py           # 把 tools 组装成可运行的 Agent 服务
│  ├─ tools/
│  │  ├─ __init__.py
│  │  ├─ perception.py          # detect_targets / verify_grasp（封装 detector.py + qa.py 逻辑）
│  │  ├─ policy.py              # execute_pick / cancel_execution（策略服务客户端）
│  │  ├─ robot.py               # get_robot_state / home_reset
│  │  └─ user.py                # ask_user（GUI/终端）
│  ├─ llm.py                    # 可选 LLM 客户端 + 校验/修复/降级
│  ├─ audit.py                  # JSONL 审计日志
│  ├─ bench.py                  # §5.5 的延迟基准
│  └─ tests/
│     ├─ test_schema.py
│     ├─ test_rules.py
│     ├─ test_fsm.py
│     └─ test_contract_replay.py
├─ docs/
│  └─ agent_layer_design.md     # 本文件
└─ offline_annot/               # 现有，不改
~~~

**不在本次范围**：策略模型实现（mlp-engineer 负责）、感知契约实现（perception-auditor 负责）、机器人驱动、GUI。本文只定义契约与状态机。

### 9.2 Agent 配置项（建议新增到 `config.yaml` 或独立 `agent.yaml`）

~~~yaml
agent:
  version: "0.1.0"
  parse_timeout_s: 2.0
  llm_timeout_s: 3.0
  llm_enabled: false
  sense_timeout_s: 5.0
  sense_retries: 1
  detect_hz: 15
  observation_window_s: 1.5
  observation_window_expand_s: 3.0
  min_support_frames: 15          # 25 Hz 原生帧；= 0.6 s
  conf_floor_initial: 0.2
  conf_floor_retry: 0.15
  min_conf: 0.35
  min_conf_by_brand: { coke: 0.35, fanta: 0.30, glass: 0.25, sprite: 0.35 }
  min_margin: 0.05
  min_margin_by_brand: { coke: 0.05, fanta: 0.03, glass: 0.05, sprite: 0.05 }
  spec_ttl_s: 10
  execute_timeout_s: 40
  heartbeat_timeout_s: 1.0
  verify_timeout_s: 8.0
  top_k_candidates: 3
  ambiguous_gap: 0.10
  ambiguous_policy: "ask_user"    # ask_user | try_nearest（无人值守时）
  allow_upper_can: false          # 瓶装任务必须 false；仅用户显式要求易拉罐时临时置 true
  shelf_bands: { upper_can: [0, 90], middle_bottle: [150, 380], lower: [380, 480] }
  reach_y_range: [150, 380]       # 占位，需感知/标定章节确认
  arm_x_split: 320                # 未标定时的启发式；标定后换成末端投影
  score_weights: { conf: 0.45, support: 0.25, reach: 0.20, arm: 0.10 }
  band_penalty: 0.30
  via_color_penalty: 0.20
  max_attempts_per_target: 3
  retry_backoff_s: 1.0
  max_ask_user_per_task: 2
  ask_user_timeout_s: 30
  task_budget_s: 120
  perception_profile: "jcr-mmr-002-annot-v1"   # 必须与离线一致，启动时校验
~~~

> `min_conf_by_brand` / `min_margin_by_brand` 的默认值是**占位建议**，必须由感知章节用全量标注给出（现有子集样本不足，尤其 sprite 只有 18 框）。

### 9.3 测试清单（必须真跑，不能只写文档）

| 测试 | 内容 | 通过标准 |
|---|---|---|
| T1 schema | 所有工具请求/响应示例、decision 示例逐个校验；构造 10 个坏例（缺字段/多字段/类型错/枚举错） | 好例全过、坏例全拒 |
| T2 rules | 4 条真实任务文本 + 63 条 episode 映射；构造未知文本/双命中 | 63/63 正确；未知→E_PARSE_FAILED；双命中→E_PARSE_AMBIGUOUS |
| T3 FSM 单元 | 用 fake tools 注入 F1–F12 失败，断言状态转移、重试次数、最终落点、task_budget 截断 | 12 类失败逐一符合 §3.4 表；3 次尝试后必 ABORT/ASK_USER |
| T4 契约回放 | 用 `out/annot_front.jsonl` 的真实检测片段离线回放 detect→select_target；不接机器人。**必须包含上层带 fanta 误检用例**（本子集 80% 的 fanta 框）与中层玻璃正例 | 上层带 `shelf_band=upper_can` 候选全部被 H3 剔除；低支持候选被 H2 剔除；玻璃正例保留；perception_profile 校验生效 |
| T5 超时 | 注入心跳中断、执行超时、工具超时 | 必触发 cancel_execution；不出现"卡在 MONITOR" |
| T6 幂等 | 同 idempotency_key 重放 execute_pick | 不产生第二个 episode |
| T7 安全 | 构造 estop=true、bbox 越界、brand 非法 | 必 ABORT/拒绝，且不调用 execute_pick |

### 9.4 验收标准（本文件作为设计交付的 DoD）

1. 覆盖本任务 8 项要求：职责边界、工具 API、状态机、提示词/规则、预算、文献对照、路线对比、能力边界。
2. 所有工具都有：JSON Schema、请求示例、响应示例、错误码、实现落点（§2）。
3. 状态机有：状态图、状态表（超时/重试/放弃阈值）、迁移守卫、失败分类恢复表（F1–F12）。
4. 外部引用均有可点击链接且真实（2026-10-27 核对）。
5. 不包含未做过的实验结果；所有"实测"数字可追溯到本机命令或现有文件；预算/假设明确标注。
6. 给出可直接编码的模块划分、配置项、测试与验收门槛。

### 9.5 待 Team Lead 决策的开放问题

| # | 问题 | 现状 | 建议 | 影响 |
|---|---|---|---|---|
| Q1 | **单臂选择**：execute_pick 的 `arm="auto"` 由谁决定？ | 数据里 ep0–31 右臂、ep32–62 左臂，但任务文本无臂信息；策略输出 16 维（双臂） | 先由 Agent 显式传 arm（按货架左右布局或操作员指定），策略层保留双臂输出；不要从任务文本推臂 | 传错臂 = 必然抓空 |
| Q2 | **slot 定义 / 货架带阈值**：slot 编号、`shelf_bands` 与 `reach_y_range` 的像素边界 | 现在只有 `qa.py` 的像素聚类（50/60 px），没有物理 slot 表；带边界是占位值 | 由感知章节在 front 相机上量出上层罐/中层瓶/下层三带的 y 边界，并与 slot 编号一起冻结；不要伪造固定 slot 表 | 目标选择（§3.5）与验证都对它敏感 |
| Q3 | **perception_profile 与在线一致性** | 离线参数已定（1280/0.2/0.5），在线未跑 | 把 profile 哈希写进 detect 响应与训练特征；CI 校验 | 训练/推理错位 |
| Q4 | **home 位形与安全边界** | 无 home 标定数据 | 由机器人负责人提供 home 位形 + 碰撞检查；Agent 不生成 | home/reset 不能实现 |
| Q5 | **是否启用 LLM、用哪个模型** | 本机无 GPU/torch；Thor 未实测 | 第一阶段 `llm_enabled=false`；先做规则版，LLM 后置 | 延迟/部署风险 |
| Q6 | **验证阈值** | 沿用 `config.yaml`（wrist_conf=0.3、drop_tol=[-2.0,2.5]） | 用全量 `qa_report.json` 标定；未跑全量前视为占位 | 误判 OK/FAILED |
| Q7 | **任务并发** | 未定义 | 单机器人串行；同一时间 1 个 pick；验证可与 PARSE 重叠，不可与下一次 EXECUTE 重叠 | 库存判断污染 |

---

## 附录 A：公共 $defs 与信封 Schema

~~~json
{
  "$id": "jcr-mmr-002.envelope/1",
  "type": "object",
  "additionalProperties": false,
  "required": ["v", "request_id", "ok"],
  "properties": {
    "v": { "type": "string", "enum": ["1.0"] },
    "request_id": { "type": "string", "minLength": 6, "maxLength": 64 },
    "ok": { "type": "boolean" },
    "data": { "type": ["object", "null"] },
    "error": {
      "type": ["object", "null"],
      "additionalProperties": false,
      "required": ["code", "message", "retryable"],
      "properties": {
        "code": { "type": "string", "pattern": "^E_[A-Z_]+$" },
        "message": { "type": "string", "maxLength": 300 },
        "retryable": { "type": "boolean" },
        "details": { "type": "object" }
      }
    },
    "meta": { "type": "object" }
  },
  "$defs": {
    "bbox": { "type": "array", "items": { "type": "number" }, "minItems": 4, "maxItems": 4 },
    "brand": { "type": "string", "enum": ["coke", "fanta", "glass", "sprite"] },
    "slot": {
      "type": "object", "additionalProperties": false,
      "required": ["cluster_id", "cx", "cy"],
      "properties": { "cluster_id": { "type": "integer", "minimum": 0 },
                      "cx": { "type": "number" }, "cy": { "type": "number" } }
    },
    "support": {
      "type": "object", "additionalProperties": false,
      "required": ["support_frames", "support_s", "hit_rounds", "detect_hz"],
      "properties": {
        "support_frames": { "type": "integer", "minimum": 0, "maximum": 75 },
        "support_s": { "type": "number", "minimum": 0 },
        "hit_rounds": { "type": "integer", "minimum": 0 },
        "detect_hz": { "type": "number", "exclusiveMinimum": 0 },
        "first_seen_t": { "type": "integer" },
        "last_seen_t": { "type": "integer" }
      }
    },
    "candidate": {
      "type": "object", "additionalProperties": false,
      "required": ["candidate_id", "brand", "bbox", "det_conf", "margin", "camera", "t_mono_ms"],
      "properties": {
        "candidate_id": { "type": "string" },
        "brand": { "$ref": "#/$defs/brand" },
        "brand_idx": { "type": ["integer", "null"], "minimum": 0, "maximum": 3 },
        "bbox": { "$ref": "#/$defs/bbox" },
        "det_conf": { "type": "number", "minimum": 0, "maximum": 1 },
        "margin": { "type": "number" },
        "via_color": { "type": "boolean" },
        "ambiguous": { "type": "boolean" },
        "slot": { "anyOf": [{ "$ref": "#/$defs/slot" }, { "type": "null" }] },
        "track_id": { "type": ["integer", "null"] },
        "t_mono_ms": { "type": "integer" },
        "y_center": { "type": "number" },
        "shelf_band": { "type": "string", "enum": ["upper_can", "middle_bottle", "lower", "unknown"] },
        "support": { "$ref": "#/$defs/support" },
        "low_support": { "type": "boolean" },
        "reachable": { "type": "boolean" },
        "reach_score": { "type": "number" },
        "arm_affinity": { "type": "object", "additionalProperties": false,
                          "properties": { "left": { "type": "number" }, "right": { "type": "number" } } },
        "user_confirmed": { "type": "boolean" }
      }
    },
    "target_spec": { "$ref": "jcr-mmr-002.spec.target_spec/1" },
    "error": {
      "type": "object", "additionalProperties": false,
      "required": ["code", "message", "retryable"],
      "properties": { "code": { "type": "string" }, "message": { "type": "string" },
                      "retryable": { "type": "boolean" }, "details": { "type": "object" } }
    }
  }
}
~~~

**JSON Schema 表达不了、必须用代码校验的规则**：
1. `bbox` 满足 `x1<x2`、`y1<y2`，且在对应相机分辨率内（front 640×480）。
2. `brand_idx` 与 `brand` 必须和 `out/annot_*.brands.json` 的顺序一致（[coke, fanta, glass, sprite]）。
3. `target_spec.perception_profile` 必须等于当前服务 profile。
4. `execute_pick` 的 `idempotency_key` 与 `target_spec.spec_id` 组合唯一。
5. 任一工具响应不得包含键名匹配 `.*(joint|torque|velocity|action).*` 的字段（防 LLM 注入控制量）。

## 附录 B：状态机伪代码（可直接翻译成 `fsm.py`）

~~~python
def run_task(task_text: str) -> TaskResult:
    task = new_task(task_text)
    state = "PARSE"
    attempts = 0
    ask_count = 0
    while True:
        if elapsed(task) > cfg.task_budget_s:
            return abort(task, "task_budget_exceeded")

        if state == "PARSE":
            intent = rules.parse(task_text)          # 失败抛 E_PARSE_FAILED
            if intent is None and cfg.llm_enabled:
                intent = llm.parse(task_text)         # 3s 超时；失败回 rules
            if intent is None or intent.brand not in BRANDS:
                state = ask_or_abort(task, "unmapped_instruction")
                continue
            state = "SENSE"

        elif state == "SENSE":
            try:
                resp = tools.detect_targets(
                    description=task_text, brand_hint=intent.brand,
                    conf_floor=cfg.conf_floor_initial,
                    observation_window_s=task.obs_window_s)   # 默认 1.5 s，H2 全失败时扩到 3.0 s
            except ToolError as e:
                if e.retryable and task.sense_retries < cfg.sense_retries:
                    task.sense_retries += 1; sleep(0.5); continue
                state = ask_or_abort(task, e.code); continue
            task.candidates = resp.candidates
            state = "RESOLVE" if task.candidates else "RETRY"

        elif state == "RESOLVE":
            sel = select_target(task.candidates, intent.brand, task.idle_arm, cfg)
            if sel.decision == "retry_observe":        # H2 全部失败 → 扩窗一次
                if not task.window_expanded:
                    task.window_expanded = True        # 下一轮 detect 用 3.0 s 窗
                    state = "SENSE"; continue
                state = ask_user(task, "no_supported_candidate", sel.rejected); continue
            if sel.decision == "ask_user":             # 分差<0.1 / 全歧义
                state = ask_user(task, "ambiguous_rank", sel.topk); continue
            task.topk = sel.topk                       # 保留 top-k 供换候选重试
            task.spec = freeze_spec(sel.best)          # 10s TTL
            state = "EXECUTE"

        elif state == "EXECUTE":
            try:
                ep = tools.execute_pick(task.spec, arm=task.arm,
                                        idempotency_key=task.new_key())
            except ToolError as e:
                if e.code == "E_ROBOT_BUSY" and task.busy_retries < 3:
                    task.busy_retries += 1; sleep(0.5); continue
                state = "ABORT"; task.reason = e.code; continue
            task.episode_id = ep.episode_id
            state = "MONITOR"

        elif state == "MONITOR":
            if tools.get_robot_state().estop:
                tools.cancel_execution(task.episode_id, "safety_stop")
                state = "ABORT"; task.reason = "safety_stop"; continue
            if episode_finished(task.episode_id):
                state = "VERIFY"; continue
            if heartbeat_gap(task) > cfg.heartbeat_timeout_s or elapsed_ep(task) > cfg.execute_timeout_s:
                tools.cancel_execution(task.episode_id, "timeout")
                state = "ABORT"; task.reason = "exec_timeout"; continue
            sleep(0.1)                                 # 10 Hz

        elif state == "VERIFY":
            v = tools.verify_grasp(task.spec.brand, task.spec, task.episode_id,
                                   arm=task.arm, timeout_s=cfg.verify_timeout_s)
            task.record_attempt(v)
            if v.verdict == "OK":
                return done(task)
            if v.verdict in ("WRONG_BRAND", "PARTIAL"):
                state = ask_user(task, v.verdict, None); continue
            state = "RETRY"

        elif state == "RETRY":
            attempts += 1
            if attempts >= cfg.max_attempts_per_target:
                state = ask_or_abort(task, "attempts_exhausted"); continue
            if same_failure_twice(task):
                state = ask_user(task, "repeated_failure", None); continue
            sleep(cfg.retry_backoff_s)
            if task.next_unused_candidate() is not None:   # ① 先换候选，不重测
                task.spec = freeze_spec(task.next_unused_candidate())
                state = "EXECUTE"; continue
            state = "SENSE"                            # ② top-k 用尽 → 重新检测

        elif state == "ASK_USER":
            if ask_count >= cfg.max_ask_user_per_task:
                return abort(task, "ask_user_exhausted")
            ask_count += 1
            choice = tools.ask_user(...)
            if choice == "retry": state = "SENSE"
            elif choice == "pick_other": state = "EXECUTE"  # 使用用户确认的新 spec
            elif choice == "abort": return abort(task, "user_abort")
            else: state = "ABORT"; task.reason = choice

        elif state == "ABORT":
            if task.episode_id and not episode_finished(task.episode_id):
                tools.cancel_execution(task.episode_id, task.reason or "policy_fault")
            tools.home_reset(mode="home", arm="both")
            return aborted(task, task.reason)
~~~

> 伪代码是**转移逻辑**的参考，不是最终实现；真实实现必须把工具调用、时钟、sleep 做成可注入依赖，才能写 T3/T5 的失败注入测试。

## 附录 C：与现有产物的字段映射

| 现有产物 | 字段 | Agent API 对应 | 说明 |
|---|---|---|---|
| `out/annot_<cam>.jsonl` 每帧行 | `i, ep, fr, t, b` | 不直接暴露给 Agent；回放测试用 | `b` 每项 = `[x1,y1,x2,y2,det_conf,brand_idx,margin,via_color,neg_hit]` |
| `out/annot_<cam>.brands.json` | `brands` = [coke,fanta,glass,sprite] | `brand_idx` ↔ `brand` | 顺序一旦变化，索引全错 |
| `out/detections.parquet` | `camera,index,ep,fr,det_i,x1..y2,det_conf,brand_idx,margin,via_color,neg_hit` | candidate 的离线等价物 | 一框一行，可按 `index` join |
| `out/detections_meta.json` | `cameras.*.annotated_frames/complete` | `scene.perception_profile` 的完备性依据 | 现有 front 仅 152 帧、complete=false |
| `out/qa_report.json`（尚未生成） | `verdict` 枚举 | `verify_grasp.verdict` 的离线同源 | OK/LABEL_MISMATCH/NOT_PICKED/WRIST_UNVERIFIED/DROP_TIME_MISMATCH/AMBIGUOUS_MULTI/NO_GRIPPER_EVENT |
| `qa.py` 判据 | cluster_r=50, loc_r=60, wrist ±15 帧, wrist_conf=0.3, drop_tol=[-2.0,2.5] | `verify_grasp.verification_profile` | 在线必须同源，否则离线结论不可迁移 |
| `config.yaml` | `task_brand_rules` | `rules.py` | 4 条规则；启动自检 |
| `config.yaml` | `gripper_close` hi=0.3/lo=0.1/hold=20 | `get_robot_state.gripper.closed` | 在线可先近似 |

**分带过滤的依据**：本机 5,167 帧子集（全量待复算）fanta 的 80.0% 保留框位于 y2<80 的上层带（§0.1），sprite 100%、glass 0%、coke 8.2%；在线 `detect_targets` 必须返回 `shelf_band/support_frames`，`select_target` 才能执行 §3.5 的硬过滤。否则"上层易拉罐"会持续污染 fanta 任务。

## 附录 D：术语表

| 术语 | 含义 |
|---|---|
| `target_spec` | 目标条件快照：品牌 + 像素 bbox + slot + 时间戳 + perception_profile，Agent 与策略之间唯一目标契约 |
| `perception_profile` | 检测参数指纹（权重/refs/imgsz/conf/iou 的哈希），保证离线/在线一致 |
| `slot` | 货架位置：检测框中心在 front 像素上的聚类结果（非物理编号） |
| `verdict` | 验证结论：OK / WRONG_BRAND / EMPTY_GRASP / PARTIAL / UNVERIFIED |
| `episode_id` | 一次策略执行的句柄（不是数据集的 episode） |
| `attempt` | 一次"检测→执行→验证"的完整尝试；每目标最多 3 次 |
| `neg_hit` | 命中负参考图（refs_neg）被判为误检的框 |
| `via_color` | 品牌判定走了 HSV 颜色兜底（而非 DINOv2 参考图） |
| `heartbeat` | 策略发布的执行存活信号（≥10 Hz） |

## 附录 E：本机数字的复现方式（只读，不改数据集）

~~~bash
# 环境：Windows + bundled python + pyarrow 在 _scratch_libs
set PYTHONPATH=C:\Users\<windows-user>\Desktop\JCR-MMR-002-Agent\_scratch_libs
"C:\Users\<windows-user>\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" - <<'PY'
import json, os
import numpy as np
import pyarrow.parquet as pq
root = r"C:\Users\<windows-user>\Desktop\JCR-MMR-002-Agent\JCR-MMR-002-Agent\1012-color"
info = json.load(open(os.path.join(root, "meta", "info.json")))
eps = pq.read_table(os.path.join(root, "meta", "episodes", "chunk-000", "file-000.parquet")).to_pylist()
print(info["codebase_version"], info["fps"], len(eps), sum(e["length"] for e in eps))
# 双臂判定 + 闭合事件见正文 §0.1；检测统计见 out/annot_front.jsonl
# 分带复核（5,167 帧子集；全量 38,067 帧待复算）：fanta 保留框 y2<80 占 80.0%；sprite 100%；glass 0%；coke 8.2%
# 支持帧复核：fanta 40px 网格簇 17 个，其中 11 个 <15 帧（需按实际聚类参数复算）
PY
~~~

> 说明：本机脚本只读 `1012-color/` 与 `offline_annot/out/`，未写入任何现有文件；临时脚本在 `_scratch_agentarch/`（不属于交付物）。

---

## 参考文献

### 外部文献（arXiv 摘要页，2026-10-27 核对）

1. Ahn et al., *Do As I Can, Not As I Say: Grounding Language in Robotic Affordances*, arXiv:2204.01691 — https://arxiv.org/abs/2204.01691
2. Liang et al., *Code as Policies: Language Model Programs for Embodied Control*, arXiv:2209.07753 — https://arxiv.org/abs/2209.07753
3. Huang et al., *Inner Monologue: Embodied Reasoning through Planning with Language Models*, arXiv:2207.05608 — https://arxiv.org/abs/2207.05608
4. Huang et al., *VoxPoser: Composable 3D Value Maps for Robotic Manipulation with Language Models*, arXiv:2307.05973 — https://arxiv.org/abs/2307.05973
5. Bharadhwaj et al., *RoboAgent: Generalization and Efficiency in Robot Manipulation via Semantic Augmentations and Action Chunking*, arXiv:2309.01918 — https://arxiv.org/abs/2309.01918
6. Yao et al., *ReAct: Synergizing Reasoning and Acting in Language Models*, arXiv:2210.03629 — https://arxiv.org/abs/2210.03629
7. Cheng et al., *YOLO-World: Real-Time Open-Vocabulary Object Detection*, arXiv:2401.17270 — https://arxiv.org/abs/2401.17270
8. Oquab et al., *DINOv2: Learning Robust Visual Features without Supervision*, arXiv:2304.07193 — https://arxiv.org/abs/2304.07193
9. Brohan et al., *RT-2: Vision-Language-Action Models Transfer Web Knowledge to Robotic Control*, arXiv:2307.15818 — https://arxiv.org/abs/2307.15818
10. Kim et al., *OpenVLA: An Open-Source Vision-Language-Action Model*, arXiv:2406.09246 — https://arxiv.org/abs/2406.09246

### 项目内文件

- `jcr-mmr-002_agent/offline_annot/HANDOFF.md`（数据/检测事实、已知风险、构建与验收）
- `jcr-mmr-002_agent/offline_annot/README.md`（产物格式、两阶段检测设计）
- `jcr-mmr-002_agent/offline_annot/config.yaml`（检测参数、品牌规则、QA 阈值）
- `jcr-mmr-002_agent/offline_annot/detector.py`（`TwoStageShelfDetector` 接口）
- `jcr-mmr-002_agent/offline_annot/qa.py`（验证判据：聚类/存在性/腕部窗口/时刻容差）
- `jcr-mmr-002_agent/offline_annot/common.py`（16 维布局、夹爪事件、task→brand）
- `YOLO-World/stream.py`（实时检测：PROMPTS、负参考、颜色兜底、曝光锁定）
- `YOLO-World/predict.py`（开放词汇 prompt 示例）

### 数据事实来源

- `1012-color/meta/info.json`、`meta/episodes/chunk-000/file-000.parquet`、`data/chunk-000/file-000.parquet`（只读）
- `jcr-mmr-002_agent/offline_annot/out/annot_front.jsonl`、`detections.parquet`、`detections_meta.json`、`annot_*.brands.json`（只读）
- 本机复核脚本输出（2026-10-27）：63 episodes / 38,067 帧 / 25 fps；408–815 帧；右臂 ep0–31、左臂 ep32–62；闭合事件 63/63；action-state 相关 0.9944；front 子集 5,167 帧 / 25,047 框 / 保留 4,345 框。
