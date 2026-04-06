# Agent 开发速览

> 维护规则：当代码修改影响到项目入口、核心数据流、数据库主表、关键接口或常见开发注意点时，必须同步更新本文件。  
> 最后更新时间：2026-04-07 00:22:26 北京时间

## 1. 项目目标
这是一个“采购领域数据智能分析工作台 + 本体建模编辑器”。主页面负责企业内部采购领域数据问答与图谱分析，`/editor` 副页面负责图谱编辑、属性维护、模板管理；后端负责元数据、模板和历史模型快照存储。当前运行模式以本地 SQLite 为主。

## 2. 代码入口
- 前端主页面（工作台）：[frontend/src/app/page.tsx](/Users/iui/Desktop/dev/pro_agent_claude/frontend/src/app/page.tsx)
- 前端本体建模页：[frontend/src/app/editor/page.tsx](/Users/iui/Desktop/dev/pro_agent_claude/frontend/src/app/editor/page.tsx)
- 画布核心：[frontend/src/components/editor/EditorCanvas.tsx](/Users/iui/Desktop/dev/pro_agent_claude/frontend/src/components/editor/EditorCanvas.tsx)
- 右侧检查器：[frontend/src/components/editor/RightPanel.tsx](/Users/iui/Desktop/dev/pro_agent_claude/frontend/src/components/editor/RightPanel.tsx)
- 建模页组合组件：[frontend/src/components/editor/OntologyEditorWorkspace.tsx](/Users/iui/Desktop/dev/pro_agent_claude/frontend/src/components/editor/OntologyEditorWorkspace.tsx)
- 全局状态：[frontend/src/store/editorStore.ts](/Users/iui/Desktop/dev/pro_agent_claude/frontend/src/store/editorStore.ts)
- 后端入口：[backend/app/main.py](/Users/iui/Desktop/dev/pro_agent_claude/backend/app/main.py)
- 核心接口：[backend/app/api/v1/endpoints/editor.py](/Users/iui/Desktop/dev/pro_agent_claude/backend/app/api/v1/endpoints/editor.py)

