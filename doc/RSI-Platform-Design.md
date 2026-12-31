# Recursive Self-Improvement Platform（RSI Platform）技术架构设计

> 版本：V1 设计整理稿  
> 日期：2026-12-31  
> 部署形态：本地服务器 / 私有化部署  
> 平台定位：通用任务平台  
> 自动化边界：系统自动发现问题、分析原因并提出改进方案；候选方案的批准、晋级和生产发布由人类审批。

---

## 1. 项目目标与设计原则

RSI Platform 面向可持续运行的通用任务与智能体系统，建立一个可观测、可评估、可实验、可审计的递归改进闭环。平台不把“模型自己修改自己并直接上线”作为目标，而是将自动化限定在问题发现、根因分析、改进提案、候选生成和实验验证；高影响变更必须经过人工审批。

核心目标：

1. **任务统一管理**：将不同类型的任务、Agent、模型、工具、Prompt、数据集和运行环境纳入统一管理。
2. **问题自动发现**：基于任务结果、质量指标、性能指标、成本、稳定性和回归结果发现异常与改进机会。
3. **改进方案自动提出**：生成可追踪的 Improvement Proposal，明确问题证据、根因假设、修改范围、预期收益和风险。
4. **实验驱动验证**：通过基线与候选版本对照、重复运行和回归测试，判断改进是否真实有效。
5. **人工控制晋级**：候选版本只有通过硬性门槛并经授权人员批准后，才能晋级或发布。
6. **全流程可追溯**：任务、输入资产、执行环境、日志、评估结果、候选版本和审批记录均可追踪。

设计原则：

- Control Plane 与 Execution Plane 分离，控制面负责编排和治理，执行面负责隔离运行任务。
- 所有实验均绑定不可变的资产快照和环境版本。
- 评估结果必须能回溯到原始任务、数据、代码、模型和配置。
- 自动化提案不等于自动授权；人工审批是发布边界。
- 先以可运行的模块化单体实现 MVP，后续再按负载拆分服务。
- 默认私有化部署，模型、数据、日志和执行环境由部署方控制。

## 2. 总体架构

```text
┌──────────────────────────────────────────────────────────────────┐
│                         用户 / 管理员 / Reviewer                   │
└───────────────────────────────┬──────────────────────────────────┘
                                │ Web UI / REST API
┌───────────────────────────────▼──────────────────────────────────┐
│                         Control Plane                             │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌─────────────────┐ │
│  │ Task       │ │ Asset      │ │ Execution  │ │ Evaluation      │ │
│  │ Manager    │ │ Manager    │ │ Manager    │ │ Engine          │ │
│  └────────────┘ └────────────┘ └────────────┘ └─────────────────┘ │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌─────────────────┐ │
│  │ RSI /      │ │ Experiment │ │ Approval & │ │ Audit / Policy  │ │
│  │ Proposal   │ │ Manager    │ │ Promotion  │ │ Manager         │ │
│  └────────────┘ └────────────┘ └────────────┘ └─────────────────┘ │
│                Workflow / Scheduler / API Gateway                  │
└───────────────┬───────────────────────┬───────────────────────────┘
                │                       │
       ┌────────▼────────┐     ┌────────▼──────────────────────────┐
       │ Metadata Store  │     │ Artifact / Observability Store   │
       │ PostgreSQL      │     │ MinIO / Git / MLflow             │
       │ + pgvector      │     │ Logs / Traces / Metrics           │
       └─────────────────┘     └───────────────────────────────────┘
                │
┌───────────────▼──────────────────────────────────────────────────┐
│                         Execution Plane                            │
│  Isolated Worker / Sandbox / Container / Tool Runtime              │
│  Agent Runtime | Model Endpoint | Benchmark | Evaluation Runner    │
│  Resource quota | Network policy | Timeout | Secret injection      │
└──────────────────────────────────────────────────────────────────┘
```

### 2.1 分层说明

