# Agent 开发速览

> 维护规则：当代码修改影响到项目入口、核心数据流、数据库主表、关键接口或常见开发注意点时，必须同步更新本文件。  
> 最后更新时间：2026-04-05 00:17:47 CST

## 1. 项目目标
这是一个“本体建模编辑器”。前端负责图谱编辑、属性维护、模板管理；后端负责元数据、模板和历史模型快照存储。当前运行模式以本地 SQLite 为主。

## 2. 代码入口
- 前端主页面：[frontend/src/app/page.tsx](/Users/iui/Desktop/dev/pro_agent_claude/frontend/src/app/page.tsx)
- 画布核心：[frontend/src/components/editor/EditorCanvas.tsx](/Users/iui/Desktop/dev/pro_agent_claude/frontend/src/components/editor/EditorCanvas.tsx)
- 右侧检查器：[frontend/src/components/editor/RightPanel.tsx](/Users/iui/Desktop/dev/pro_agent_claude/frontend/src/components/editor/RightPanel.tsx)
- 全局状态：[frontend/src/store/editorStore.ts](/Users/iui/Desktop/dev/pro_agent_claude/frontend/src/store/editorStore.ts)
- 后端入口：[backend/app/main.py](/Users/iui/Desktop/dev/pro_agent_claude/backend/app/main.py)
- 核心接口：[backend/app/api/v1/endpoints/editor.py](/Users/iui/Desktop/dev/pro_agent_claude/backend/app/api/v1/endpoints/editor.py)

## 3. 前端关键数据流
- 所有节点、边、模板、分类都放在 `editorStore`。
- `EditorCanvas` 负责把 Zustand 状态同步到 vis-network `DataSet`。
- 属性子节点只是画布辅助节点，`type === 'property'`，保存时必须过滤。
- `RightPanel` 既能编辑实体节点，也能编辑属性子节点对应的父属性数据。
- `RightPanel` 也负责边级关系元数据编辑，当前支持 `relationCategoryId` 和自由输入的 `relationTagIds`。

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

## 6. 常改文件
- 改画布交互：`EditorCanvas.tsx`
- 改右侧属性面板：`RightPanel.tsx`
- 改接口字段：`backend/app/schemas/editor.py` + `backend/app/api/v1/endpoints/editor.py`
- 改数据库结构：`backend/app/models/*.py` 和初始化/迁移脚本

## 7. 常见注意点
- 属性节点 ID 形如 `parentId-prop-index`，依赖这个规则回查父属性。
- 保存模型前必须过滤属性辅助节点和属性虚线边。
- 分类和标签展示优先显示中文名，不直接显示内部 ID。
- `relationTagIds` 当前是边自身维护的自由字符串，不依赖单独的关系标签字典表。
- `backend/.venv` 当前是 Python 3.9，后端新增类型注解不要使用 `dict[...] | None` 这类 3.10+ 语法。
- 清理旧代码前先用 `rg` 确认没有引用。

## 8. 最小自检
- 前端：`cd frontend && npm run lint`
- 后端：`cd backend && uvicorn app.main:app --reload`
- 后端接口测试：`PYTHONPATH=backend backend/.venv/bin/pytest -q backend/tests/test_model_exchange_api.py`
- 修改模型加载/保存逻辑后，至少手动验证一次“保存 -> 重新加载 -> 编辑属性/关系 -> bundle 导出 -> bundle 导入”链路。