## 3. 前端关键数据流
- 路由结构已调整为：`/` 为工作台主页，`/editor` 为本体建模副页面。
- 工作台首页仅保留 Agent 主流程：左侧对话；识别到图读取后自动切为双栏，并在右侧展示图数据动画视图。
- 首页 Agent 的产品定位已统一为“采购领域数据智能分析助手”，不再使用“本体建模助手”的对外话术。
- 工作台首页已取消独立页面头部，统一由对话面板头部承载标题与入口；页面采用 `h-screen` 结构避免整页上下滚动。
- 工作台 Agent 已支持“历史会话 + 新建会话 + 会话切换 + 历史会话栏收起/展开”，状态持久化在 `localStorage`（key: `ontology-agent-workspace-v1`）。
- 历史会话“收起=完全隐藏侧栏”，收起/展开开关固定在对话头部，避免侧栏边缘误触与无效位移动画。
- 历史会话栏标题与内容已统一中文；“新会话/打开本体建模”降级为低强调按钮，避免主流程视觉干扰。
- 首页 Agent 工作台已改为单次调用 `/api/v1/agent/chat`；是否展示右侧图数据回显，完全依据后端返回的 `used_graph_tools + graph_context`，前端不再用关键词猜测。
- Tool-first 交互下，发送问题后只显示统一的“按需调用工具中”加载态；是否真的查图由后端 Agent 决定。
- 右侧图数据回显已进一步重构为独立的 `AgentGraphWorkspace`（`frontend/src/components/editor/AgentGraphWorkspace.tsx`），将画布、节点选择、详情检视从首页聊天状态中解耦。
- 图回显区交互改为“点击节点 -> 下方展示节点属性详情与关联关系”；底层画布由 `frontend/src/components/editor/AgentGraphCanvas.tsx` 负责。
- 首页右侧图回显已扩展为同时消费“本体实体 + 业务实例”两类节点；实例节点会展示字段值，不再只显示本体属性定义。
- `AgentGraphCanvas` 参考编辑器画布的思路改为增量同步 `vis-data DataSet`，不再每次清空重建整张图；小图仍保留一次短时布局动画与节点聚焦动画，大图则自动降级为静态布局以控制卡顿。
- 会话持久化到 `localStorage` 时不再保存 `graphContext`，避免每轮问答都序列化整份图数据导致主线程阻塞；图回显只保留在当前内存会话中。
- 聊天回答增加 30 秒超时中断；若超时或失败，前端立即弹窗提示并停止“整理回答中”加载态。
- 后端 `/api/v1/agent/chat` 与 `/api/v1/agent/context` 新增接口级超时保护与结构化错误返回（`detail.code/detail.message/recoverable`），前端优先透传后端错误消息给用户。
- Neo4j 连接建议通过 `backend/.env` 显式配置 `NEO4J_URI/NEO4J_USER/NEO4J_PASSWORD/NEO4J_DATABASE`，若认证失败应先在 Neo4j Desktop 重置密码再联调。
- Graphiti 记忆在缺少 `GRAPHITI_API_KEY` 或 `GRAPHITI_BASE_URL` 时会自动降级禁用，不影响 Neo4j 问答主链路可用性。
- 每个会话 ID 同时作为后端 `thread_id`，因此切换会话时会自动切换 Graphiti 记忆上下文。
- 所有节点、边、模板、分类都放在 `editorStore`。
- `EditorCanvas` 负责把 Zustand 状态同步到 vis-network `DataSet`。
- 属性子节点只是画布辅助节点，`type === 'property'`，保存时必须过滤。
- `RightPanel` 既能编辑实体节点，也能编辑属性子节点对应的父属性数据。
- `RightPanel` 也负责边级关系元数据编辑，当前支持 `relationCategoryId` 和自由输入的 `relationTagIds`。
- 本体建模页（`/editor`）不再挂载 Agent 弹窗，Agent 交互统一放在工作台主页。
- 首页 Agent 工作台主链路只调用 `/api/v1/agent/chat`；`/api/v1/agent/context` 保留给外部 RAG/调试场景。

## 4. 后端关键表
- `ontology_models`：一次保存对应一条历史记录。
- `ontology_nodes_config`：该次保存下的节点快照。
- `ontology_edges_config`：该次保存下的边快照。
- `ontology_entity_categories`：实体分类。
- `ontology_entities_template`：实体模板。
- `ontology_property_categories`：属性分类。
- `ontology_business_tags`：业务标签。
- `ontology_relation_categories`：关系分类。
- `ontology_property_tags`：属性与标签关联。

## 5. 发布与交换格式
- 当前主发布格式：Neo4j Cypher（确定性、可直接执行）。
- 同时支持 Graphiti episodes JSON（可按 episode 导入 Graphiti）。
- Neo4j 导出已升级为完整本体图建模：实体、属性、关系，以及实体分类、属性分类、属性标签、关系分类、关系标签都可在图中查询。
- `bundle` 导出现在额外携带实体分类、属性分类、业务标签、关系分类主数据，跨环境导入后仍能显示中文名。
- `bundle` / `graphiti` 的实体分类、节点属性、关系元数据导出优先使用中文名称，不再暴露 `type`、`categoryId`、`tagIds`、`relation_category_id` 这类内部 ID；导入时再按 metadata 或库内字典回填到对应 ID。
- 核心接口：
- `POST /api/v1/editor/models/{model_id}/publish?target=neo4j|graphiti`：发布并生成可导入 Neo4j/Graphiti 的文件，模型状态置为 `PUBLISHED`。
- `GET /api/v1/editor/models/{model_id}/export?target=bundle`：仅用于跨环境迁移导出 bundle（本系统可再导入）。
- `POST /api/v1/editor/models/import`：导入 bundle/简化 JSON，并同步补齐 metadata 主数据后落为新历史快照。

