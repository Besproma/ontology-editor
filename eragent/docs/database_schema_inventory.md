# Database Schema Inventory

## 维护说明
- 当前数据库模型的代码事实来源不在单一文件，而是分散在 `eragent/core/**` 下的 ORM / SQLAlchemy Core 定义中。
- 如果你要提出新的模型或字段修改，请不要直接同时改多处代码，先维护 [database_schema_change_request.md](/Users/iui/Desktop/dev/pro_agent_claude/eragent/docs/database_schema_change_request.md)。
- 我后续会以该变更请求文档为依据，同步修改模型代码和 Alembic migration。

## 真正代码落点
| 范围 | 代码文件 | 说明 |
| --- | --- | --- |
| P2P 业务表 | `eragent/core/database/models.py` | 供应商、PO、收货、发票、付款 |
| 编辑器表 | `eragent/core/editor/models.py` | 分类、模板、模型快照、节点、边 |
| 会话表 | `eragent/core/chat/tables.py` | `chat_sessions`、`chat_messages` |
| 长期记忆/报告 | `eragent/core/memory/tables.py` | `memories`、`reports` |
| 可观测性 | `eragent/core/observability/tables.py` | `trace_runs`、`trace_spans` |
| DAG 案例 | `eragent/core/orchestrator/dag/tables.py` | `dag_cases` |
| 数据库迁移 | `eragent/migrations/versions/*.py` | 表结构正式变更入口 |

## 当前迁移链
- `0001_baseline.py`
- `0002_memories_content_hash.py`
- `0003_memories_rename_metadata_to_attrs.py`
- `0004_reports_user_created_idx.py`
- `0005_dag_cases.py`
- `0006_chat_sessions.py`
- `0007_editor_module.py`

## 当前模型基线

### P2P 业务表

#### `ap_suppliers`
来源：`eragent/core/database/models.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `supplier_id` | `String(20)` | PK |
| `supplier_name` | `String(100)` | NOT NULL |
| `supplier_site_id` | `String(20)` | NOT NULL |
| `payment_terms` | `String(20)` | NOT NULL |
| `status` | `String(20)` | NOT NULL, default=`ACTIVE` |

关系：
- 1:N -> `po_headers.supplier_id`
- 1:N -> `ap_invoices.supplier_id`
- 1:N -> `ap_payments.supplier_id`

#### `po_headers`
来源：`eragent/core/database/models.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `po_header_id` | `Integer` | PK |
| `po_number` | `String(30)` | NOT NULL, UNIQUE |
| `supplier_id` | `String(20)` | NOT NULL, FK -> `ap_suppliers.supplier_id` |
| `supplier_name` | `String(100)` | NOT NULL |
| `status` | `String(20)` | NOT NULL, default=`APPROVED` |
| `creation_date` | `Date` | NOT NULL |
| `total_amount` | `Numeric(15,2)` | NOT NULL |
| `currency` | `String(10)` | NOT NULL, default=`CNY` |

关系：
- N:1 -> `ap_suppliers`
- 1:N -> `po_lines.po_header_id`

#### `po_lines`
来源：`eragent/core/database/models.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `po_line_id` | `Integer` | PK |
| `po_header_id` | `Integer` | NOT NULL, FK -> `po_headers.po_header_id` |
| `po_number` | `String(30)` | NOT NULL |
| `line_num` | `Integer` | NOT NULL, default=`1` |
| `item_code` | `String(20)` | NOT NULL |
| `item_description` | `String(100)` | NOT NULL |
| `quantity` | `Integer` | NOT NULL |
| `unit_price` | `Numeric(15,2)` | NOT NULL |
| `amount` | `Numeric(15,2)` | NOT NULL |
| `category` | `String(30)` | NOT NULL |
| `standard_price` | `Numeric(15,2)` | NOT NULL |

关系：
- N:1 -> `po_headers`
- 1:N -> `po_line_locations.po_line_id`
- 1:N -> `rcv_transactions.po_line_id`

#### `po_line_locations`
来源：`eragent/core/database/models.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `line_location_id` | `Integer` | PK |
| `po_line_id` | `Integer` | NOT NULL, FK -> `po_lines.po_line_id` |
| `po_number` | `String(30)` | NOT NULL |
| `promised_date` | `Date` | NOT NULL |
| `need_by_date` | `Date` | NOT NULL |
| `quantity` | `Integer` | NOT NULL |