| 层次 | 职责 | 主要组件 |
|---|---|---|
| 交互层 | 用户操作、任务看板、实验对比、审批 | React / Next.js Web UI |
| API 与控制层 | 身份校验、资源管理、工作流编排、策略控制 | FastAPI、Workflow API |
| RSI 核心层 | 指标分析、问题识别、根因假设、改进提案 | RSI Engine、Evaluation Engine |
| 执行层 | 执行 Agent、工具调用、Benchmark、回归测试 | Worker、Sandbox、vLLM/模型服务 |
| 数据与资产层 | 元数据、向量索引、制品、版本和实验记录 | PostgreSQL、pgvector、MinIO、Git、MLflow |
| 可观测与治理层 | 日志、指标、追踪、审计、审批和安全策略 | OpenTelemetry、Prometheus、Grafana、Audit Log |

### 2.2 Control Plane 与 Execution Plane

**Control Plane** 不直接执行不可信任务代码。它创建执行请求、选择执行环境、分配资源、下发不可变输入快照并收集结果。

**Execution Plane** 在受控 Worker 或 Sandbox 中运行 Agent、工具和测试。执行环境应具备超时、CPU/内存/磁盘配额、网络访问策略、凭据隔离和结果回传机制。

这种分离可以降低任务代码、第三方工具和模型生成内容对平台控制服务的影响，也便于未来扩展到多机执行集群。

## 3. 核心模块

### 3.1 Task Manager

统一管理任务定义和任务运行实例。

- Task Definition：任务目标、输入约束、成功标准、超时和资源要求。
- Task Run：某次实际运行，绑定任务版本、输入和运行环境。
- 支持同步 API 创建任务，也支持由调度器触发周期任务或批量任务。
- 记录状态、开始/结束时间、错误类型、输出摘要和关联执行记录。

建议任务状态：`DRAFT → READY → QUEUED → RUNNING → SUCCEEDED / FAILED / CANCELED`。

### 3.2 Asset Manager

管理参与任务执行和改进的全部资产：

- Agent 定义与代码版本
- Prompt / System Prompt / Tool Schema
- 模型名称、模型版本、推理参数和 Endpoint 配置
- 工具、插件、依赖包和运行镜像
- 数据集、评测集、知识库快照
- Benchmark、测试脚本和策略配置

每个执行和实验都必须引用资产版本或快照 ID。建议采用内容哈希、Git Commit、容器镜像 Digest 等方式固化版本，禁止实验过程中隐式覆盖原资产。

### 3.3 Execution Manager

负责将 Task Run 转换为可执行 Job：

1. 解析任务定义和资产依赖。
2. 生成执行计划及资源需求。
3. 选择 Worker / Sandbox / 模型 Endpoint。
4. 注入经过授权的凭据和环境变量。
5. 启动执行并持续采集状态、日志、Trace 和资源指标。
6. 归档输出与运行元数据。

Execution Adapter 抽象不同执行后端，避免业务流程直接依赖某一种 Agent Runtime 或容器平台。

### 3.4 Evaluation Engine

统一评估任务质量和运行成本，避免仅凭单次成功/失败判断改进。

建议指标分组：

| 维度 | 指标示例 |
|---|---|
| 任务效果 | 成功率、任务完成率、目标达成率 |
| 输出质量 | 正确性、完整性、一致性、格式符合率 |
| 性能 | P50/P90/P95/P99 延迟、吞吐量、Token/s |
| 成本 | Token 消耗、GPU/NPU 时间、CPU/内存、外部 API 成本 |
| 稳定性 | 超时率、异常率、重试率、长尾波动 |
| 回归 | 既有任务集通过率、关键用例退化幅度 |
| 泛化 | 不同输入分布、不同任务类型上的表现 |
| 安全 | 越权工具调用、数据泄露、策略违规和沙箱逃逸检查 |

评估方式可以组合确定性规则、Benchmark、人工标注和 LLM-as-a-Judge。LLM Judge 结果应保留模型版本、评估 Prompt、原始评分和置信信息，不应单独作为高风险发布的唯一依据。

### 3.5 RSI Engine（问题发现与改进提案）

RSI Engine 是递归改进的核心，但其职责是**发现和提出**，不是绕过审批直接发布。

输入：
- Task Run 和 Evaluation Result
- 历史基线与趋势数据
- 资产版本、运行环境和执行 Trace
- 已知问题、历史 Proposal 和实验结果

