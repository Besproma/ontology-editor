# 本体建模编辑器目标架构设计

## 1. 文档目的

本文用于确认“本体建模编辑器并入 `eragent/` + `eragent-front/` 后”的目标架构。

本轮设计遵循以下边界：

- 以你提供的核心表模型为主。
- 当前仅纳入已经有字段定义的核心模型。
- `表模型说明.csv` 中那 8 张未定义字段的表，本轮不进入开发范围。
- “历史模型 / 画布布局 / 最近保存记录 / 发布记录”不继续沿用当前旧实现，改为单独设计新的编辑器辅助存储层。
- 前端继续保留当前编辑器的整体视觉风格与左中右布局，但数据结构和交互语义按新模型重构。

## 2. 本轮纳入与排除范围

### 2.1 纳入的核心表

本轮以以下 15 张表为核心业务模型：

- `ontology_business_processes_t`
- `ontology_process_actives_t`
- `ontology_domains_t`
- `ontology_entity_categories_t`
- `ontology_property_categories_t`
- `ontology_property_types_t`
- `ontology_relation_categories_t`
- `ontology_relation_types_t`
- `ontology_rule_categories_t`
- `ontology_source_metadata_t`
- `ontology_entities_t`
- `ontology_properties_t`
- `ontology_relations_t`
- `ontology_tags_t`
- `ontology_tags_rels_t`

### 2.2 本轮不纳入的表

以下 8 张表在 `表模型说明.csv` 中存在，但当前没有字段定义，因此不进入本轮开发：

- `ontology_action_events_t`
- `ontology_rules_t`
- `ontology_models_t`
- `ontology_model_processes_t`
- `ontology_model_entities_t`
- `ontology_model_properties_t`
- `ontology_model_relations_t`
- `ontology_model_rules_t`

## 3. 设计原则

- 核心业务模型与编辑器辅助模型分层保存，不再混在一套 `ontology_models / nodes / edges` 快照表里。
- 核心业务表保存“本体真实定义”，包括元数据字典、实体、属性、关系、标签。
- 编辑器辅助表只保存“编辑活动状态”，包括工作区、草稿、版本快照、画布布局、发布记录。
- Neo4j 发布以用户点击发布时前端提交的当前画布快照为输入，保证“当前画布是什么，发布结果就是什么”。
- 最近保存记录不单独建表，直接由版本表按时间倒序查询得到。
- 画布布局属于前端表现层数据，可以用 `JSONB` 保存，不强行拆成高耦合关系表。
- 核心表保持你当前给出的字段设计，不在本轮擅自改动；对逗号分隔、多值字符串、JSON 字段，由应用层补校验和转换。

## 4. 目标架构总览

```mermaid
flowchart TD
    A[eragent-front 编辑器 UI] --> B[Editor API]
    B --> C[Catalog Services]
    B --> D[Template Services]
    B --> E[Workspace Services]
    E --> F[编辑器辅助表]
    C --> G[元数据层核心表]
    D --> H[模板层核心表]
    E --> G
    E --> H
    E --> I[版本快照 JSON]
    E --> J[Neo4j 发布记录]
```

目标分为三层：

### 4.1 元数据层

负责提供建模所需的基础字典：

- 业务流程
- 流程活动
- 业务域
- 实体分类
- 属性分类
- 属性类型
- 关系分类
- 关系类型
- 规则分类
- 数据源元信息
- 标签

### 4.2 模板层

负责保存真正的本体定义：

- 实体定义
- 属性定义
- 关系定义
- 标签关联

### 4.3 编辑器辅助层

负责保存用户在编辑器中的工作状态：

- 工作区
- 当前草稿
- 历史版本
- 画布布局
- 发布记录

这一层不替代核心业务表，只为“编辑体验、回溯、发布、最近记录”服务。

## 5. 核心业务数据架构

### 5.1 元数据层表职责

