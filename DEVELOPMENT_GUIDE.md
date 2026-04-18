# Agent 开发速览

> 维护规则：当代码修改影响到项目入口、核心数据流、数据库主表、关键接口或常见开发注意点时，必须同步更新本文件。  
> 最后更新时间：2026-04-17 16:08:42 北京时间

## 1. 项目目标
这是一个“采购领域数据智能分析工作台 + 本体建模编辑器”。当前主运行载体已经切换为 `eragent-front/` + `eragent/`：`/` 负责采购分析 Agent 工作台，`/editor` 负责本体图谱编辑、属性维护、模板管理与 Neo4j 发布；后端负责元数据、模板和历史模型快照存储。当前运行模式以本地 SQLite/PostgreSQL + Neo4j 为主。

## 2. 代码入口
- 一键启动脚本：[start.sh](/Users/iui/Desktop/dev/pro_agent_claude/start.sh)
- 前端 SPA 入口：[eragent-front/src/App.tsx](/Users/iui/Desktop/dev/pro_agent_claude/eragent-front/src/App.tsx)
- 前端工作台首页（`/`）：[eragent-front/src/components/ChatWindow.tsx](/Users/iui/Desktop/dev/pro_agent_claude/eragent-front/src/components/ChatWindow.tsx)
- 前端本体建模页（`/editor`）：[eragent-front/src/components/editor/OntologyEditorWorkspace.tsx](/Users/iui/Desktop/dev/pro_agent_claude/eragent-front/src/components/editor/OntologyEditorWorkspace.tsx)
- 画布核心：[eragent-front/src/components/editor/EditorCanvas.tsx](/Users/iui/Desktop/dev/pro_agent_claude/eragent-front/src/components/editor/EditorCanvas.tsx)
- 右侧检查器：[eragent-front/src/components/editor/RightPanel.tsx](/Users/iui/Desktop/dev/pro_agent_claude/eragent-front/src/components/editor/RightPanel.tsx)
- 全局状态：[eragent-front/src/store/editorStore.ts](/Users/iui/Desktop/dev/pro_agent_claude/eragent-front/src/store/editorStore.ts)
- 后端入口：[eragent/api/main.py](/Users/iui/Desktop/dev/pro_agent_claude/eragent/api/main.py)
- 前端静态托管入口：[eragent/api/main.py](/Users/iui/Desktop/dev/pro_agent_claude/eragent/api/main.py)
- Editor 路由：[eragent/api/routes/editor.py](/Users/iui/Desktop/dev/pro_agent_claude/eragent/api/routes/editor.py)
- Editor 领域服务：[eragent/core/editor/service.py](/Users/iui/Desktop/dev/pro_agent_claude/eragent/core/editor/service.py)
- Editor 仓储与基线元数据：[eragent/core/editor/repository.py](/Users/iui/Desktop/dev/pro_agent_claude/eragent/core/editor/repository.py)
- 表模型设计文档（字段级明细）：[本体建模编辑器表模型设计文档.md](/Users/iui/Desktop/dev/pro_agent_claude/本体建模编辑器表模型设计文档.md)

