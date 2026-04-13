# 仓库开发规范

## 仓库定位
- 当前仓库处于“本体建模编辑器并入 `eragent/`”的过渡阶段。
- `eragent/` 是主工程、最终运行时与开发规范基线；新功能默认优先落在 `eragent/`。
- `backend/` 与 `frontend/` 当前主要作为建模编辑器迁移来源；除迁移、回归对照、数据导出验证外，不再继续扩展其中的 Agent 能力。
- 合并目标是保留本体建模编辑器能力，舍弃当前项目中的 Agent 聊天、图查询工作台、Neo4j 问答辅助等交互层。
- 所有实现按正式生产版本标准评估，不接受“先顶一下”的 MVP 心态或临时方案。

## 项目结构
### 主工程 `eragent/`
- `eragent/api/`：FastAPI 入口、REST 路由、Pydantic schema。
- `eragent/api/routes/`：当前包含 `analyze.py`、`sessions.py`、`traces.py`；建模编辑器落地时应新增独立 editor route，而不是继续膨胀现有路由。
- `eragent/config/`：`config.yaml`、`settings.py`、敏感配置处理，统一配置入口。
- `eragent/core/database/`：统一 SQLAlchemy engine / session / repository 基础设施。
- `eragent/core/chat/`：会话持久化。
- `eragent/core/memory/`：长期记忆与报告存储。
- `eragent/core/observability/`：trace、middleware、checkpointer、可观测性表。
- `eragent/core/ontology/`：OWL 加载与推理。
- `eragent/core/orchestrator/`：意图路由、DAG、Agent 编排。
- `eragent/modules/p2p/`：P2P 业务 Agent、规则、prompt、工具。
- `eragent/migrations/`：Alembic 迁移目录，数据库变更必须走这里。
- `eragent/tests/`：单元、集成、HTTP 测试，覆盖率基线 90%。

### 迁移来源 `backend/`
- `backend/app/api/v1/endpoints/editor.py`：现有建模编辑器后端入口，承载 categories / templates / models / import / export / publish 多类能力，迁移时必须拆分职责。
- `backend/app/schemas/editor.py`：现有编辑器请求/响应契约来源。
- `backend/app/models/template_models.py`：模板与关系模板。
- `backend/app/models/metadata_models.py`：实体分类、属性分类、业务标签、关系分类。
- `backend/app/models/config_models.py`：模型快照、节点配置、边配置。
- `backend/app/services/model_exchange_service.py`：Neo4j / Graphiti / bundle 导入导出能力来源。
- `backend/app/api/v1/endpoints/agent.py` 与 `backend/app/services/agent_service.py`：属于本次合并剔除范围，不作为目标架构继续演进。

### 迁移来源 `frontend/`
- `frontend/src/app/editor/page.tsx`：当前建模编辑器入口。
- `frontend/src/components/editor/`：建模编辑器主要 UI；保留 `OntologyEditorWorkspace`、`LeftSidebar`、`EditorCanvas`、`RightPanel` 及相关建模弹窗的迁移价值。
- `frontend/src/store/editorStore.ts`：当前建模状态与动作来源。
- `frontend/src/app/page.tsx`、`AgentChatPanel.tsx`、`AgentGraphWorkspace.tsx`、`AgentGraphCanvas.tsx`：当前 Agent 工作台/图回显界面，属于合并剔除范围。

### 可选前端壳
- 当前仓库另有 `eragent-front/`；若后续决定由其承接合并后的 UI，也必须遵循本规范。
- 在前端承载位未明确前，不要在多个前端工程中长期双写同一套编辑器功能。

## 启动与构建
主工程 `eragent/`：
- `cd eragent`
- `pip install -e ".[dev]"`
- `alembic upgrade head`
- `uvicorn api.main:app --reload`
- `pytest --cov=. --cov-report=term-missing --cov-fail-under=90`

迁移源 `frontend/`：
- `cd frontend`
- `npm run dev`
- `npm run lint`

迁移源 `backend/`：
- 仅在对照现有编辑器接口或导出行为时使用，不作为长期主后端继续开发。
- 若必须启动：`cd backend && uvicorn app.main:app --reload`

## 核心开发原则
- 以 `eragent/` 的生产标准为基线：配置完整、行为可观测、可关闭、可调参。
- 不接受“临时兜一下”“后面再重构”的实现；要么按目标架构落地，要么不要开始。
- 失败必须有明确日志、结构化错误或 metric；禁止 `except: pass`、静默吞错、假成功。
- 关键路径的写入、检索、淘汰、迁移必须补测试。
- 数据库结构变更必须通过 Alembic 迁移，不依赖 `create_all` 兜底。
- `eragent/` 内统一使用不带 `eragent.` 前缀的绝对导入。
- 目标运行时以 Python `>= 3.11` 为准；不要为新代码引入仅兼容旧运行时的约束。

## 代码风格
- 前端使用 TypeScript，缩进 2 空格。
- 后端使用 Python，遵循 PEP 8，缩进 4 空格。
- React 组件文件使用 `PascalCase`，变量和函数使用 `camelCase`。
- Python 命名使用 `snake_case`。
- 优先写清晰类型，避免 `any` 和裸 `dict[str, Any]` 透传。
- 命名必须准确表达业务语义；重复逻辑达到两处就要抽取复用。
- 一个文件只承载一个主要职责；页面负责组装，复杂逻辑下沉到 service / hook / util / store。
- 出现 3 层以上条件嵌套、多个分支重复判断同一语义、或一个组件/函数同时承担过多职责时，应先重构再继续开发。
- 禁止保留大段注释掉的历史实现、无引用旧代码、一次性兼容分支和散落的魔法数字/魔法字符串。

