# Database Schema Change Request

## 使用说明
- 这是数据库模型修改的唯一维护入口。
- 你只需要在本文件中补充“目标结构”或“字段变更要求”，不需要自己同时改 ORM 和 Alembic。
- 我后续会按这里的内容去改：
  - `eragent/core/database/models.py`
  - `eragent/core/editor/models.py`
  - `eragent/core/chat/tables.py`
  - `eragent/core/memory/tables.py`
  - `eragent/core/observability/tables.py`
  - `eragent/core/orchestrator/dag/tables.py`
  - `eragent/migrations/versions/*.py`

参考基线：
- [database_schema_inventory.md](/Users/iui/Desktop/dev/pro_agent_claude/eragent/docs/database_schema_inventory.md)

## 维护模板

### 1. 变更范围
- 模块：
- 表名：
- 变更类型：`新增表 / 删表 / 新增字段 / 修改字段 / 删除字段 / 调整索引 / 调整约束 / 数据迁移`

### 2. 目标结构
请按下面格式维护，一张表写一段。

```md
#### table_name
- operation:
- source_file:
- remarks:

| field | new_type | nullable | default | pk | unique | index | fk | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| example_field | String(64) | false | - | no | no | yes | - | 示例 |
```

### 3. 数据迁移要求
- 是否需要回填旧数据：
- 是否允许空值过渡：
- 是否需要拆字段 / 合字段：
- 是否需要新增索引或唯一约束：
- 是否需要兼容旧接口：

### 4. 联调影响
- 后端 API 影响：
- 前端类型影响：
- 是否影响导入导出：
- 是否影响 Neo4j 发布：

## 待维护区

请从这里开始直接填写你的修改方案。

---

### 示例占位
- 暂无