处理：
1. **异常检测**：发现成功率下降、延迟升高、成本异常、工具失败或回归。
2. **问题归类**：区分 Prompt、Agent 策略、工具接口、模型、数据、环境和资源瓶颈。
3. **根因分析**：结合 Trace、日志和资产差异形成可验证的根因假设。
4. **方案生成**：提出一个或多个可执行的 Improvement Proposal。
5. **风险评估**：标注影响范围、风险等级、回滚方式和验证要求。
6. **实验建议**：定义对照组、候选组、数据集、重复次数和验收门槛。

Proposal 至少包含：问题描述、证据链接、根因假设、建议修改、影响资产、预期收益、潜在副作用、验证计划、回滚方案和置信度。

### 3.6 Experiment Manager

管理 Baseline 与 Candidate 的对照实验：

- 固定数据集、任务集合、模型和环境版本。
- 记录实验参数、随机种子、并发度和重复次数。
- 支持 A/B、离线回放、回归测试和小流量验证。
- 保存原始结果、聚合统计和差异报告。
- 防止只挑选有利样本或只报告单次最好结果。

实验结束后形成结论：`PASS`、`FAIL`、`INCONCLUSIVE`。样本不足、统计显著性不足或评估数据异常时应归为 `INCONCLUSIVE`，不能默认通过。

### 3.7 Approval & Promotion

审批与晋级是系统自动化边界的关键模块。

- 候选方案通过自动评估后进入待审批状态。
- Reviewer 查看改动 Diff、实验报告、风险说明和回滚方案。
- 记录审批人、审批时间、意见、批准的候选版本和发布范围。
- 未审批候选不得进入生产环境。
- 发布后持续观察指标；触发回滚条件时按策略回滚或暂停流量。

建议审批状态：`PENDING → APPROVED / REJECTED`；发布状态独立记录，避免将“批准”与“已发布”混为一谈。

## 4. RSI 核心闭环

```text
Task Definition
      │
      ▼
Task Run / Execution
      │
      ▼
Evaluation & Observability
      │
      ▼
Issue Detection
      │
      ▼
Root Cause Hypothesis
      │
      ▼
Improvement Proposal
      │
      ▼
Candidate Version
      │
      ▼
Controlled Experiment
      │
      ▼
Automated Evaluation Gate
      │
      ▼
Human Approval ─────── Reject / Revise
      │ Approve
      ▼
Promotion / Deployment
      │
      ▼
Post-deployment Monitoring & Rollback
      │
      └──────────────► 新一轮问题发现
```

闭环中每一步都要有持久化对象和状态变更事件。一个 Proposal 可以派生多个 Candidate；一个 Candidate 可以参与多个 Experiment；一次 Experiment 必须明确 Baseline 和 Candidate 的版本关系。

## 5. 核心数据模型（逻辑 Schema）

以下是逻辑实体建议，实际数据库字段可在实现阶段进一步细化。

| 实体 | 关键字段 | 说明 |
|---|---|---|
| `tasks` | `id, name, description, task_type, config, status, created_at` | 任务定义 |
| `task_runs` | `id, task_id, task_version, status, input_ref, output_ref, started_at, ended_at` | 任务运行实例 |
| `assets` | `id, asset_type, name, description, owner` | 资产逻辑对象 |
| `asset_versions` | `id, asset_id, version, content_hash, uri, metadata` | 不可变资产版本 |
| `executions` | `id, task_run_id, adapter, environment, status, trace_id, log_uri` | 执行记录 |
| `evaluation_results` | `id, task_run_id, evaluator_version, metrics, verdict, report_uri` | 评估结果 |
| `issues` | `id, source_ref, category, severity, evidence, status` | 自动或人工发现的问题 |
| `improvement_proposals` | `id, issue_id, hypothesis, proposed_changes, expected_gain, risk, status` | 改进提案 |
| `candidates` | `id, proposal_id, asset_version_refs, diff_uri, status` | 候选版本 |
| `experiments` | `id, baseline_ref, candidate_ref, dataset_ref, config, status` | 对照实验 |
| `experiment_results` | `id, experiment_id, metrics, comparison, verdict, report_uri` | 实验结论 |
| `approvals` | `id, candidate_id, reviewer, decision, comment, created_at` | 人工审批记录 |
| `deployments` | `id, candidate_id, environment, status, rollback_ref, deployed_at` | 晋级/发布记录 |
| `audit_events` | `id, actor, action, resource_type, resource_id, timestamp, detail` | 审计事件 |