| 表名 | 角色 | 前端用途 |
| --- | --- | --- |
| `ontology_business_processes_t` | 业务流程主数据 | 流程筛选、流程关联 |
| `ontology_process_actives_t` | 流程活动主数据 | 活动选择、流程视图扩展 |
| `ontology_domains_t` | 业务域 | 实体分组、筛选、导航 |
| `ontology_entity_categories_t` | 实体分类 | 实体创建与左侧分组 |
| `ontology_property_categories_t` | 属性分类 | 属性分类选择 |
| `ontology_property_types_t` | 属性类型 | 属性类型选择 |
| `ontology_relation_categories_t` | 关系分类 | 关系分类选择 |
| `ontology_relation_types_t` | 关系类型 | 关系类型选择、约束继承 |
| `ontology_rule_categories_t` | 规则分类 | 本轮先只保留字典能力 |
| `ontology_source_metadata_t` | 数据源元信息 | 实体表映射、属性字段映射 |
| `ontology_tags_t` | 标签定义 | 标签选择 |
| `ontology_tags_rels_t` | 标签关联 | 标签绑定到实体/属性/关系 |

### 5.2 模板层表职责

| 表名 | 角色 | 当前编辑器中的映射对象 |
| --- | --- | --- |
| `ontology_entities_t` | 实体定义 | 左侧实体卡片、画布实体节点 |
| `ontology_properties_t` | 属性定义 | 右侧属性面板、属性子节点 |
| `ontology_relations_t` | 关系定义 | 画布关系边、关系编辑面板 |

### 5.3 保持不变但需要应用层补强的字段

以下字段继续按核心模型保存，但必须由应用层增加校验和转换：

### `ontology_entities_t.source_metadata_table_name`

- 仍按你当前定义保存为最多 3 张表的逗号分隔字符串。
- 前端使用多选控件。
- 后端负责做拆分、去重、数量上限校验、顺序归一化。

### `ontology_properties_t.constraints`

- 保持 `TEXT/JSON` 存储。
- 后端增加最小 JSON Schema 校验。
- 前端不直接暴露原始 JSON 文本框，而是拆成结构化表单。

建议的最小结构：

```json
{
  "notNull": false,
  "maxLength": 50,
  "min": 0,
  "max": 999999999.99,
  "enumValues": ["DRAFT", "APPROVED"],
  "defaultValue": "DRAFT"
}
```

### `ontology_relations_t.source_filter_content`
### `ontology_relations_t.target_filter_content`
### `ontology_relations_t.join_condition_content`
### `ontology_relations_t.relation_attributes`

- 本轮继续使用 `TEXT/JSON`。
- 后端定义统一结构校验器。
- 前端先做结构化编辑器，不直接暴露自由 JSON。

建议的最小结构：

```json
{
  "logic": "AND",
  "conditions": [
    {
      "field": "status",
      "operator": "=",
      "value": "ACTIVE"
    }
  ]
}
```

## 6. 新增的编辑器辅助存储层设计

核心模型之外，需要新增一组编辑器辅助表，用于承接你允许重新设计的部分。

### 6.1 新增表清单

| 表名 | 作用 | 是否为业务真相源 |
| --- | --- | --- |
| `ontology_editor_workspaces_t` | 工作区定义 | 否 |
| `ontology_editor_drafts_t` | 当前草稿 | 否 |
| `ontology_editor_versions_t` | 历史版本快照 | 否 |
| `ontology_editor_publish_records_t` | 发布记录 | 否 |

### 6.2 工作区表 `ontology_editor_workspaces_t`

建议字段：

- `id`
- `code`
- `name`
- `description`
- `domain_code`
- `status`
- `latest_version_id`
- `latest_version_no`
- `delete_flag`
- `created_by`
- `creation_date`
- `last_updated_by`
- `last_update_date`

作用：

- 表示一个“可持续编辑的建模工作区”。
- 顶部“当前模型 / 最近模型”下拉框以后改成基于工作区加载，而不是旧的快照模型。
- 一个工作区可以反复保存多个版本。

### 6.3 草稿表 `ontology_editor_drafts_t`

建议字段：