## 3. 前端关键数据流
- `eragent-front` 现在是同一前端服务下的双入口 SPA：`/` 为工作台主页，`/editor` 为本体建模副页面。
- `eragent` 现在可在检测到 `eragent-front/dist` 时直接托管该 SPA；生产环境可通过同一 FastAPI 服务同时提供 API、`/` 和 `/editor`。
- 仓库内当前只保留 `eragent/` 与 `eragent-front/` 两个正式工作区，不再保留旧工程备份。
- 工作台主界面由 [eragent-front/src/components/ChatWindow.tsx](/Users/iui/Desktop/dev/pro_agent_claude/eragent-front/src/components/ChatWindow.tsx) 负责，会话状态编排在 [eragent-front/src/hooks/useChatSessions.ts](/Users/iui/Desktop/dev/pro_agent_claude/eragent-front/src/hooks/useChatSessions.ts)，消息发送在 [eragent-front/src/hooks/useMessageSending.ts](/Users/iui/Desktop/dev/pro_agent_claude/eragent-front/src/hooks/useMessageSending.ts)。
- 首页工作台主链路通过 [eragent-front/src/services/api.ts](/Users/iui/Desktop/dev/pro_agent_claude/eragent-front/src/services/api.ts) 调用 `POST /api/v1/analyze`；会话列表、消息历史和删除由 `api/v1/sessions*` 提供。
- Trace 详情通过 `GET /api/v1/traces/{trace_id}` 拉取，用于前端弹窗查看分析链路。
- 编辑器样式沿用原本体建模页实现，只迁移结构和接口，不改视觉语言。
- 编辑器页不再保留任何 Agent 相关 UI 或 Graphiti 发布入口，仅保留建模、bundle 导入导出和 Neo4j 发布。
- 首页 Agent 的产品定位已统一为“采购领域数据智能分析助手”，不再使用“本体建模助手”的对外话术。
- 工作台首页已取消独立页面头部，统一由对话面板头部承载标题与入口；页面采用 `h-screen` 结构避免整页上下滚动。
- 工作台 Agent 已支持“历史会话 + 新建会话 + 会话切换 + 历史会话栏收起/展开”，状态持久化在 `localStorage`（key: `ontology-agent-workspace-v1`）。
- 工作台当前会话支持一键清空：仅重置当前会话的标题、消息和图回显，不删除其他历史会话，也不会清空整个本地会话存档。
- 历史会话“收起=完全隐藏侧栏”，收起/展开开关固定在对话头部，避免侧栏边缘误触与无效位移动画。
- 历史会话栏标题与内容已统一中文；“新会话/打开本体建模”降级为低强调按钮，避免主流程视觉干扰。
- Neo4j 连接统一通过 `eragent/config/config.yaml` + 环境变量覆盖控制；若认证失败应先检查 `NEO4J_URI/NEO4J_USER/NEO4J_PASSWORD/NEO4J_DATABASE`。
- 所有节点、边、模板、分类都放在 `editorStore`。
- `EditorCanvas` 负责把 Zustand 状态同步到 vis-network `DataSet`。
- 本体建模画布已移除左上角“知识图谱”标识；右下角工具组现支持“圆形排列 / 方形队列 / 自适应视图”。
- 建模画布工具组已新增“恢复布局”按钮：会记录进入排列模式前的原始节点坐标，并以动画方式恢复，不做多级历史栈；圆形/方形/恢复三种布局切换统一使用带轻微回弹的 spring 式位移动画。进入圆形/方形排列后会锁定为无物理模式，切换不同排列不会覆盖原始快照；只有执行“恢复布局”后，才重新打开自由物理效果。为降低卡顿，排列切换不再追加额外的 `fit` 视口动画。
- `EditorCanvas` 现在会同步节点 `x/y` 坐标变更；拖拽节点结束和手动排列后，位置会回写到 store，保存模型时可持久化。
- 实体节点颜色已统一收敛为“实体分类驱动”：模板创建时选择的分类决定节点颜色；模型加载、bundle 导入、分类变更后都会按当前 `category -> visColor` 重新解析，避免节点回退成同一种默认色。
- 属性子节点只是画布辅助节点，`type === 'property'`，保存时必须过滤。
- `RightPanel` 既能编辑实体节点，也能编辑属性子节点对应的父属性数据。
- 节点检查器里的属性定义列表已支持逐项收起/展开，且默认收起；属性区现在是统一边框的列表式折叠检查器，展开/收起指示改为内嵌在摘要行里的轻量箭头，不再使用独立折叠按钮；摘要行把类型、分类、标签都收敛为同层级元信息文本，删除动作默认弱化并仅在 hover/focus 时强调，展开后在同一列表项内显示全宽编辑区。
- `RightPanel` 也负责边级关系元数据编辑，当前支持 `relationCategoryId`、`relationTypeCode`、`sourcePropCode`、`targetPropCode`、`cardinality`、`description`、`isTransitive`、`isSymmetric`、`sourceFilterContent`、`targetFilterContent`、`joinConditionContent`、`relationAttributes`。
- 本体建模页（`/editor`）不再挂载 Agent 弹窗，Agent 交互统一放在工作台主页。
- `eragent-front/src/components/editor/LeftSidebar.tsx` 与 `CategoryManagerModal.tsx` 已改为直接调用 `eragent` 的 editor API，分类/模板维护不再只做前端本地状态编辑。
- 首页工作台主链路通过 `POST /api/v1/analyze` 进入编排器，不再依赖独立的 legacy `/api/v1/agent/*` 接口。