### 5.1 数据完整性要求

- `asset_versions`、`experiment_results`、`approvals` 和 `audit_events` 应按追加写或不可变方式管理。
- 实验必须引用明确版本，不能只引用可变的 `latest` 标签。
- 保存原始输入、输出和评估报告的对象存储 URI，并对重要制品记录校验和。
- 对敏感数据设置保留期限、访问权限和脱敏规则。
- 数据库事务负责元数据一致性；大文件放对象存储，不直接塞入关系型数据库。

## 6. API 设计建议

REST API 以资源为中心，所有写操作都应进行身份认证、授权和审计。

| 方法 | API | 作用 |
|---|---|---|
| `POST` | `/api/v1/tasks` | 创建任务 |
| `GET` | `/api/v1/tasks` | 查询任务列表 |
| `GET` | `/api/v1/tasks/{task_id}` | 获取任务详情 |
| `POST` | `/api/v1/tasks/{task_id}/runs` | 创建任务运行 |
| `GET` | `/api/v1/runs/{run_id}` | 查询运行状态与结果 |
| `POST` | `/api/v1/assets` | 注册资产 |
| `POST` | `/api/v1/assets/{asset_id}/versions` | 创建资产版本 |
| `GET` | `/api/v1/issues` | 查询问题列表 |
| `POST` | `/api/v1/issues/{issue_id}/proposals` | 创建改进提案 |
| `GET` | `/api/v1/proposals/{proposal_id}` | 查看提案详情 |
| `POST` | `/api/v1/proposals/{proposal_id}/candidates` | 生成候选版本 |
| `POST` | `/api/v1/experiments` | 创建实验 |
| `GET` | `/api/v1/experiments/{experiment_id}` | 查询实验及结果 |
| `POST` | `/api/v1/candidates/{candidate_id}/approvals` | 提交审批决定 |
| `POST` | `/api/v1/candidates/{candidate_id}/promote` | 审批后执行晋级 |
| `GET` | `/api/v1/audit-events` | 查询审计事件 |

建议统一响应结构、分页、幂等键、错误码和请求 Trace ID。长时间运行的任务应返回 Job/Run ID，由客户端轮询或通过 WebSocket/SSE 订阅状态，不要让 HTTP 请求长期阻塞。

## 7. 状态机与治理门槛

### 7.1 Proposal 状态

```text
DETECTED → ANALYZING → PROPOSED → CANDIDATE_CREATED
                                      │
                                      ▼
                                  EXPERIMENT
                                      │
                     ┌────────────────┼────────────────┐
                     ▼                ▼                ▼
                   PASS              FAIL        INCONCLUSIVE
                     │                │                │
                     ▼                ▼                ▼
              PENDING_APPROVAL      CLOSED       NEEDS_MORE_DATA
                     │
              ┌──────┴──────┐
              ▼             ▼
           APPROVED       REJECTED
              │
              ▼
          PROMOTED
```

### 7.2 自动评估硬门槛

可按任务类型配置门槛，典型门槛包括：

- 关键正确性用例不得回归。
- 任务成功率不得低于基线允许范围。
- P95/P99 延迟、成本和资源消耗不得超过预算。
- 安全策略和权限测试必须全部通过。
- 对高影响改动要求足够样本量、重复运行和统计置信度。
- 必须提供可执行的回滚版本和回滚步骤。

任何硬门槛失败都不能自动批准。自动评估通过只代表“可以进入人工审批”，不代表“可以直接发布”。

### 7.3 安全与权限

- 角色建议：Admin、Operator、Developer、Reviewer、Viewer。
- 工具按最小权限原则授权；执行任务使用短期凭据，不把长期密钥写入 Prompt 或日志。
- Sandbox 默认禁止不必要的外网访问，按工具白名单放行。
- 对文件系统、进程、网络、GPU/NPU 和资源配额实施隔离。
- 审批人不能由待审批 Agent 自行指定；高风险操作可要求双人审批。
- 所有发布、权限变更、资产修改和审批动作写入审计日志。