- `id`
- `workspace_id`
- `draft_json`
- `draft_checksum`
- `last_saved_from`
- `delete_flag`
- `created_by`
- `creation_date`
- `last_updated_by`
- `last_update_date`

作用：

- 保存当前未正式提交版本的临时编辑状态。
- 前端可做自动保存。
- 只保留每个工作区最新一份草稿，不做历史累积。

`draft_json` 建议保存：

- 当前画布中的实体集合
- 当前画布中的关系集合
- 展开状态
- 节点坐标
- 视口位置
- 右侧面板临时 UI 状态

### 6.4 版本表 `ontology_editor_versions_t`

建议字段：

- `id`
- `workspace_id`
- `version_no`
- `snapshot_json`
- `snapshot_checksum`
- `change_summary`
- `save_type`
- `published_flag`
- `delete_flag`
- `created_by`
- `creation_date`

作用：

- 保存不可变历史版本。
- 替代当前的 `ontology_models / ontology_nodes_config / ontology_edges_config`。
- “最近保存记录”直接查询这张表，不需要单独建表。
- 版本表主要服务于历史回放、最近保存记录、发布留痕，不要求用户必须先手工保存后才能发布。

### 版本快照的保存原则

- 保存完整快照，而不是只保存实体 ID / 关系 ID。
- 快照内应包含保存时刻的实体、属性、关系、标签、布局、视口、工作区上下文。
- 这样即使核心模型后续被修改，历史版本仍可精确回放。

建议的 `snapshot_json` 顶层结构：

```json
{
  "workspace": {
    "id": "ws_001",
    "name": "采购本体建模"
  },
  "catalogs": {
    "domains": [],
    "entityCategories": [],
    "propertyCategories": [],
    "propertyTypes": [],
    "relationCategories": [],
    "relationTypes": [],
    "tags": []
  },
  "entities": [],
  "properties": [],
  "relations": [],
  "canvas": {
    "nodes": [],
    "edges": [],
    "viewport": {}
  }
}
```

### 6.5 发布记录表 `ontology_editor_publish_records_t`

建议字段：

- `id`
- `workspace_id`
- `version_id`
- `target`
- `publish_status`
- `artifact_type`
- `artifact_name`
- `artifact_content`
- `snapshot_json`
- `error_message`
- `created_by`
- `creation_date`

作用：

- 保存 Neo4j 发布时间、发布输入快照、目标版本、生成结果、失败原因。
- 当前只支持 `neo4j`。
- `artifact_content` 可先存 cypher 文本，后续如改为对象存储再抽离。

说明：

- `snapshot_json` 保存本次真正用于发布的输入快照。
- 如果本次发布同时创建了版本，则 `version_id` 指向该版本。
- 如果未来允许“只发布不留版本”，`version_id` 也可以为空，但 `snapshot_json` 仍然保留。

## 7. 为什么不继续沿用当前 `ontology_models / nodes / edges`

当前实现的问题不是“字段不够”，而是职责错位：

- 旧 `ontology_models` 是整图快照，不是核心业务定义。
- 旧 `ontology_nodes_config` 把实体属性塞进节点 metadata。
- 旧 `ontology_edges_config` 把关系分类、标签塞进边 metadata。
- 旧保存模型接口本质上是在保存前端页面状态，而不是保存本体模型。

因此旧表不应再作为主业务模型继续演进。

建议处理方式：

- 停止在新功能中继续写入旧表。
- 新版本改为写入核心业务表 + 编辑器辅助表。
- 旧表仅作为迁移过渡期兼容数据读取依据，最终可废弃。

## 8. 后端模块设计

### 8.1 模块拆分

建议按职责拆成三组 API 和 Service，不再使用当前单个 `editor.py` 承载全部能力。

### API 路由

- `api/routes/editor_catalogs.py`
- `api/routes/editor_templates.py`
- `api/routes/editor_workspaces.py`
- `api/routes/editor_publish.py`

### Pydantic Schema

- `api/schemas/editor/catalogs.py`
- `api/schemas/editor/templates.py`
- `api/schemas/editor/workspaces.py`
- `api/schemas/editor/publish.py`