## 4. 后端关键表
- 元数据字典：`ontology_domains_t`、`ontology_entity_categories_t`、`ontology_property_categories_t`、`ontology_property_types_t`、`ontology_relation_categories_t`、`ontology_relation_types_t`、`ontology_source_metadata_t`、`ontology_tags_t`、`ontology_tags_rels_t`
- 本体核心定义：`ontology_entities_t`、`ontology_properties_t`、`ontology_relations_t`
- 编辑器辅助层：`ontology_editor_workspaces_t`、`ontology_editor_drafts_t`、`ontology_editor_versions_t`、`ontology_editor_publish_records_t`
- 历史版本的节点/边快照不再单独拆表，统一保存在 `ontology_editor_versions_t.snapshot_json`

## 5. 发布与交换格式
- 当前主发布格式：Neo4j Cypher（确定性、可直接执行）。
- Neo4j 导出已升级为完整本体图建模：实体、属性、关系，以及实体分类、属性分类、属性标签、关系分类、关系标签都可在图中查询。
- `bundle` 导出现在额外携带实体分类、属性分类、业务标签、关系分类主数据，跨环境导入后仍能显示中文名。
- `bundle` 当前同时保留“内部 ID / 编码字段”和“可读名称字段”：
- 节点会导出 `type`、`entity_category`、`domainCode`、`sourceMetadataTableName`
- 属性会导出 `categoryId`、`category`、`tagIds`、`tags`、`propTypeCode`、`sourceMetadataColumnName`、`constraints`
- 关系会导出 `relationCategoryId`、`relation_category`、`relationTagIds`、`relation_tags`、`relationTypeCode`、`sourcePropCode`、`targetPropCode`、`sourceFilterContent`、`targetFilterContent`、`joinConditionContent`、`relationAttributes`
- 导入时优先回放这些 ID/编码字段；如果只有可读名称，也应依赖 metadata 主数据进行补齐。
- Neo4j 发布默认以“当前画布快照”为输入，后端会先保存同一份快照为新版本，再生成发布文件，保证“当前画布是什么，发布结果就是什么”。
- Neo4j Cypher 中的实际关系类型优先使用 `relationTypeCode`；若未填写，再回退到边的展示名称。
- 核心接口：
- `POST /api/v1/editor/publish`：默认发布入口。接收当前画布快照，保存为一个新的 `PUBLISHED` 版本，并返回 Neo4j Cypher 文件。
- `POST /api/v1/editor/models/{model_id}/publish?target=neo4j`：对已保存版本重新发布，保持原版本 `model_id` 不变，把版本状态更新为 `PUBLISHED`，并补一条发布记录。
- `GET /api/v1/editor/models/{model_id}/export?target=bundle`：仅用于跨环境迁移导出 bundle（本系统可再导入）。
- `POST /api/v1/editor/models/import`：导入 bundle/简化 JSON，并同步补齐 metadata 主数据后落为新历史快照。

## 6. 分析链路（当前主运行链路）
- 当前工作台主接口：`POST /api/v1/analyze`，由 [eragent/api/routes/analyze.py](/Users/iui/Desktop/dev/pro_agent_claude/eragent/api/routes/analyze.py) 接收请求并返回结构化 `AnalysisResult`。
- 分析编排入口：[eragent/core/orchestrator/orchestrator.py](/Users/iui/Desktop/dev/pro_agent_claude/eragent/core/orchestrator/orchestrator.py)。
- 意图路由：[eragent/core/orchestrator/router.py](/Users/iui/Desktop/dev/pro_agent_claude/eragent/core/orchestrator/router.py)，负责关键词规则、Chroma 种子和 LLM 分类的三级路由。
- P2P Agent：[eragent/modules/p2p/agent.py](/Users/iui/Desktop/dev/pro_agent_claude/eragent/modules/p2p/agent.py)；核心业务工具在 [eragent/modules/p2p/tools.py](/Users/iui/Desktop/dev/pro_agent_claude/eragent/modules/p2p/tools.py)。
- Neo4j 运行期开关与连接参数统一由 `eragent/config/config.yaml` + 环境变量覆盖控制；图库封装在 [eragent/core/knowledge/graph.py](/Users/iui/Desktop/dev/pro_agent_claude/eragent/core/knowledge/graph.py)。
- 会话相关接口位于 `api/v1/sessions*`，前端通过 `useChatSessions` 保持本地会话与后端会话同步。
- Trace 详情接口为 `GET /api/v1/traces/{trace_id}`，用于前端查看当前分析链路耗时与节点执行细节。
- 旧 Neo4j 问答链路、Graphiti 记忆链路和 legacy `/api/v1/agent/*` 接口已经移出仓库，不再作为主运行路径。

