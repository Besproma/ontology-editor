# Agent 开发速览

> 维护规则：当代码修改影响到项目入口、核心数据流、数据库主表、关键接口或常见开发注意点时，必须同步更新本文件。  
> 最后更新时间：2026-04-04 19:18:21 CST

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

## 4. 后端关键表
- `ontology_models`：一次保存对应一条历史记录。
- `ontology_nodes_config`：该次保存下的节点快照。
- `ontology_edges_config`：该次保存下的边快照。
- `ontology_entity_categories`：实体分类。
- `ontology_entities_template`：实体模板。
- `ontology_property_categories`：属性分类。
- `ontology_business_tags`：业务标签。
- `ontology_property_tags`：属性与标签关联。

## 5. 常改文件
- 改画布交互：`EditorCanvas.tsx`
- 改右侧属性面板：`RightPanel.tsx`
- 改接口字段：`backend/app/schemas/editor.py` + `backend/app/api/v1/endpoints/editor.py`
- 改数据库结构：`backend/app/models/*.py` 和初始化/迁移脚本

## 6. 常见注意点
- 属性节点 ID 形如 `parentId-prop-index`，依赖这个规则回查父属性。
- 保存模型前必须过滤属性辅助节点和属性虚线边。
- 分类和标签展示优先显示中文名，不直接显示内部 ID。
- 清理旧代码前先用 `rg` 确认没有引用。

## 7. 最小自检
- 前端：`cd frontend && npm run lint`
- 后端：`cd backend && uvicorn app.main:app --reload`
- 修改模型加载/保存逻辑后，至少手动验证一次“保存 -> 重新加载 -> 编辑属性”链路。
