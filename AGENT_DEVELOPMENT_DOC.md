# 历史决策与踩坑档案

> 本文件不再承担“快速上手”职责。  
> 规范看 [AGENTS.md](/Users/iui/Desktop/dev/pro_agent_claude/AGENTS.md)，项目速览看 [DEVELOPMENT_GUIDE.md](/Users/iui/Desktop/dev/pro_agent_claude/DEVELOPMENT_GUIDE.md)。  
> 这里仅记录会影响后续判断的历史决策、关键问题和遗留风险。

## 1. 关键产品与架构决策

### 1.1 保存机制采用“时间快照”，不做版本树
- 现状：`ontology_models` 表示一次保存，不表示版本分支。
- 原因：用户真实需求是“最近 10 次保存记录”，不是复杂版本管理。
- 影响：
  - 前端历史记录下拉只展示保存时间。
  - `POST /models` 的语义是保存当前快照，不是创建新版本。

### 1.2 属性子节点只是画布辅助对象
- 现状：画布上 `type === 'property'` 的节点只用于可视化，不是持久实体。
- 原因：属性编辑依赖实体节点的 `properties[]`，属性子节点只是展开后的圆形辅助展示。
- 影响：
  - 保存前必须过滤属性子节点和属性虚线边。
  - 任何与属性子节点相关的逻辑，都要能回查父节点属性。

### 1.3 元数据与模板层分离
- 元数据层：分类、标签、业务域、关系分类。
- 模板层：实体模板、属性模板、关系模板。
- 配置层：模型、节点快照、边快照。
- 这样拆分是为了避免“字典数据”和“编辑结果”耦合在一起。

### 1.4 发布格式采用 Neo4j 主格式，Graphiti 作为兼容导出
- 决策：发布主格式使用 Neo4j Cypher；同时导出 Graphiti episodes JSON。
- 原因：
  - Neo4j Cypher 可确定性重建节点与关系，部署依赖最少。
  - Graphiti 更偏 episode ingestion，适合作为兼容输入而不是主发布源格式。
- 影响：
  - 后端新增 `publish/export/import` 三类接口。
  - 前端导出改为后端 `bundle` 导出，导入走后端统一落库。

### 1.5 Agent 采用“Neo4j 检索上下文 + LLM 生成”双层模式
- 决策：Agent 先查 Neo4j，返回结构化上下文；再由 LLM 总结。若 LLM 依赖缺失，降级为确定性文本。
- 原因：
  - 避免 LLM 直接连库和幻觉。
  - 便于复用同一份上下文给不同模型或 RAG 管道。
- 影响：
  - 新增 `POST /api/v1/agent/context` 供结构化消费。
  - `POST /api/v1/agent/chat` 依赖同一查询服务，不再使用 mock 数据。

### 1.6 Agent 升级为“LangGraph 编排 + Graphiti 长期记忆”
- 决策：Agent 流程统一使用 LangGraph 编排节点（图上下文检索、Graphiti 记忆检索、回答生成、记忆写回），LLM 调用基于 LangChain。
- 原因：
  - 满足“Agent 相关实现必须基于 LangChain/LangGraph”工程约束。
  - 将多轮对话沉淀为结构化记忆，提升连续问答一致性。
- 影响：
  - 新增 `graphiti_memory_service.py` 并接入 `graphiti-core`（Python 3.10+ 可启用）。
  - `agent_service.py` 不再是手工线性调用，改为 LangGraph 状态流。

### 1.7 后端运行时基线统一为 Python 3.10+
- 决策：后端启动阶段强制校验 Python 版本，低于 3.10 直接拒绝启动。
- 原因：
  - Graphiti 与当前 Agent 依赖组合已面向 3.10+ 维护，继续兼容 3.9 的收益低、风险高。
  - 避免“开发机能跑、线上/他人机器跑不起来”的隐性版本漂移问题。
- 影响：
  - `backend/app/main.py` 在导入阶段增加运行时版本检查。
  - 开发与测试环境统一建议使用 `backend/.venv310`。

## 2. 已确认的关键坑

### 2.1 React Hooks 顺序错误
- 问题：条件返回写在 Hook 之前会触发 `react-hooks/rules-of-hooks`。
- 结论：`RightPanel.tsx` 一类组件必须先完成全部 Hook 解构，再处理 `return null` 或分支视图。

### 2.2 属性节点 ID 冲突
- 问题：展开属性时旧辅助节点未清理，导致 vis `DataSet` 出现重复 ID。
- 处理：
  - `EditorCanvas.tsx` 的 `spawnPropertyNodes` 渲染前先清理旧节点。
  - `editorStore.ts` 在 `isExpanded: false` 时同步清理对应属性子节点和边。
- 结论：属性展开/收起是“双保险清理”，不要简化成单点处理。

### 2.3 保存后重新加载出现重复属性
- 问题：曾把属性辅助节点也写进保存记录，下次加载后变成永久节点。
- 处理：`page.tsx` 保存前过滤 `node.type !== 'property'`，边也过滤 `!edge.dashes`。
- 结论：辅助可视化对象不能进入持久层。

### 2.4 实体模板不显示
- 问题：后端返回真实分类 ID，前端曾使用写死分类值，导致模板无法正确分组。
- 处理：前端先加载实体分类，再加载模板并按真实 `category_id` 分组。
- 结论：模板分组逻辑必须依赖后端分类数据，不能再回退到硬编码。

### 2.5 ORM 重复定义冲突
- 问题：`PropertyTag` 曾在多个模型文件重复定义，引发 SQLAlchemy mapper 冲突。
- 处理：统一以 `metadata_models.py` 维护 `PropertyTag`，并让 `template_models.py` 的 `PropertyTemplate` 提供 `tags` relationship。
- 结论：模型定义只能保留单一事实来源，不能保留旧副本。

### 2.6 属性分类显示内部 ID
- 问题：前端 `Select` 默认回显 `categoryId`，用户看到的是内部编码。
- 处理：界面统一通过 `propertyCategories.find(...).name_cn` 映射显示中文名。
- 结论：内部 ID 仅用于存储和关联，不应直接面向用户展示。

### 2.7 Agent 依赖导致后端启动失败风险
- 问题：早期 `agent_service` 直接硬依赖 LangGraph/LangChain，环境未安装时会在应用启动阶段报错。
- 处理：
  - 改为可选依赖加载；即使无 LLM 依赖，也可通过 Neo4j 查询返回确定性回答。
  - 把图查询能力独立到 `neo4j_query_service.py`，降低耦合。
- 结论：外部 LLM 依赖必须“可选化”，核心查询链路要可独立运行。

## 3. 当前遗留问题

- 属性模板的完整持久化仍未打通。当前右侧面板编辑的属性，大多仍保存在模型快照 `metadata` 中，不是完整同步到 `ontology_properties_template`。
- “发布”与“保存历史快照”仍然是两套语义，产品含义没有完全收敛。
- Agent 的关键词切分目前仍是轻量规则，对复杂中文长句的召回率有提升空间。

## 4. 更新规则

- 新增记录的前提：它必须能帮助未来避免错误决策，而不是单纯记录“改了什么”。
- 不要在这里重复写目录结构、启动命令、普通代码说明。
- 只有以下内容值得写入：
  - 已确认的架构决策
  - 高概率重复踩坑的问题
  - 当前仍影响开发判断的遗留风险

*最后更新时间：2026-04-05 13:35:51 北京时间*  
*维护原则：短、准、只记录决策与坑*