## 8. 技术选型

| 领域 | 推荐技术 | 选择理由 / 备注 |
|---|---|---|
| Web UI | React / Next.js | 任务、指标、实验和审批工作台 |
| API 服务 | Python FastAPI | Python AI 生态集成方便，接口开发效率高 |
| Agent / Workflow | LangGraph | 适合有状态、多步骤、可恢复的 Agent 工作流；可先以接口抽象接入 |
| 异步任务 | Celery + Redis | MVP 阶段满足后台 Job 调度；规模扩大后可评估更强工作流引擎 |
| 元数据 | PostgreSQL | 事务、关系和 JSON 字段支持成熟 |
| 向量检索 | pgvector | MVP 阶段减少组件数量，支持问题/知识检索 |
| 对象存储 | MinIO | 私有化保存日志、数据集、报告和模型制品 |
| 版本控制 | Git | 管理 Agent、Prompt、工具和配置变更 |
| 实验追踪 | MLflow | 记录参数、指标、模型和实验制品 |
| 模型服务 | vLLM 或现有模型 Endpoint | 与具体推理后端解耦，通过 Adapter 接入 |
| 可观测性 | OpenTelemetry + Prometheus + Grafana | Trace、Metrics 和 Dashboard |
| 容器化 | Docker / Docker Compose | 本地部署和 MVP；生产环境可迁移 Kubernetes |

技术选型强调模块化和 Adapter 边界，避免平台核心与 LangGraph、Celery 或某一模型服务形成不可替换的强耦合。

## 9. 私有化部署架构

### 9.1 MVP 单机部署

```text
Private Server
├── reverse-proxy (optional)
├── web-ui
├── api (FastAPI)
├── worker (Celery)
├── scheduler
├── postgres (+ pgvector)
├── redis
├── minio
├── mlflow (optional in first iteration)
└── observability (Prometheus / Grafana / OTel Collector)

External / Internal Model Endpoint
└── vLLM or enterprise model service
```

MVP 可用 Docker Compose 将 API、Worker、PostgreSQL、Redis 和 MinIO 部署在一台服务器上。执行任务的容器应与 API 容器隔离；不要让不可信 Agent 任务直接获得宿主机特权。

### 9.2 生产化演进

- API、Worker、Scheduler 分开部署并支持水平扩展。
- 数据库采用备份、恢复演练和容量监控；对象存储设置生命周期和备份策略。
- 执行面使用独立节点池或 Kubernetes Job，配合 NetworkPolicy、ResourceQuota 和 Secret 管理。
- 统一身份认证、RBAC、审计、TLS 和密钥管理。
- 建立模型 Endpoint 健康检查、限流、熔断和成本预算。
- 对关键服务制定 RPO/RTO，并验证故障恢复流程。

## 10. MVP 实施计划（12 周建议）

| 阶段 | 周期 | 交付内容 | 验收重点 |
|---|---:|---|---|
| Phase 0：基础设施 | 第 1–2 周 | 仓库、Compose、数据库、API 骨架、身份与配置 | 一键启动、健康检查、基础审计 |
| Phase 1：任务与资产 | 第 3–4 周 | Task CRUD、Task Run、Asset/Version 管理 | 任务可创建、执行并追溯到资产版本 |
| Phase 2：执行与评估 | 第 5–6 周 | Execution Adapter、日志、指标、Evaluation | 运行结果可复现，评估报告可查询 |
| Phase 3：RSI 提案 | 第 7–8 周 | Issue Detection、根因假设、Proposal | 能从失败/退化样例生成带证据的提案 |
| Phase 4：实验与审批 | 第 9–10 周 | Candidate、Baseline 对照、实验报告、审批 | 候选必须经过评估和人工审批才能晋级 |
| Phase 5：端到端验收 | 第 11–12 周 | Dashboard、回滚、审计、安全加固 | 完成端到端闭环与故障/回归演练 |

### 10.1 MVP 验收场景