## 6. Neo4j 问答链路（Agent）
- 目标：模型发布到 Neo4j 后，为 LLM 提供“可检索上下文”，避免直接读库和幻觉。
- 查询服务：[backend/app/services/neo4j_query_service.py](/Users/iui/Desktop/dev/pro_agent_claude/backend/app/services/neo4j_query_service.py)
- Graphiti 记忆服务：[backend/app/services/graphiti_memory_service.py](/Users/iui/Desktop/dev/pro_agent_claude/backend/app/services/graphiti_memory_service.py)
- 问答服务：[backend/app/services/agent_service.py](/Users/iui/Desktop/dev/pro_agent_claude/backend/app/services/agent_service.py)
- 接口：
- `POST /api/v1/agent/chat`：返回结构化问答结果，至少包含 `reply`，并附带 `used_tools`、`used_graph_tools`、`graph_context`、`graphiti_memories`，供前端直接判断是否发生真实图查询。
- `POST /api/v1/agent/context`：返回结构化图查询结果，适合外部 LLM/RAG 管道直接消费。
- Agent 主链路已重构为真正的 Tool-first LangGraph 状态流：`bootstrap_messages -> agent_llm -> (ToolNode循环) -> finalize_reply`。
- 正常路径不再用规则做主意图分类；是否查图、是否取历史记忆，均由 LLM 在 tool calling 阶段自行决定。
- 系统提示词已进一步放宽：不再写“涉及某类问题就必须查图”，而是要求模型自行判断当前回答是否真的依赖系统里的图事实。
- 主链路失败时仍保留一个极窄的显式图请求兜底，但关键词只覆盖 `实体/属性/关系/图谱/neo4j/cypher` 等明确图查询表达，不再因为“采购”这类宽泛业务词直接触发图匹配。
- 图查询链路采用 LangChain 工具调用：`query_graph_context`（Neo4j）与 `search_graphiti_memory`（Graphiti）；其中 `query_graph_context` 为图事实问题的首选工具，`search_graphiti_memory` 仅用于补充跨轮上下文。
- `graph_context` 除 `matched_entities` 外，已补充 `related_entities`；当只返回 overview 时，`sample_entities` 也会附带属性详情，便于前端完整展示节点信息。
- `graph_context` 已进一步扩展为“本体 + 实例”双层结果：除 `matched_entities/related_entities/related_relations` 外，还会返回 `matched_instances/related_instances/related_instance_relations/instance_overview`。
- `matched_entities`、`related_entities`、`overview.sample_entities` 的属性数组都会在后端过滤空属性行，前端可直接展示而无需再清洗 `id/name/data_type` 为空的占位数据。
- 实例节点在后端统一归一化为 `node_kind=instance`，字段值通过 `properties[].value` 返回，前端可直接展示业务字段明细。
- Neo4j 查询已显式隔离 Graphiti 记忆节点：本体层 `:Entity` 查询必须带 `id`，避免 `graphiti-core` 产生的记忆实体污染本体统计、概览与实体命中。
- 新增 `POST /api/v1/agent/reload`：清空 Neo4j 查询服务的长连接与线程内实体记忆，然后立即回读最新本体统计与实例统计，适合你刚写入/导入 Neo4j 后主动刷新运行态。
- 采购域实例标签匹配已加入优先级策略：如“采购订单”优先命中 `PO`，避免把 `POChange`、`POChangeLine` 误当成主实例样本。
- `query_graph_context` 工具默认查询粒度已收紧到较轻量级别：实例样本默认最多 3 条、单节点字段默认最多 8 项、实例关系默认更小窗口，优先降低 LLM 二次推理超时风险。
- 环境变量（后端）：`NEO4J_URI`、`NEO4J_USER`、`NEO4J_PASSWORD`、`NEO4J_DATABASE`。
- 密钥与网关地址统一纳入 `settings`，并固定从 `backend/.env` 读取；不再读取或回退到官方接口默认环境变量。
- Graphiti 配置：`GRAPHITI_MEMORY_ENABLED`、`GRAPHITI_MEMORY_MAX_RESULTS`、`GRAPHITI_MEMORY_INIT_INDICES`、`GRAPHITI_MEMORY_EPISODE_PREFIX`、`GRAPHITI_MEMORY_SOURCE_DESCRIPTION`、`GRAPHITI_API_KEY`、`GRAPHITI_BASE_URL`、`GRAPHITI_LLM_MODEL_NAME`、`GRAPHITI_LLM_SMALL_MODEL_NAME`、`GRAPHITI_LLM_TEMPERATURE`、`GRAPHITI_LLM_MAX_TOKENS`、`GRAPHITI_EMBEDDING_MODEL_NAME`、`GRAPHITI_RERANKER_MODEL_NAME`、`GRAPHITI_OPERATION_TIMEOUT_SECONDS`、`GRAPHITI_ERROR_COOLDOWN_SECONDS`。
- 当前默认建议：`GRAPHITI_LLM_MODEL_NAME=gpt-5.4`、`GRAPHITI_LLM_SMALL_MODEL_NAME=gpt-5.4-nano`、`GRAPHITI_LLM_MAX_TOKENS=128000`。
- 注意：`GRAPHITI_EMBEDDING_MODEL_NAME` 必须是 embedding 模型（如 `text-embedding-3-small`），若误配为 `gpt-*` 会在运行时自动回退并记录 warning。
- Agent LLM 配置：`AGENT_LLM_API_KEY`、`AGENT_LLM_MODEL_NAME`、`AGENT_LLM_BASE_URL`、`AGENT_LLM_USE_RESPONSES_API`、`AGENT_LLM_TEMPERATURE`、`AGENT_LLM_TIMEOUT_SECONDS`。
- Agent 与 Graphiti 都固定通过 `.env` 中声明的 OpenAI 兼容网关访问，不再保留旧的官方 SDK 分支、官方默认端点回退或通用密钥兜底逻辑。
- 当前 `https://flux-code.cc` 网关已确认：`/v1/models` 与 `/v1/responses` 可用，但 `/v1/chat/completions` 返回 404；因此 Agent 必须通过 `AGENT_LLM_USE_RESPONSES_API=true` 走 responses API。
- 由于该网关会拒绝 LangChain `ChatOpenAI` 默认生成的 responses message-array payload，Agent 已改为“LangGraph + langchain_core tools + openai.OpenAI.responses.create”组合，仍保持模型驱动的 tool-first 工作流。
- 当前 `https://flux-code.cc` 网关也不支持 `/v1/embeddings`；因此 Graphiti 记忆链路已改为“gateway-compatible responses client + 本地 hash embedder + 本地 lexical reranker”组合，不再依赖远端 embeddings/chat-completions。
- Graphiti 记忆写入与检索都按 `thread_id -> graphiti_memory_<sanitized_thread_id>` 显式映射 `group_id`，避免与同库中的本体 `:Entity` 节点混淆。
- 实测一条采购记忆写入约需 21 秒，因此 `GRAPHITI_OPERATION_TIMEOUT_SECONDS` 已提升到 30；该写回仍在后台异步执行，不阻塞 `/api/v1/agent/chat` 主响应。
- OpenAI 兼容 `base_url` 若仅配置域名（如 `https://xxx.com`），运行时会自动补齐到 `.../v1`，减少 404 配置错误；但若 `.env` 未显式配置 `*_BASE_URL`，运行时不会再回退官方地址。
- 依赖：`backend/requirements.txt` 已加入 `openai`、`langchain-core`、`langgraph`、`neo4j`，并在 Python 3.10+ 环境下启用 `graphiti-core`；后端运行时也会在启动阶段校验 Python 版本。
- 约束：Agent 相关编排与模型调用必须基于 LangChain 或 LangGraph 实现，不再接受绕过框架的直连式实现。
- 配置加载：后端 `settings` 已固定读取 `backend/.env`（绝对路径），避免从仓库根目录启动时读取不到 `.env`。
- 日志：已记录 Neo4j 查询入参/出参、上下文构建快照、LLM 调用输入/输出与耗时（长文本会截断），便于排查“图数据读取到 LLM”全链路。
- Graphiti 索引初始化增加预检查（`SHOW INDEXES`），若核心索引已齐全会直接跳过初始化，避免重复执行触发 `EquivalentSchemaRuleAlreadyExists`。
- Graphiti 索引初始化改为后台异步执行，不阻塞问答主流程；若初始化失败会记录 warning 并继续降级运行。
- Graphiti 新增超时与冷却机制：检索/写入有独立超时，若出现 404 等端点错误会进入短暂冷却，防止每轮请求重复打失败链路。
- Agent LLM 调用超时会自动受 `/api/v1/agent/chat` 总超时约束（预留缓冲），降低“后台仍在跑、前台已 504”的概率。
- Graphiti 记忆写回改为后台异步，不再阻塞 `/api/v1/agent/chat` 响应。
- Agent `/chat` 会记录每轮 tool decision、实际工具执行和最终 `used_tools`，便于核对“你好是否直接回复”“业务问题是否真的查图”。
- `graphiti-core` 当前版本 `add_episode` 必填 `reference_time`，写回时统一使用 UTC 当前时间，避免参数缺失导致写回失败。