### Core 层

- `core/editor/catalog_models.py`
- `core/editor/template_models.py`
- `core/editor/workspace_models.py`
- `core/editor/catalog_repository.py`
- `core/editor/template_repository.py`
- `core/editor/workspace_repository.py`
- `core/editor/catalog_service.py`
- `core/editor/template_service.py`
- `core/editor/workspace_service.py`
- `core/editor/publish_service.py`

### Catalog Services 的职责

`Catalog Services` 不是发布服务，也不是画布服务，它负责维护编辑器依赖的“元数据字典”。

它主要管理这些内容：

- 业务域
- 业务流程
- 流程活动
- 实体分类
- 属性分类
- 属性类型
- 关系分类
- 关系类型
- 规则分类
- 数据源元信息
- 标签

它的职责边界是：

- 提供列表、详情、新增、修改、删除、启停等目录类能力。
- 负责字典数据的唯一性校验、编码规范校验、引用合法性校验。
- 为模板层和工作区层提供下拉选项、筛选条件、引用目标。
- 承接数据源元信息的导入和同步。

它不负责：

- 实体、属性、关系的真实建模保存。
- 画布草稿、版本快照、布局状态。
- Neo4j 发布。

可以把它理解为“编辑器的基础主数据服务”。

### 8.2 API 分组建议

### 元数据接口

- `GET /api/v1/editor/catalogs/domains`
- `POST /api/v1/editor/catalogs/domains`
- `GET /api/v1/editor/catalogs/entity-categories`
- `POST /api/v1/editor/catalogs/entity-categories`
- `GET /api/v1/editor/catalogs/property-categories`
- `POST /api/v1/editor/catalogs/property-categories`
- `GET /api/v1/editor/catalogs/property-types`
- `POST /api/v1/editor/catalogs/property-types`
- `GET /api/v1/editor/catalogs/relation-categories`
- `POST /api/v1/editor/catalogs/relation-categories`
- `GET /api/v1/editor/catalogs/relation-types`
- `POST /api/v1/editor/catalogs/relation-types`
- `GET /api/v1/editor/catalogs/processes`
- `POST /api/v1/editor/catalogs/processes`
- `GET /api/v1/editor/catalogs/process-activities`
- `POST /api/v1/editor/catalogs/process-activities`
- `GET /api/v1/editor/catalogs/source-metadata`
- `POST /api/v1/editor/catalogs/source-metadata/import`
- `GET /api/v1/editor/catalogs/tags`
- `POST /api/v1/editor/catalogs/tags`

### 模板层接口

- `GET /api/v1/editor/templates/entities`
- `POST /api/v1/editor/templates/entities`
- `GET /api/v1/editor/templates/entities/{entity_id}`
- `DELETE /api/v1/editor/templates/entities/{entity_id}`
- `GET /api/v1/editor/templates/entities/{entity_id}/properties`
- `POST /api/v1/editor/templates/entities/{entity_id}/properties`
- `GET /api/v1/editor/templates/relations`
- `POST /api/v1/editor/templates/relations`
- `GET /api/v1/editor/templates/relations/{relation_id}`
- `DELETE /api/v1/editor/templates/relations/{relation_id}`

### 工作区与版本接口

- `GET /api/v1/editor/workspaces`
- `POST /api/v1/editor/workspaces`
- `GET /api/v1/editor/workspaces/{workspace_id}`
- `GET /api/v1/editor/workspaces/{workspace_id}/draft`
- `PUT /api/v1/editor/workspaces/{workspace_id}/draft`
- `POST /api/v1/editor/workspaces/{workspace_id}/versions`
- `GET /api/v1/editor/workspaces/{workspace_id}/versions`
- `GET /api/v1/editor/versions/{version_id}`

### 发布接口

- `POST /api/v1/editor/workspaces/{workspace_id}/publish/neo4j`
- `GET /api/v1/editor/workspaces/{workspace_id}/publish-records`

可选扩展接口：

- `POST /api/v1/editor/versions/{version_id}/publish/neo4j`

说明：