#### `rcv_transactions`
来源：`eragent/core/database/models.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `transaction_id` | `Integer` | PK |
| `shipment_header_id` | `Integer` | NOT NULL |
| `po_number` | `String(30)` | NOT NULL |
| `po_line_id` | `Integer` | NOT NULL, FK -> `po_lines.po_line_id` |
| `transaction_type` | `String(20)` | NOT NULL, default=`RECEIVE` |
| `quantity` | `Integer` | NOT NULL |
| `accepted_quantity` | `Integer` | NOT NULL |
| `rejected_quantity` | `Integer` | NOT NULL, default=`0` |
| `transaction_date` | `Date` | NOT NULL |
| `supplier_id` | `String(20)` | NOT NULL |

#### `ap_invoices`
来源：`eragent/core/database/models.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `invoice_id` | `Integer` | PK |
| `invoice_number` | `String(30)` | NOT NULL, UNIQUE |
| `po_number` | `String(30)` | NOT NULL |
| `supplier_id` | `String(20)` | NOT NULL, FK -> `ap_suppliers.supplier_id` |
| `supplier_name` | `String(100)` | NOT NULL |
| `invoice_amount` | `Numeric(15,2)` | NOT NULL |
| `invoice_date` | `Date` | NOT NULL |
| `due_date` | `Date` | NOT NULL |
| `discount_due_date` | `Date` | NULL |
| `status` | `String(20)` | NOT NULL, default=`VALIDATED` |
| `payment_terms` | `String(20)` | NOT NULL, default=`NET30` |

#### `ap_payments`
来源：`eragent/core/database/models.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `payment_id` | `Integer` | PK |
| `payment_number` | `String(30)` | NOT NULL, UNIQUE |
| `invoice_number` | `String(30)` | NOT NULL |
| `supplier_id` | `String(20)` | NOT NULL, FK -> `ap_suppliers.supplier_id` |
| `payment_amount` | `Numeric(15,2)` | NOT NULL |
| `payment_date` | `Date` | NOT NULL |
| `payment_method` | `String(20)` | NOT NULL, default=`BANK_TRANSFER` |

### 编辑器表

#### `ontology_entity_categories`
来源：`eragent/core/editor/models.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `id` | `String(50)` | PK |
| `code` | `String(50)` | NOT NULL, UNIQUE |
| `name_cn` | `String(100)` | NOT NULL |
| `description` | `Text` | NULL |
| `color` | `String(20)` | NULL |
| `icon` | `String(20)` | NULL |
| `sort_order` | `Integer` | NOT NULL, default=`0` |
| `is_active` | `Boolean` | NOT NULL, default=`true` |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |
| `updated_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |

索引：
- `ix_ontology_entity_categories_active_sort(is_active, sort_order)`

#### `ontology_property_categories`
来源：`eragent/core/editor/models.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `id` | `String(50)` | PK |
| `code` | `String(50)` | NOT NULL, UNIQUE |
| `name_cn` | `String(100)` | NOT NULL |
| `color` | `String(20)` | NULL |
| `sort_order` | `Integer` | NOT NULL, default=`0` |
| `is_active` | `Boolean` | NOT NULL, default=`true` |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |
| `updated_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |

索引：
- `ix_ontology_property_categories_active_sort(is_active, sort_order)`

#### `ontology_business_tags`
来源：`eragent/core/editor/models.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `id` | `String(50)` | PK |
| `code` | `String(50)` | NOT NULL, UNIQUE |
| `name_cn` | `String(100)` | NOT NULL |
| `color` | `String(20)` | NULL |
| `icon` | `String(20)` | NULL |
| `description` | `Text` | NULL |
| `is_active` | `Boolean` | NOT NULL, default=`true` |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |
| `updated_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |

索引：
- `ix_ontology_business_tags_active(is_active)`

#### `ontology_relation_categories`
来源：`eragent/core/editor/models.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `id` | `String(50)` | PK |
| `code` | `String(50)` | NOT NULL, UNIQUE |
| `name_cn` | `String(100)` | NOT NULL |
| `description` | `Text` | NULL |
| `sort_order` | `Integer` | NOT NULL, default=`0` |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |
| `updated_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |

索引：
- `ix_ontology_relation_categories_sort(sort_order)`

#### `ontology_entities_template`
来源：`eragent/core/editor/models.py`

注意：ORM 属性名是 `metadata_col`，数据库真实列名是 `metadata`。

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `id` | `String(50)` | PK |
| `code` | `String(100)` | NOT NULL, UNIQUE |
| `name_cn` | `String(100)` | NOT NULL |
| `category_id` | `String(50)` | NOT NULL, FK -> `ontology_entity_categories.id` |
| `description` | `Text` | NULL |
| `metadata` | `JSON` | NULL |
| `is_active` | `Boolean` | NOT NULL, default=`true` |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |
| `updated_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |

索引：
- `ix_ontology_entities_template_active(is_active)`

#### `ontology_models`
来源：`eragent/core/editor/models.py`

注意：ORM 属性名是 `metadata_col`，数据库真实列名是 `metadata`。

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `id` | `String(50)` | PK |
| `code` | `String(100)` | NOT NULL, INDEX |
| `name` | `String(200)` | NOT NULL |
| `save_time` | `DateTime(timezone=True)` | NOT NULL, server default=`now()`, INDEX |
| `status` | `String(20)` | NOT NULL, default=`DRAFT` |
| `description` | `Text` | NULL |
| `metadata` | `JSON` | NULL |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |

#### `ontology_nodes_config`
来源：`eragent/core/editor/models.py`

注意：ORM 属性名是 `metadata_col`，数据库真实列名是 `metadata`。

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `id` | `String(50)` | PK |
| `model_id` | `String(50)` | NOT NULL, FK -> `ontology_models.id`, ON DELETE CASCADE, INDEX |
| `entity_template_id` | `String(50)` | NULL |
| `node_name` | `String(200)` | NULL |
| `display_name` | `String(200)` | NULL |
| `style_config` | `JSON` | NULL |
| `metadata` | `JSON` | NULL |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |
| `updated_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |

#### `ontology_edges_config`
来源：`eragent/core/editor/models.py`

注意：ORM 属性名是 `metadata_col`，数据库真实列名是 `metadata`。

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `id` | `String(50)` | PK |
| `model_id` | `String(50)` | NOT NULL, FK -> `ontology_models.id`, ON DELETE CASCADE, INDEX |
| `relation_template_id` | `String(50)` | NULL |
| `source_node_config_id` | `String(50)` | NOT NULL |
| `target_node_config_id` | `String(50)` | NOT NULL |
| `edge_name` | `String(200)` | NULL |
| `style_config` | `JSON` | NULL |
| `property_values` | `JSON` | NULL |
| `metadata` | `JSON` | NULL |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |
| `updated_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |

### 会话 / 记忆 / 报告 / 可观测性 / DAG

#### `chat_sessions`
来源：`eragent/core/chat/tables.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `id` | `String(36)` | PK |
| `user_id` | `String(64)` | NOT NULL |
| `title` | `String(120)` | NOT NULL, server default=`新对话` |
| `title_auto` | `Boolean` | NOT NULL, server default=`true` |
| `message_count` | `Integer` | NOT NULL, server default=`0` |
| `last_message_preview` | `String(120)` | NULL |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |
| `updated_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |
| `deleted_at` | `DateTime(timezone=True)` | NULL |

索引：
- `ix_chat_sessions_user_updated(user_id, updated_at DESC)`，且 `deleted_at IS NULL`

#### `chat_messages`
来源：`eragent/core/chat/tables.py`

注意：数据库列名为 `metadata_`，不是 `metadata`。

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `id` | `String(36)` | PK |
| `session_id` | `String(36)` | NOT NULL |
| `role` | `String(16)` | NOT NULL |
| `content` | `Text` | NOT NULL |
| `status` | `String(16)` | NOT NULL, server default=`success` |
| `duration_ms` | `Integer` | NULL |
| `trace_id` | `String(64)` | NULL |
| `metadata_` | `JSON` | NULL |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |

索引：
- `ix_chat_messages_session_created(session_id, created_at)`

#### `memories`
来源：`eragent/core/memory/tables.py`

注意：旧迁移中曾把 `metadata` 重命名为 `attrs`；当前真实列名是 `attrs`。

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `id` | `String(36)` | PK |
| `user_id` | `String(128)` | NOT NULL, INDEX |
| `session_id` | `String(128)` | NOT NULL, INDEX |
| `memory_type` | `String(64)` | NOT NULL |
| `content` | `Text` | NOT NULL |
| `content_hash` | `String(16)` | NULL |
| `attrs` | `JSON` | NULL |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |

索引 / 迁移补充：
- PostgreSQL FTS：`memories_content_fts`
- 复合索引：`memories_user_created(user_id, created_at DESC)`
- 去重索引：`memories_user_hash_created(user_id, content_hash, created_at DESC)`

#### `reports`
来源：`eragent/core/memory/tables.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `id` | `String(36)` | PK |
| `user_id` | `String(128)` | NOT NULL |
| `session_id` | `String(128)` | NOT NULL, INDEX |
| `query` | `Text` | NOT NULL |
| `analysis_type` | `String(64)` | NOT NULL |
| `time_range` | `String(128)` | NULL |
| `result_json` | `Text` | NULL |
| `report_markdown` | `Text` | NULL |
| `anomaly_count` | `Integer` | NOT NULL, default=`0` |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |

索引：
- `reports_user_created(user_id, created_at DESC)`

#### `trace_runs`
来源：`eragent/core/observability/tables.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `trace_id` | `String(36)` | PK |
| `agent_name` | `String(64)` | NOT NULL |
| `session_id` | `String(64)` | NULL, INDEX |
| `user_id` | `String(64)` | NULL, INDEX |
| `status` | `String(16)` | NOT NULL, default=`running` |
| `started_at` | `DateTime` | NOT NULL, INDEX |
| `finished_at` | `DateTime` | NULL |
| `duration_ms` | `Float` | NULL |
| `model_call_count` | `Integer` | NOT NULL, default=`0` |
| `tool_call_count` | `Integer` | NOT NULL, default=`0` |
| `error` | `Text` | NULL |

索引：
- `ix_trace_runs_started_at_desc(started_at DESC)`

#### `trace_spans`
来源：`eragent/core/observability/tables.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `span_id` | `String(36)` | PK |
| `trace_id` | `String(36)` | NOT NULL, FK -> `trace_runs.trace_id`, ON DELETE CASCADE, INDEX |
| `parent_span_id` | `String(36)` | NULL |
| `span_type` | `String(16)` | NOT NULL |
| `name` | `String(128)` | NOT NULL |
| `status` | `String(16)` | NOT NULL, default=`ok` |
| `started_at` | `DateTime` | NOT NULL |
| `finished_at` | `DateTime` | NULL |
| `duration_ms` | `Float` | NULL |
| `attributes` | `JSON` | NULL |
| `error` | `Text` | NULL |

索引：
- `ix_trace_spans_trace_started(trace_id, started_at)`
- `ix_trace_spans_type_name(span_type, name)`

#### `dag_cases`
来源：`eragent/core/orchestrator/dag/tables.py`

| 字段 | 类型 | 约束 / 默认值 |
| --- | --- | --- |
| `id` | `Integer` | PK, auto increment |
| `query_hash` | `String(16)` | NOT NULL, UNIQUE |
| `query` | `Text` | NOT NULL |
| `analysis_type` | `String(64)` | NOT NULL |
| `dag_definition` | `JSON` | NOT NULL |
| `route_type` | `String(32)` | NOT NULL |
| `task_count` | `Integer` | NOT NULL |
| `duration_sec` | `Float` | NULL |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()` |
| `updated_at` | `DateTime(timezone=True)` | NOT NULL, server default=`now()`, onupdate=`now()` |

索引：
- `dag_cases_analysis_type(analysis_type)`
