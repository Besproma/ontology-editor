# CLAUDE.md - ERP Analysis Agent (eragent) & 本体建模编辑器

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述
本项目是 ERP 采购分析智能体（基于 LangChain + OWL）与本体建模编辑器（Ontology Editor）的**合并工程**。当前为**正式生产版本**，以 ERP 分析业务为主体（首发聚焦 P2P 模块），本体编辑器作为其核心支撑子模块。两者共享基础设施（数据库、可观测性）。
当前正式开发入口以 `eragent/` 与 `eragent-front/` 为准，仓库内不再保留旧工作区备份。

## 🚨 CRITICAL REQUIREMENTS (Agent 核心协作指令)
1. **阅读上下文**：在开始任何开发任务之前，必须默认主动读取项目根目录下的 `AGENT_DEVELOPMENT_DOC.md` 文件（掌握实时状态、架构决定与踩坑记录）。
2. **TDD 优先 (测试驱动开发) - 强制要求**：**必须先编写/补充测试用例，再进行功能开发**。开发完成后，必须全部通过测试用例才算该项开发真正完成。不接受没有测试覆盖的业务逻辑提交。
3. **文档同步**：每次完成核心功能的修改或排查完重点 Bug 后，必须主动更新 `AGENT_DEVELOPMENT_DOC.md`。
4. **沟通效率**：执行任务修改代码，不要废话，不要输出大量推导过程，直接执行修改。

## 1. 版本定位与代码质量（生产标准 & 零坏味道）
- **生产级要求**：配置项要齐全；失败必须有日志/metric，绝不接受 `except: pass` 静默吞异常；数据库变更必须走 Alembic 迁移，不依赖 `create_all` 兜底。
- **单一职责原则 (SRP)**：一个函数只做一件事，一个文件只包含一个核心组件或逻辑集。
- **拒绝魔法数字**：所有物理常数、定时器时长、枚举必须提取为语义化常量。
- **清晰命名与提前返回**：变量名必须达意（拒绝 `val`, `e`, `data1`）。避免 `if-else` 深层嵌套，错误和边缘情况尽早 `return`。
- **注释规范**：代码本身说明“是什么”，注释需要说明“为什么这么写”。不写“调试用”分支或注释掉的代码。

## 2. 技术栈与语言约束
- **后端 (FastAPI + Python ≥ 3.11)**：
  - 所有函数参数和返回值必须包含严格的 Python Type Hints。
  - 严格使用 FastAPI 的 `Depends(get_session)` 注入 Session，确保连接可靠关闭。
  - ORM: SQLAlchemy 2.0 (统一 engine)；底层依赖 PostgreSQL + Neo4j + Chroma。
- **前端 (Next.js / Vite + React + TS)**：
  - 坚决杜绝使用 `any`，使用 `unknown` 并配合类型守卫，或定义清晰的 `interface`/`type`。
  - **状态管理 (Zustand)**：严禁直接 Mutation 状态数组，必须使用纯函数和扩展运算符返回新对象。
  - **本体编辑器图谱渲染 (vis-network)**：对 `DataSet` 的操作必须使用**批量更新 (Batch Update)**。画布上的属性辅助节点仅用于可视化展示，保存（`POST /models`）前必须将其过滤剔除。

## 3. 项目架构与设计决策 (eragent 规范)
- **统一数据库层**：长期记忆、可观测性 trace、分析报告，以及**本体编辑器的快照/元数据**，共用 `core/database` 的 SQLAlchemy engine。各业务模块在自己的 `tables.py` 或 `models.py` 中声明表。
- **依赖与 Import 约定**：后端模块使用**不带项目前缀**的绝对导入（例如 `from core.database.engine import get_session`）。
- **本体编辑器定位**：作为管理模型和快照的 CRUD 子模块。采用时间戳快照机制（Snapshot），不维护复杂的版本树，自动保留最近 10 次记录。原编辑器中的 Agent 能力在合并后舍弃。
- **可观测性与内存管理**：通过 LangChain 中间件采集 agent/tool 执行 trace 写入 PostgreSQL。长期记忆按 `user_id` 隔离，短期记忆由 checkpointer 按 `session_id` 隔离。

## 4. 测试与运行 (贯彻 TDD 流)
- **TDD 开发流**：
  1. 根据需求，在 `tests/` 目录下编写对应的 `pytest` 测试用例（覆盖率要求 ≥ 90%）。
  2. 运行测试，确保其失败（RED 阶段）。
  3. 编写/修改业务代码（遵循上述代码规范）。
  4. 运行并使得测试通过（GREEN 阶段），且不能破坏原有测试用例。
- **运行后端测试命令**：
  ```bash
  cd eragent
  pytest --cov=. --cov-report=term-missing --cov-fail-under=90
  ```
- **数据库迁移命令**：
  ```bash
  alembic revision --autogenerate -m "新增描述"
  alembic upgrade head
  ```