- 默认发布入口针对当前工作区，请求体直接携带“当前画布快照”。
- 后端应基于这份请求体执行发布，不能回退读取旧草稿或旧版本。
- 如需留痕，后端可以将同一份请求快照原样写入版本表和发布记录表。
- 历史版本重发不是默认入口，后续如需要再开放基于 `version_id` 的重发接口。

### 8.3 发布逻辑

Neo4j 发布改为以下链路：

1. 前端在工作区内编辑当前画布。
2. 用户点击发布。
3. 前端把当前画布快照作为请求体提交给发布接口。
4. 后端直接基于这份请求快照解析实体、属性、关系，生成 Neo4j Cypher。
5. 后端可在同一事务内将这份快照保存为一个发布版本，或至少写入发布记录。
6. 发布结果写入 `ontology_editor_publish_records_t`。

这样可以保证：

- 发布内容可追溯。
- 发布输入稳定。
- 发布结果与用户点击发布时看到的当前画布严格一致。
- 历史版本未来仍可支持重发，但默认发布动作以“当前画布快照”为准。

## 9. 前端架构设计

### 9.1 前端总体原则

- 服务仍然由 `eragent` 后端统一提供。
- 编辑器继续运行在 `eragent-front` 中。
- 页面样式、布局结构、视觉语言尽量保持现状。
- 重构数据结构和交互语义，不做仅换接口不换模型的“表面适配”。

### 9.2 页面结构映射

### 左侧栏

当前：实体模板库。

目标：

- 改为实体定义列表。
- 支持按业务域、实体分类分组。
- 拖入画布的是实体定义，而不是旧的轻量模板。
- 左侧管理入口扩展为元数据管理中心。

### 中间画布

当前：整图自由编辑 + 节点内挂属性。

目标：

- 画布作为“关系视图编辑器”。
- 节点映射到 `ontology_entities_t`。
- 属性仍可保留“子节点展开”的展示方式，但真实保存到 `ontology_properties_t`。
- 边映射到 `ontology_relations_t`。
- 坐标、展开态、视口、颜色态保存到工作区草稿或版本快照，不回写核心业务表。

### 右侧面板

当前：节点属性 / 边分类 / 关系标签的轻量编辑。

目标：

- 选中实体节点时，编辑实体定义。
- 选中属性子节点时，编辑属性定义。
- 选中关系边时，编辑关系定义。
- 关系类型、属性类型、标签、源表字段映射全部改为字典驱动。

### 9.3 前端状态设计

当前 Zustand store 结构过于扁平，且把属性、关系元数据内嵌在页面节点与边对象中，不适合新模型。

建议改为一个统一 `editorStore`，内部拆成 4 个 slice：

- `catalogSlice`
- `templateSlice`
- `workspaceSlice`
- `canvasSlice`

### `catalogSlice`

负责缓存：

- domains
- entityCategories
- propertyCategories
- propertyTypes
- relationCategories
- relationTypes
- processes
- processActivities
- sourceMetadata
- tags

### `templateSlice`

负责缓存：

- entities
- properties
- relations
- tagRelations

### `workspaceSlice`

负责：

- currentWorkspace
- currentDraft
- versionList
- currentVersion
- publishRecords

### `canvasSlice`

负责：

- node positions
- edge view states
- expanded states
- viewport
- current selections

### 9.4 前端代码改造重点

优先改造这些文件：

- `eragent-front/src/lib/api.ts`
- `eragent-front/src/store/editorStore.ts`
- `eragent-front/src/components/editor/LeftSidebar.tsx`
- `eragent-front/src/components/editor/RightPanel.tsx`
- `eragent-front/src/components/editor/OntologyEditorWorkspace.tsx`
- `eragent-front/src/components/editor/TemplateEditorModal.tsx`
- `eragent-front/src/components/editor/PropertyMetadataManagerModal.tsx`
- `eragent-front/src/components/editor/CategoryManagerModal.tsx`
- `eragent-front/src/components/editor/EditorCanvas.tsx`

同时需要清理重复状态文件：

