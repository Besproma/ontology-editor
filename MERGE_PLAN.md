# 本体建模编辑器并入 `eragent/` 实施清单

## 目标
将当前项目中的本体建模编辑器并入 `eragent/`，并以 `eragent/` 的工程体系、配置方式、数据库迁移规范和测试标准为主。当前项目中的 Agent 聊天与图回显能力不进入目标架构，仅保留建模编辑器相关能力。

## 当前结构结论
| 路径 | 现状 | 合并结论 |
| --- | --- | --- |
| `backend/` | 现有 FastAPI 编辑器与 Agent 混合后端 | 仅保留 editor domain 作为迁移来源 |
| `frontend/` | Next.js 建模编辑器 + Agent 工作台 | 仅迁移建模编辑器部分 |
| `eragent/` | 生产化 FastAPI + SQLAlchemy + Alembic + LangChain/LangGraph 主工程 | 作为唯一目标主工程 |
| `eragent-front/` | 独立前端壳，当前不在本次结构审查主范围内 | 如后续确认承接 UI，可作为候选载体 |

## Step-by-Step Checklist

### 1. 明确边界与验收口径
- [ ] 确认 `eragent/` 是唯一主工程，后续新能力默认只落在 `eragent/`。
- [ ] 确认保留范围：实体分类、属性分类、业务标签、关系分类、实体模板、模型快照、节点/边配置、模型导入导出、建模画布交互。
- [ ] 确认剔除范围：`backend/app/api/v1/endpoints/agent.py`、`backend/app/services/agent_service.py`、`frontend/src/app/page.tsx`、`frontend/src/components/editor/AgentChatPanel.tsx`、`frontend/src/components/editor/AgentGraphWorkspace.tsx`、`frontend/src/components/editor/AgentGraphCanvas.tsx`。
- [ ] 明确成功标准：合并后 editor 能独立完成分类维护、建模、保存、回读、导入、导出，且不依赖 legacy Agent 页面。

### 2. 盘点现有编辑器契约
- [ ] 梳理 `backend/app/api/v1/endpoints/editor.py` 中现有接口清单，并冻结迁移初版要兼容的能力边界。
- [ ] 重点记录以下接口契约：`/categories/entities`、`/categories/relations`、`/templates/entities`、`/models`、`/models/{id}`、`/models/{id}/publish`、`/models/{id}/export`、`/models/import`、`/categories/properties`、`/tags/business`、`/properties/{property_id}/tags`。
- [ ] 以 `backend/app/schemas/editor.py` 为基础，整理前端真实使用到的请求/响应字段，剔除未被消费的冗余结构。
- [ ] 记录 `frontend/src/components/editor/OntologyEditorWorkspace.tsx` 和 `frontend/src/store/editorStore.ts` 对后端接口的直接依赖点，建立 UI 到 API 的映射表。

### 3. 设计 `eragent/` 中的目标落位
- [ ] 在 `eragent/` 内为编辑器建立独立模块边界，建议至少拆为 `api/routes/editor.py`、`api/schemas/editor.py`、`core/editor/` 或 `modules/editor/`。
- [ ] 明确 editor 数据访问走 `eragent/core/database/` 统一 engine / session，不新增平行数据库入口。
- [ ] 明确 editor 配置走 `eragent/config/settings.py` 与 `config.yaml`，不再依赖 `backend/.env` 的 legacy 读取方式。
- [ ] 明确导入导出、图发布、元数据同步、模型快照分别由独立 service 承担，禁止继续堆在单个 route 文件中。

### 4. 迁移数据模型与 Alembic
- [ ] 盘点 legacy 表模型来源：`metadata_models.py`、`template_models.py`、`config_models.py`。
- [ ] 合并并去重 legacy 中概念重叠的模型定义，避免把 `backend/app/models/config.py` 与 `backend/app/models/config_models.py` 的并存结构原样搬进主工程。
- [ ] 在 `eragent/migrations/versions/` 新建 editor 相关 Alembic 迁移，统一创建分类、模板、模型快照、节点、边等表。
- [ ] 明确 editor 是否需要历史版本表、软删除字段、唯一索引、外键约束与默认种子数据，并在迁移中一次性落定。