## 7. 常改文件
- 改画布交互：`EditorCanvas.tsx`
- 改右侧属性面板：`RightPanel.tsx`
- 改 editor 前端：`eragent-front/src/components/editor/*.tsx` + `eragent-front/src/store/editorStore.ts`
- 改 editor 接口字段：`eragent/api/schemas/editor.py` + `eragent/api/routes/editor.py`
- 改 editor 数据结构：`eragent/core/editor/*.py` + `eragent/migrations/versions/0008_editor_core_refactor.py`

## 8. 常见注意点
- 属性节点 ID 形如 `parentId-prop-index`，依赖这个规则回查父属性。
- 保存模型前必须过滤属性辅助节点和属性虚线边。
- 分类和标签展示优先显示中文名，不直接显示内部 ID。
- `relationTagIds` 当前是边自身维护的自由字符串，不依赖单独的关系标签字典表。
- 后端统一使用 Python 3.11+（推荐 `eragent/.venv`），低于 3.11 不作为当前主工程支持范围。
- 清理旧代码前先用 `rg` 确认没有引用。
- Agent 问答不应直接依赖固定业务词（如 PO/PR）；优先通过 Neo4j 实体名/属性名检索返回上下文。
- 编码规范以可维护性为硬约束：不要继续堆临时补丁、重复分支和职责混乱的实现；当局部结构已经失控时，应先重构再继续开发。
- 仓库级具体编码规范以 [eragent/AGENTS.md](/Users/iui/Desktop/dev/pro_agent_claude/eragent/AGENTS.md) 为准；涉及页面膨胀、职责混写、重复逻辑、多层条件分支时，不应继续叠加开发，需先做局部重构。
- 若终端环境对本机 `bolt://127.0.0.1:7687` 有沙箱限制，需在有权限的上下文启动后端或直接以提权方式执行图查询校验；否则会表现为 Neo4j `Operation not permitted`。

## 9. 最小自检
- 一键启动：仓库根目录执行 `./start.sh`
- `./start.sh` 仅对默认本地 SQLite 开发库 `eragent/.data/eragent-dev.db` 提供自愈逻辑：若检测到历史失败迁移留下的半应用数据库（例如 `alembic_version` 停在 `0007_editor_module`，但 `0008` 目标表已部分存在），会自动删除该损坏开发库并重新执行迁移；不会自动删除自定义 `DATABASE_URL` 指向的其他 SQLite 文件。
- 前端构建：`cd eragent-front && npm install && npm run build`
- 前端 lint：`cd eragent-front && npm run lint`
- 后端启动：`cd eragent && source .venv/bin/activate && alembic upgrade head && uvicorn api.main:app --reload`
- 同服务验证：先执行 `cd eragent-front && npm run build`，再执行 `cd eragent && source .venv/bin/activate && uvicorn api.main:app --reload`，确认 `GET /` 与 `GET /editor` 均返回前端页面、`GET /api/v1/editor/categories/entities` 仍返回 JSON。
- 后端语法检查：`python3 -m compileall eragent/api eragent/core`
- 修改模型加载/保存逻辑后，至少手动验证一次“保存 -> 重新加载 -> 编辑属性/关系 -> bundle 导出 -> bundle 导入 -> 当前画布发布 -> 已保存版本重发”链路。