1. 创建一个通用任务并绑定 Agent、Prompt 和模型配置版本。
2. 执行任务，采集输入、输出、日志、Trace 和资源指标。
3. 注入一个可复现的问题，例如 Prompt 变更导致任务成功率下降。
4. 系统自动发现指标退化并创建 Issue。
5. RSI Engine 生成包含证据、根因假设和验证计划的 Proposal。
6. 创建 Candidate，与 Baseline 在固定数据集上进行对照实验。
7. 自动评估给出 PASS/FAIL/INCONCLUSIVE 和差异报告。
8. Reviewer 批准后才允许 Promotion；拒绝时记录原因。
9. 发布后持续监控，触发回滚条件时能恢复到上一个稳定版本。

## 11. V1 Starter Kit 当前实现范围

此前提供的 `rsi-platform-v1-starter-kit.zip` 是用于启动开发的工程骨架，不应被视为已经实现完整 RSI 能力的生产系统。

已包含的基础内容：

- FastAPI 应用入口和基础 API。
- PostgreSQL 初始化 Schema。
- 数据库 Session / Model 基础结构。
- Workflow 服务，覆盖任务执行、实验、候选和审批的基础流程。
- Mock ExecutionAdapter 和 Mock EvaluationAdapter。
- Dockerfile、Docker Compose、`.env.example` 和依赖清单。
- OpenAPI 文件与 Demo Flow 脚本。

当前限制：

- Execution Adapter 仍是 Mock，不代表真实 Agent Sandbox 或生产执行环境。
- Evaluation Adapter 使用模拟评分，不能作为真实优化收益或发布依据。
- LangGraph、Celery 等组件尚未完成生产级集成。
- 完整 RBAC、Sandbox 隔离、密钥管理、审计策略和生产级发布/回滚仍需开发。
- 知识库、Skill 管理、复杂调度和分布式执行仍属于后续工作。

### 11.1 Starter Kit 启动方式

```bash
cp .env.example .env
# 修改 .env 中的数据库、对象存储等密码和配置

docker compose up --build -d
```

常用入口（以 Compose 配置实际映射端口为准）：

- API 文档：`http://localhost:8000/docs`
- Health：`http://localhost:8000/health`
- MinIO Console：`http://localhost:9001`

运行 Demo：

```bash
docker compose exec api python scripts/demo_flow.py
```

## 12. 关键风险与待决策事项

1. **评估可信度**：Judge 模型偏差、数据集污染和样本不足可能造成错误晋级，需要确定性测试与人工抽检兜底。
2. **执行安全**：Agent 可能执行任意代码或调用高权限工具，必须在隔离执行面内运行。
3. **递归漂移**：自动提出的改进可能在局部指标上变好、整体能力变差，需要长期回归集和多维度门槛。
4. **成本失控**：自动实验可能产生大量模型调用和 GPU/NPU 消耗，需要预算、并发限制和停止策略。
5. **资产一致性**：模型、Prompt、工具、数据集和环境版本必须共同固化，否则实验无法复现。
6. **人类审批质量**：审批界面必须展示足够证据，而非只显示一个总分或“建议通过”。
7. **可回滚性**：每次 Promotion 必须记录前一稳定版本，并验证回滚路径真实可用。

建议在下一阶段优先明确：任务类型与首批目标场景、执行 Sandbox 技术、评估数据集与验收阈值、身份认证/RBAC 方案，以及生产部署是否采用 Kubernetes。

---

## 附录 A：端到端对象关系

```text
Task
 └── TaskRun
      ├── Execution
      ├── EvaluationResult
      └── Issue
           └── ImprovementProposal
                └── Candidate
                     ├── Experiment(s)
                     │    └── ExperimentResult
                     ├── Approval
                     └── Deployment
                          └── Rollback Reference
```

## 附录 B：设计边界总结

- 平台定位是**通用任务平台**，不是只服务于单一模型或单一 Agent 的调优工具。
- 自动化程度是**自动发现问题、自动分析并提出方案**。
- Candidate 和实验可以自动创建、执行和评估，但**生产晋级必须人工批准**。
- 部署目标是**本地服务器/私有化环境**，外部模型服务可通过 Adapter 接入。
- Starter Kit 是 MVP 起点，Mock 执行和模拟评估必须在生产使用前替换。