# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# 本体建模编辑器 (Ontology Editor) - AI 开发指南

这份指南为 AI 助手及开发者提供当前项目的架构原则、代码规范与质量要求。在进行任何代码修改或功能新增时，**必须**遵循以下规范，确保代码简洁有效、架构分明、拒绝坏味道（Code Smells）。

**CRITICAL REQUIREMENT (最高优先级指令):** 
作为 Agent，在开始任何开发任务之前，你必须**默认主动读取项目根目录下的 `AGENT_DEVELOPMENT_DOC.md` 文件**。该文件包含了实时的开发状态、核心踩坑记录和具体的文件映射。

## 1. 常用开发命令

### 前端 (Frontend)
- **开发服务**: `cd frontend && npm run dev` (运行于 http://localhost:3000)
- **生产构建**: `cd frontend && npm run build`
- **代码检查**: `cd frontend && npm run lint`

### 后端 (Backend)
- **激活环境**: `cd backend && source venv/bin/activate` (注：不要使用 .venv，当前环境为 venv)
- **开发服务**: `cd backend && source venv/bin/activate && uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`
- **数据库初始化**: `cd backend && source venv/bin/activate && PYTHONPATH=. python app/db/init_db.py`
- **导入属性字典**: `cd backend && source venv/bin/activate && python import_property_data.py` (从 Excel 导入分类与标签数据)
- **导入模型快照**: `cd backend && source venv/bin/activate && python init_model_from_excel.py` (从 Excel 导入基础快照数据)

## 2. 项目架构分层与核心逻辑
项目分为前后端分离架构，主要服务于“五层本体架构”（业务流程层、元数据层、模板层、配置层、运行时层）。

### Frontend (`/frontend`)
- **技术栈**: Next.js 16.2 (App Router), React 18+, Tailwind CSS, shadcn/ui.
- **状态管理 (Zustand)**: 核心 Store 位于 `src/store/editorStore.ts`。严禁直接 Mutation 状态数组，必须使用纯函数和扩展运算符返回新对象。
- **图谱渲染 (vis-network)**: `src/components/editor/EditorCanvas.tsx` 是渲染核心。
- **性能底线 (CRITICAL)**: 
  - 对 `vis-network` 的 `DataSet` 操作，必须使用**批量更新 (Batch Update)**。
  - 严禁在大数组循环中使用 `O(N)` 的 API（如 `.includes()`），必须先转化为 `Set` 或 `Map`。
  - 节点数庞大时，及时关闭物理引擎 (`physics: false`) 和禁用拖拽连线显示 (`hideEdgesOnDrag: true`)。

### Backend (`/backend`)
- **技术栈**: Python 3.10+, FastAPI, SQLAlchemy 2.0, Pydantic v2.
- **架构**: `router` (路由分发与验证) -> `services` (业务逻辑) -> ORM/DB (数据持久化)。
- **核心数据模型**:
  - `config_models.py`: 模型快照历史、节点、边的持久化 (`Model`, `NodeConfig`, `EdgeConfig`)。
  - `metadata_models.py`: 词典级元数据持久化 (`PropertyCategory`, `BusinessTag` 等)。
  - `template_models.py`: 模板级元数据持久化。
- **模型保存逻辑**: `POST /api/v1/editor/models` 采用时间戳历史记录（Snapshot）机制，不再维护分支/版本树，自动保留最近的10次记录。

## 3. 代码质量与“零坏味道”原则 (Zero Code Smells)

### 3.1 总体代码要求 (通用)
1. **单一职责原则 (SRP)**：一个函数只做一件事，一个文件只包含一个核心组件或逻辑集。
2. **拒绝魔法数字 (No Magic Numbers)**：所有物理常数、定时器时长、固定枚举必须提取为语义化的常量。
3. **清晰命名**：变量名必须达意，宁可长不可缩写。拒绝 `val`, `e`, `data1` 等无意义命名。
4. **提前返回 (Early Return)**：避免 `if-else` 的深层嵌套，错误和边缘情况尽早 `return`。
5. **注释说明“为什么”**：代码本身说明了“是什么”，注释需要说明“为什么这么写”。

### 3.2 语言级约束
- **TypeScript/React**:
  - 坚决杜绝使用 `any`，使用 `unknown` 并配合类型守卫，或定义清晰的 `interface`/`type`。
  - 不允许在渲染函数中调用非纯函数（如 `Date.now()`, `Math.random()` 等）。
- **Python/FastAPI**:
  - 所有函数参数和返回值必须包含严格的 Python Type Hints。
  - 严格使用 FastAPI 的 `Depends(get_db)` 注入 Session，确保请求结束时数据库连接可靠关闭。

## 4. Agent 协作准则
1. 执行任务修改代码，不要废话，不要输出大量推导过程。
2. 如果你在修改现有的前端图谱代码，修改前**务必**复查会不会破坏批量更新的性能机制。
3. 增加新功能前，优先在代码库内搜索是否已有现成的类型或工具函数。
4. **CRITICAL**: 每次完成核心功能的修改或排查完重点 Bug 后，必须主动打开并更新项目根目录下的 `AGENT_DEVELOPMENT_DOC.md`，将你的改动、文件映射关系和踩坑记录同步进去，确保接手的 Agent 随时掌握最新的开发上下文！