## 7. 常改文件
- 改画布交互：`EditorCanvas.tsx`
- 改右侧属性面板：`RightPanel.tsx`
- 改接口字段：`backend/app/schemas/editor.py` + `backend/app/api/v1/endpoints/editor.py`
- 改数据库结构：`backend/app/models/*.py` 和初始化/迁移脚本

## 8. 常见注意点
- 属性节点 ID 形如 `parentId-prop-index`，依赖这个规则回查父属性。
- 保存模型前必须过滤属性辅助节点和属性虚线边。
- 分类和标签展示优先显示中文名，不直接显示内部 ID。
- `relationTagIds` 当前是边自身维护的自由字符串，不依赖单独的关系标签字典表。
- 后端统一使用 Python 3.10+（推荐 `backend/.venv310`），低于 3.10 会在应用启动时直接报错。
- 清理旧代码前先用 `rg` 确认没有引用。
- Agent 问答不应直接依赖固定业务词（如 PO/PR）；优先通过 Neo4j 实体名/属性名检索返回上下文。
- 编码规范以可维护性为硬约束：不要继续堆临时补丁、重复分支和职责混乱的实现；当局部结构已经失控时，应先重构再继续开发。
- 仓库级具体编码规范以 `AGENTS.md` 为准；涉及页面膨胀、职责混写、重复逻辑、多层条件分支时，不应继续叠加开发，需先做局部重构。
- 若终端环境对本机 `bolt://127.0.0.1:7687` 有沙箱限制，需在有权限的上下文启动后端或直接以提权方式执行图查询校验；否则会表现为 Neo4j `Operation not permitted`。

## 9. 最小自检
- 前端：`cd frontend && npm run lint`
- 后端：`cd backend && uvicorn app.main:app --reload`
- 测试工具：若新环境无 `pytest`，先执行 `cd backend && uv pip install --python .venv310/bin/python pytest`
- 后端接口测试：`PYTHONPATH=backend backend/.venv310/bin/pytest -q backend/tests/test_model_exchange_api.py`
- Agent 接口测试：`PYTHONPATH=backend backend/.venv310/bin/pytest -q backend/tests/test_agent_api.py`
- 修改模型加载/保存逻辑后，至少手动验证一次“保存 -> 重新加载 -> 编辑属性/关系 -> bundle 导出 -> bundle 导入”链路。