### 5. 拆分并迁移后端能力
- [ ] 将 `backend/app/api/v1/endpoints/editor.py` 中的路由层、序列化层、元数据同步层、导入层、导出层分离。
- [ ] 迁移 `backend/app/services/model_exchange_service.py` 中真正属于建模编辑器的导入导出逻辑。
- [ ] 评估 `publish` 能力的保留范围；最低应保留 `bundle` 导入导出，Neo4j / Graphiti 发布是否继续保留要在此阶段定案。
- [ ] 为 editor route 提供结构化错误返回与日志，符合 `eragent/` 的生产级失败处理规范。

### 6. 迁移前端建模编辑器
- [ ] 从 `frontend/src/app/editor/page.tsx` 与 `frontend/src/components/editor/` 中提取纯建模编辑器组件。
- [ ] 保留 `OntologyEditorWorkspace`、`LeftSidebar`、`EditorCanvas`、`RightPanel`、分类/标签/模板管理弹窗和 `editorStore.ts`。
- [ ] 删除或隔离 Agent 专属 UI，不将 `Agent*` 组件带入目标编辑器工作区。
- [ ] 将前端内写死的 `http://127.0.0.1:8000` 替换为统一 API client 和环境配置。
- [ ] 为 editor API 建立明确的 TypeScript 类型定义，不再直接消费裸 JSON。

### 7. 确定前端承载位
- [ ] 明确合并后的建模编辑器前端是进入 `eragent-front/`、新增 `eragent` 配套前端，还是短期保留在现有 `frontend/` 作为迁移桥。
- [ ] 如果采用 `eragent-front/`，先完成 API client、路由壳和页面骨架，再迁移 editor 组件。
- [ ] 如果短期保留 `frontend/`，也要按目标 API 契约重接 `eragent/`，避免继续绑定 legacy `backend/`。
- [ ] 无论采用哪种前端壳，都不要长期维持两套功能并行演进。

### 8. 补齐测试与验证
- [ ] 为 editor 新增 `eragent/tests/unit/` 下的 schema、service、repository、route 测试。
- [ ] 为 editor 新增 `eragent/tests/integration/` 下的端到端流程验证，至少覆盖分类加载、模型保存、模型回读、导入、导出。
- [ ] 保证新增测试后 `cd eragent && pytest --cov=. --cov-report=term-missing --cov-fail-under=90` 仍然通过。
- [ ] 前端侧执行 `cd frontend && npm run lint` 或目标前端壳对应的 lint / build 校验。
- [ ] 人工 smoke test 至少覆盖：新建节点、编辑属性、保存模型、切换历史模型、导入 bundle、导出 bundle。

### 9. 文档与迁移说明
- [ ] 更新根目录 `AGENTS.md`，明确 `eragent/` 为主工程与 legacy editor 的迁移边界。
- [ ] 当代码改动真正落地后，同步更新 `DEVELOPMENT_GUIDE.md`，写明 editor 合并后的入口、数据流、数据库表与接口。
- [ ] 在 `AGENT_DEVELOPMENT_DOC.md` 记录关键迁移决策、放弃项、兼容性限制与回滚策略。
- [ ] 补一份“legacy editor API 到 eragent editor API”的映射说明，便于前后端协作与回归。

### 10. 切换与清理
- [ ] 完成 editor 对 `eragent/` 的切换后，停止继续扩展 legacy `backend/` 中的 Agent / editor 代码。
- [ ] 标记或移除已废弃的 legacy Agent 页面和接口，避免后续误开发。
- [ ] 清理迁移过程中产生的重复 schema、重复 service、临时兼容分支和无引用旧代码。
- [ ] 最终确认部署、配置、测试、文档均以 `eragent/` 体系为准，再进行后续功能开发。

## 建议的第一批落地任务
- [ ] 先把 editor 后端契约从 `backend/app/api/v1/endpoints/editor.py` 拆成可迁移的 service / schema / repository 设计稿。
- [ ] 紧接着在 `eragent/` 新建 editor 模块骨架和 Alembic 迁移。
- [ ] 然后迁移 `bundle` 导入导出与模型保存/回读，再接前端编辑器。
- [ ] 最后再决定 Neo4j / Graphiti 发布能力是否进入合并首期。
