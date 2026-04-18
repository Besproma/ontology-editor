# eragent 开发规范

## 适用范围
- 后端主工程位于 `eragent/`。
- 前端主工程位于 `eragent-front/`。
- 根目录不再保留旧 `backend/`、`frontend/` 工作区，也不在仓库内保留迁移备份目录。
- 新功能默认落在 `eragent/` 或 `eragent-front/`，不新增平行工程。

## 当前目标
- `eragent/` 是唯一后端运行时与后端规范基线。
- `eragent-front/` 是唯一前端运行时与编辑器/工作台 UI 基线。
- 本体建模编辑器仅保留建模能力、`bundle` 导入导出和 Neo4j 发布。
- 不恢复旧 Agent Chat、旧图回显工作台、Graphiti 发布等已剔除交互。
- 所有实现按正式生产版本标准评估，不接受临时兜底式实现。

## 目录分工

### 后端 `eragent/`
- `api/main.py`：FastAPI 入口、静态资源托管、路由挂载。
- `api/routes/`：REST 路由；`editor.py`、`analyze.py`、`sessions.py`、`traces.py` 为主要入口。
- `api/schemas/`：API 请求/响应模型。
- `config/`：`config.yaml`、`settings.py`、配置解密与环境变量覆盖。
- `core/database/`：统一 SQLAlchemy engine / session / repository 基础设施。
- `core/editor/`：建模编辑器领域模型、仓储、服务、Neo4j 导出。
- `core/chat/`：会话持久化。
- `core/memory/`：长期记忆与分析报告存储。
- `core/observability/`：trace、middleware、checkpointer、可观测性表。
- `core/knowledge/`：Neo4j / Chroma 访问封装。
- `core/orchestrator/`：意图路由、DAG、分析编排。
- `modules/p2p/`：P2P 分析 Agent、规则、工具、提示词。
- `migrations/`：Alembic 迁移目录。
- `tests/`：后端单元、集成、HTTP 测试。

### 前端 `eragent-front/`
- `src/App.tsx`：SPA 路由壳，承载 `/` 与 `/editor`。
- `src/components/ChatWindow.tsx`：工作台主界面。
- `src/components/editor/`：建模编辑器 UI。
- `src/store/editorStore.ts`：建模状态单一事实源。
- `src/services/`：工作台 API 与会话服务。
- `src/lib/api.ts`：编辑器 API client 与类型。
- `src/types/`：前端 API 类型定义。

## 工程原则
- 以生产标准交付：配置完整、行为可观测、失败可定位、默认值可解释。
- 禁止 `except: pass`、静默吞错、假成功返回。
- 数据库结构变更必须走 Alembic 迁移，不依赖 `create_all` 兜底。
- `eragent/` 内统一使用不带 `eragent.` 前缀的绝对导入。
- Python 目标运行时为 `>= 3.11`。
- 命名必须准确表达业务语义；出现重复逻辑时优先抽取复用。
- 不保留大段注释掉的历史代码、一次性兼容分支和魔法数字/魔法字符串。
- 如果需求只能通过复制旧分支、继续膨胀单文件、插入特殊 case 才能完成，先做局部重构再继续。

## 后端约束
- route 只负责入参校验、异常转换、响应封装；业务逻辑进入 service / repository。
- 数据库、Neo4j、Chroma、OWL 推理、可观测性不要混写在一个函数里。
- 编辑器相关能力统一落在 `api/routes/editor.py`、`api/schemas/editor.py`、`core/editor/`。
- 配置统一从 `config/settings.py` 与 `config/config.yaml` 进入；不要在 service 内散落读取环境变量。
- 编辑器发布仅保留 Neo4j 发布；不要重新引入 Graphiti 发布链路。
- 涉及导入导出、模型快照、图发布等重逻辑时，至少补最小可验证测试。
- Agent 相关编排与工具调用必须基于 LangChain 或 LangGraph。

## 前端约束
- 视觉层面保持当前编辑器样式，不做无关改版；如调整交互结构，必须同步理顺组件边界和状态流。
- `App.tsx` 和页面级组件只做页面编排，不承担大段数据转换和复杂业务逻辑。
- `editorStore` 是建模状态单一事实源；不要在组件树里复制同构状态。
- API 响应必须先定义类型再消费，禁止把后端数据当 `any` 透传。
- 工作台 API 统一走 `src/services/`；编辑器 API 统一走 `src/lib/api.ts`。
- 现有 `/` 与 `/editor` 在同一个前端服务中承载，后续不要拆出第二套并行 UI。

## 联调与验证

### 后端
```bash
cd eragent
pip install -e ".[dev]"
alembic upgrade head
pytest --cov=. --cov-report=term-missing --cov-fail-under=90
uvicorn api.main:app --reload
```

### 前端
```bash
cd eragent-front
npm install
npm run lint
npm run build
npm run dev
```

### 联调最低要求
- 手动验证 `/` 与 `/editor` 都能访问。
- 验证 `GET /api/v1/editor/categories/entities` 正常返回。
- 编辑器关键链路至少覆盖：分类加载、节点拖拽、模型保存、模型回读、导入、导出、Neo4j 发布。
- 涉及会话或分析链路时，额外验证 `sessions`、`analyze`、`traces` 三组接口。

## 文档维护
- 修改项目入口、核心数据流、数据库主表、关键接口、编辑器导入导出、Neo4j 发布或分析链路时，必须同步更新根目录 `DEVELOPMENT_GUIDE.md`。
- 历史决策、兼容性限制、迁移策略变化，更新根目录 `AGENT_DEVELOPMENT_DOC.md`。
- `DEVELOPMENT_GUIDE.md` 的最后更新时间需要精确到秒，并明确写“北京时间”。

## 提交要求
- 建议使用 Conventional Commits：`feat:`、`fix:`、`refactor:`、`docs:`
- 每次提交只解决一类问题，不把前后端无关修改混在一起。
- PR 需要说明修改目标、影响路径、验证方式；涉及编辑器 UI 时附必要截图或录屏。