- `eragent-front/src/lib/editorStore.ts`

该文件与 `src/store/editorStore.ts` 功能重叠，后续必须收敛为一份，避免状态模型分叉。

## 10. 当前界面与新模型的映射关系

| 当前界面对象 | 新模型落库对象 | 说明 |
| --- | --- | --- |
| 左侧模板卡片 | `ontology_entities_t` | 不再是临时模板，而是实体定义 |
| 节点属性列表 | `ontology_properties_t` | 从节点 metadata 中拆出 |
| 关系边 | `ontology_relations_t` | 从 edge metadata 中拆出 |
| 关系分类下拉 | `ontology_relation_categories_t` / `ontology_relation_types_t` | 分类和类型分离 |
| 业务标签 | `ontology_tags_t` + `ontology_tags_rels_t` | 不再只保留页面标签数组 |
| 节点坐标、展开态 | `ontology_editor_drafts_t` / `ontology_editor_versions_t` | 属于编辑器层 |
| 最近保存记录 | `ontology_editor_versions_t` | 直接按时间查询 |

## 11. 迁移策略

### 11.1 数据迁移原则

- 不把旧 `EditorModel / EditorNodeConfig / EditorEdgeConfig` 继续当作正式业务表。
- 如需迁移旧数据，仅做一次性读取转换。
- 新开发全部写入新核心表和新编辑器辅助表。

### 11.2 推荐实施顺序

### 第一阶段：搭建后端核心表与 Alembic

- 新建核心 ORM 模型
- 新建编辑器辅助表 ORM 模型
- 补 Alembic migration
- 先完成 catalog 和 template repository

### 第二阶段：重做后端接口

- 上 catalog APIs
- 上 entity / property / relation APIs
- 上 workspace / version / publish APIs

### 第三阶段：重构前端状态

- 合并重复 store
- 拆 catalog/template/workspace/canvas 状态
- 改 API client 类型

### 第四阶段：重构界面语义

- 左侧栏改为实体定义列表
- 右侧栏改为实体/属性/关系表单
- 顶部模型记录改为工作区 + 版本

### 第五阶段：联调与发布

- 保存草稿
- 生成版本
- 读取版本
- Neo4j 发布
- 回归测试

## 12. 本设计下的关键决策

以下是本次架构设计中明确做出的决策：

- 核心业务模型以你提供的 15 张已定义表为准。
- 未定义字段的 8 张表本轮不开发。
- 不再以当前 `ontology_models / nodes / edges` 作为主业务模型。
- 历史版本和画布布局不继续拆到业务核心表里，改放编辑器辅助层。
- 最近保存记录直接来源于版本表，不再单独建表。
- 发布只面向 Neo4j。
- 发布动作默认以当前画布快照为准，后端可同步保存同一份快照用于追溯。
- 前端样式尽量保持，但状态结构和接口语义重构。

## 13. 需要你 review 的点

如果这份架构要进入开发，建议你重点 review 以下内容：

- 是否接受“核心业务表 + 编辑器辅助表”两层分离，而不是把历史/布局继续并入核心表。
- 是否接受“版本快照用 `JSONB` 保存完整快照”，以换取历史可回放和低耦合。
- 是否接受“工作区”作为替代当前“模型快照”的一级对象。
- 是否接受 Neo4j 发布默认以当前画布快照为准，同时可选落一份同内容版本用于追溯。
- 是否接受 `source_metadata_table_name` 继续按逗号分隔字符串保存，由应用层负责校验和转换。
- 是否接受本轮暂不实现那 8 张未定义字段的表。

## 14. 结论

这套目标架构的核心是：

- 用你给出的 15 张核心表承接真正的本体业务定义。
- 用新增的工作区 / 草稿 / 版本 / 发布记录承接编辑器体验。
- 前端保留现有视觉壳，但彻底替换底层数据语义。

这样可以同时满足三个目标：

- 保留你重新设计后的核心模型。
- 保留当前编辑器可视化操作体验。
- 避免再次把“业务定义”和“页面快照”混存到同一套表结构中。
