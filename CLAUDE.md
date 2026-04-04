# 本体建模编辑器 (Ontology Editor) - AI 开发指南

这份指南为 AI 助手及开发者提供当前项目的架构原则、代码规范与质量要求。在进行任何代码修改或功能新增时，**必须**遵循以下规范，确保代码简洁有效、架构分明、拒绝坏味道（Code Smells）。

**CRITICAL REQUIREMENT (最高优先级指令):** 
作为 Agent，在开始任何开发任务之前，你必须**默认主动读取项目根目录下的 `AGENT_DEVELOPMENT_DOC.md` 文件**。该文件包含了实时的开发状态、核心踩坑记录和具体的文件映射。b

## 1. 项目架构分层
项目分为前后端分离架构，主要服务于“五层本体架构”（业务流程层、元数据层、模板层、配置层、运行时层）。

### Frontend (`/frontend`)
- **框架**: Next.js 16.2 (App Router), React 18+
- **状态管理**: Zustand (轻量、高性能、去中心化)
- **图谱渲染**: `vis-network` 和 `vis-data` (Canvas 物理引擎，专为万级大图谱优化)
- **UI 规范**: Tailwind CSS + shadcn/ui + Lucide Icons

### Backend (`/backend`)
- **框架**: Python 3.10+, FastAPI (全异步/同步兼容)
- **ORM与数据库**: SQLAlchemy, SQLite (开发环境), PostgreSQL (生产环境), Neo4j (图数据库引擎)
- **Agent/AI**: LangChain / LangGraph 驱动的智能体

## 2. 常用开发命令
- **前端开发**: `cd frontend && npm run dev`
- **前端构建**: `cd frontend && npm run build`
- **前端检查**: `cd frontend && npm run lint`
- **后端开发**: `cd backend && source .venv/bin/activate && uvicorn app.main:app --reload`
- **后端建表**: `cd backend && source .venv/bin/activate && PYTHONPATH=. python app/db/init_db.py`

## 3. 代码质量与“零坏味道”原则 (Zero Code Smells)

### 3.1 总体代码要求 (通用)
1. **单一职责原则 (SRP)**：一个函数只做一件事，一个文件只包含一个核心组件或逻辑集。如果文件超过 300 行，考虑拆分。
2. **拒绝魔法数字 (No Magic Numbers)**：所有物理常数、定时器时长、固定枚举必须提取为语义化的常量（如 `const EXPAND_RADIUS = 130;`）。
3. **清晰命名**：变量名必须达意，宁可长不可缩写。拒绝 `val`, `e`, `data1` 等无意义命名。
4. **提前返回 (Early Return)**：避免 `if-else` 的深层嵌套，错误和边缘情况尽早 `return`。
5. **注释说明“为什么”**：代码本身说明了“是什么”，注释需要说明“为什么这么写”（尤其是涉及复杂算法、图谱坐标计算、性能 Workaround 时）。

### 3.2 前端开发规范 (TypeScript/React)
1. **严格的类型检查**：
   - 坚决杜绝使用 `any`，使用 `unknown` 并配合类型守卫，或定义清晰的 `interface`/`type`。
   - 禁用 `@ts-ignore`，必须使用时改用带说明的 `@ts-expect-error`。
2. **React 纯净性 (Purity)**：
   - 不允许在渲染函数中调用非纯函数（如 `Date.now()`, `Math.random()` 等），必须放在 Event Handler 或 `useEffect` 中，防止引发不稳定的重渲染和 ESLint 报错。
3. **不可变状态 (Immutability)**：
   - Zustand 中更新状态必须返回新对象，严禁直接修改原引用（如 `state.nodes.push()` 是**严禁**的，必须用 `[...state.nodes, newNode]`）。
4. **万级图谱性能底线 (CRITICAL)**：
   - 对 `vis-network` 的 `DataSet` 操作，必须使用**批量更新 (Batch Update)**（如准备好数组后一次性 `.add()` / `.update()`）。
   - 严禁在图谱大数组循环中使用 `O(N)` 的 API（如 `.includes()` 或 `.find()`），必须先转化为 `Set` 或 `Map` 以保证 `O(1)` 的查询性能。
   - 当节点数庞大时，及时关闭物理引擎 (`physics: false`) 和禁用拖拽连线显示 (`hideEdgesOnDrag: true`)。

### 3.3 后端开发规范 (Python/FastAPI)
1. **类型提示 (Type Hints)**：所有函数参数和返回值必须包含严格的 Python Type Hints。
2. **路由与逻辑分离**：FastAPI 的 `router` 仅负责请求解析和响应格式化，核心业务逻辑必须下沉到 `services/` 层。
3. **数据库连接生命周期**：严格使用 FastAPI 的 `Depends(get_db)` 注入 Session，确保请求结束时数据库连接可靠关闭或回滚。
4. **统一响应结构**：接口返回需遵循标准化规范，并利用 Pydantic 做好请求体验证。

## 4. Agent 协作准则
如果你是 Claude Code 正在阅读此文件：
1. 请保持输出极为简练：执行任务，修改代码，不要废话，不要输出大量推导过程。
2. 如果你在修改现有的前端图谱代码，修改前**务必**复查会不会破坏批量更新的性能机制。
3. 增加新功能前，优先在代码库内搜索是否已有现成的类型或工具函数。
4. **CRITICAL**: 每次完成核心功能的修改或排查完重点 Bug 后，必须主动打开并更新项目根目录下的 `AGENT_DEVELOPMENT_DOC.md`，将你的改动、文件映射关系和踩坑记录同步进去，确保接手的 Agent 随时掌握最新的开发上下文！