## 后端约束
- endpoint 只做入参校验、权限/异常转换和响应封装；业务逻辑进入 service / repository。
- 外部依赖按边界隔离：数据库、LLM、Neo4j、Chroma、OWL 推理、可观测性不要混写在一个函数里。
- 建模编辑器能力进入 `eragent/` 时，应拆成清晰模块，例如 `api/routes/editor.py`、`api/schemas/editor.py`、`core/editor/` 或 `modules/editor/`，不要把 legacy `editor.py` 整体照搬。
- 配置统一从 `eragent/config/settings.py` 和 `config.yaml` 进入；禁止在 service 内散落读取环境变量。
- 新增字段优先保持向后兼容，不随意改变既有接口语义。
- 涉及导入导出、图发布、模型快照等重逻辑时，至少补最小可验证测试或脚本。
- Agent 相关编排与工具调用必须基于 LangChain 或 LangGraph，不接受绕过框架的直连式实现。

## 前端与编辑器约束
- `page.tsx` 只负责页面编排和状态串联，不直接承载大段图计算、导入导出转换或复杂视觉逻辑。
- Zustand store 作为建模状态单一事实源，不在组件内复制同构状态。
- API 响应必须先定义类型再消费；禁止把后端返回当作 `any` 直接透传组件树。
- 合并到主工程时，只迁移建模编辑器本身；不要继续携带当前 Agent Chat、图回显工作台、Neo4j 对话 UI。
- 现有 `frontend/` 中的硬编码地址在迁移时必须改为统一 API client / env 配置。
- UI 调整不能只改表层样式；如交互结构不合理，要同步调整组件边界与状态流。
- 如果后续确认使用独立前端壳承载编辑器，先定目标壳，再迁移组件；不要在两个前端里长期双写功能。

## 合并与重构要求
- 迁移时优先收敛 legacy 结构中的重复模型和重复概念，不把 `backend/app/models/config.py` 与 `backend/app/models/config_models.py` 这类重叠结构原样带入主工程。
- 当前 `backend/app/api/v1/endpoints/editor.py` 同时承担路由、数据转换、导入导出、元数据同步等多种职责；迁移时必须拆分，而不是继续堆补丁。
- 当前 `frontend/src/components/editor` 中的 `Agent*` 组件与建模编辑器组件职责不同，迁移时必须分流处理，不能混合进入同一工作区。
- 对 legacy 代码的修改应服务于迁移或对照验证；不要在 legacy 架构上继续叠加长期需求。

## 触发重构的条件
- 修改一个功能时，需要顺手修补多个无关 bug 才能跑通。
- 新需求只能通过复制旧分支、叠加例外判断或插入特殊 case 才能实现。
- 同一个文件已经同时承担页面布局、状态编排、接口调用、数据转换、错误处理等多种职责。
- 命名已经不能准确表达语义，或者新人阅读代码无法在短时间内判断数据流向。
- 为了赶进度准备加入“先这样顶一下”的临时实现时，应停下来先做局部重构。

## 测试与自检
- `eragent/` 是主验证对象。提交前至少运行与改动直接相关的测试。
- 后端最低要求：`cd eragent && pytest --cov=. --cov-report=term-missing --cov-fail-under=90`
- 涉及数据库结构时执行 `cd eragent && alembic upgrade head`
- 前端最低要求：`cd frontend && npm run lint`
- 对编辑器关键链路做人工验证：分类加载、节点拖拽、模型保存、模型回读、导入、导出。
- 若迁移阶段需要对照 legacy 行为，再补充启动 `backend/` 做接口 smoke test，但不要以 legacy 通过替代主工程验证。

## 文档维护
- 当修改影响项目入口、核心数据流、数据库主表、关键接口、Agent 链路、可观测性链路、本体或图数据库接入时，必须同步更新 `DEVELOPMENT_GUIDE.md`。
- `DEVELOPMENT_GUIDE.md` 的最后更新时间需要精确到秒，并明确写“北京时间”。
- 历史决策、踩坑、兼容性限制、合并策略发生变化时，补充更新 `AGENT_DEVELOPMENT_DOC.md`。

## 提交与 PR
- 建议使用 Conventional Commits：`feat:`、`fix:`、`refactor:`、`docs:`
- 每次提交只解决一类问题，不把前后端无关修改混在一起。
- PR 需要说明修改目标、影响路径、验证方式，以及必要的 UI 截图或录屏。
- 迁移类 PR 必须明确说明“来源路径”和“目标路径”，避免 reviewer 无法追踪迁移关系。

## 配置与安全
- 不提交密钥、令牌、`.env` 内容和真实生产配置。
- 生产环境配置通过 `eragent/config/config.yaml` 与环境变量注入，不直接改代码中的连接信息。
- 调整 API 地址、数据库连接、Neo4j、Chroma、PostgreSQL、CORS 或导出目标时，前后端要一起验证。
- 敏感配置读取、加解密和注入方式必须遵循 `eragent/config/` 现有机制，不要新增平行入口。
