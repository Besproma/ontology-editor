# 仓库开发规范

## 项目结构
- `frontend/`：Next.js 16 + TypeScript 前端。
- `frontend/src/app/page.tsx`：采购领域 Agent 工作台主入口。
- `frontend/src/app/editor/page.tsx`：本体建模副页面入口。
- `frontend/src/components/editor/`：编辑器与工作台核心组件，包括画布、左侧模板库、右侧检查器、图回显工作区。
- `frontend/src/store/`：Zustand 状态管理，核心是 `editorStore.ts`。
- `frontend/src/lib/`：前端 API 封装。
- `backend/`：FastAPI + SQLAlchemy 后端。
- `backend/app/api/v1/endpoints/`：接口路由。
- `backend/app/models/`：数据库模型。
- `backend/app/services/`：核心业务服务，包括 Agent、Neo4j 查询、Graphiti 记忆、模型发布/导出。
- `backend/app/db/`：数据库初始化、种子数据与 Neo4j 实例生成脚本。

## 启动与构建
前端目录 `frontend/`：
- `npm run dev`：本地开发
- `npm run build`：生产构建
- `npm run lint`：运行 ESLint

后端目录 `backend/`：
- `uv venv --python 3.10 .venv310`
- `source .venv310/bin/activate`
- `uv pip install -r requirements.txt`
- `PYTHONPATH=. python3 app/db/init_db.py`：初始化数据库
- `backend/.env`：必须显式配置 Neo4j；Agent / Graphiti 仅支持从这里读取 OpenAI 兼容网关配置
- `uvicorn app.main:app --reload`：启动接口服务

## 代码风格
- 前端使用 TypeScript，缩进 2 空格。
- React 组件文件使用 `PascalCase`，变量和函数使用 `camelCase`。
- 后端使用 Python，遵循 PEP 8，缩进 4 空格，命名使用 `snake_case`。
- 优先写明确类型，避免 `any`；接口响应结构建议先定义类型再消费。
- 路由层只做参数校验和分发，业务逻辑尽量收敛到模型或服务层。
- Agent 相关编排与工具调用必须基于 LangChain 或 LangGraph，不接受绕过框架的直连式实现。
- Agent、Graphiti、Neo4j 相关运行配置统一从 `backend/.env` 读取，不要在代码里写死或回退到其他环境变量。
- 不允许写堆补丁式、重复逻辑堆叠、职责混乱、难以维护的“屎山代码”。
- 当现有实现已经明显失去可维护性时，应主动重构后再继续开发，不要在坏结构上持续叠加需求。
- 重构时优先保证职责清晰、命名准确、重复逻辑收敛、接口边界稳定；不要为了短期交付牺牲长期可维护性。

### 具体编码规范
- 一个文件只承载一个主要职责；页面负责组装，复杂交互拆到独立组件，复杂业务逻辑拆到独立 service / hook / util。
- 同一段逻辑在两个以上位置出现时，必须抽取复用；禁止复制粘贴后各自小改。
- 单个函数若同时处理参数清洗、业务判断、数据读写、错误兜底等多个职责，应拆分；避免超长函数和超深嵌套。
- 出现 3 层以上条件嵌套、多个 `if/elif` 分支反复判断同一语义、或一个组件同时维护过多状态时，应优先重构。
- 禁止保留无引用旧代码、注释掉的大段历史实现、无意义兼容分支和不会再被使用的临时代码；清理要与功能改动一起完成。
- 禁止魔法数字、魔法字符串散落在业务代码中；可复用枚举、常量、阈值应提取到就近常量或配置层。
- 错误处理必须显式：要么返回结构化错误，要么抛出明确异常；禁止吞错、静默失败、假成功、假回复。

### 前端规范
- `page.tsx` 只负责页面编排和状态串联，不直接承载大段图计算、数据转换或复杂视觉逻辑。
- 图谱渲染、会话面板、建模工作区等重组件必须拆分，避免单文件持续膨胀。
- Zustand store 负责状态与动作，不在组件里复制一套同构状态；状态更新保持单向数据流，避免跨组件隐式耦合。
- API 响应结构先定义类型再消费；禁止把后端返回当作 `any` 直接透传到组件树。
- UI 改动不能只修表层样式；如果交互结构不合理，应同步调整组件边界和状态流。

### 后端规范
- endpoint 只做入参校验、权限/异常转换和响应封装；查询拼装、业务判断、第三方集成放到 service。
- service 要保持边界清晰：Neo4j、Graphiti、LLM、模型交换等外部依赖分别隔离，不把多种外部调用混写在一个函数里。
- 数据结构尽量稳定，新增字段优先向后兼容；不要随意改变已有接口语义。
- 配置统一从 `backend/.env` 和 `settings` 进入，禁止在 service 内部散落读取环境变量。
- 涉及图查询、发布导出、实例生成等重逻辑时，优先补充最小可验证脚本或测试，避免只靠人工猜测。

### 触发重构的条件
- 修改一个功能时，需要顺手修补多个无关 bug 才能跑通。
- 新需求只能通过继续复制旧分支、叠加例外判断或插入特殊 case 才能实现。
- 同一个文件已经同时承担页面布局、状态编排、接口调用、数据转换、错误处理等多种职责。
- 命名已经不能准确表达语义，或者新人阅读代码无法在短时间内判断数据流向。
- 为了赶进度准备加入“先这样顶一下”的临时实现时，应停下来先做局部重构。

## 测试与自检
- 当前仓库有局部自动化测试，但仍不是完整测试集，提交前至少做最小自检。
- 前端：运行 `npm run lint`。
- 后端：启动 `uvicorn` 后手动验证关键接口，如 `/api/v1/editor/models`、`/api/v1/agent/chat`。
- 新增测试时建议：
  - 前端放在同目录 `*.test.ts(x)` 或 `__tests__/`
  - 后端放在 `backend/tests/test_*.py`

## 文档维护
- 当修改影响项目入口、核心数据流、数据库主表、关键接口、Agent 链路、Neo4j/Graphiti 接入时，必须同步更新 `DEVELOPMENT_GUIDE.md`。
- `DEVELOPMENT_GUIDE.md` 的最后更新时间需要精确到秒，并明确写“北京时间”，不要写有歧义的 `CST`。
- 历史决策、踩坑、兼容性限制发生变化时，补充更新 `AGENT_DEVELOPMENT_DOC.md`。

## 提交与 PR
- 建议使用 Conventional Commits：`feat:`、`fix:`、`refactor:`、`docs:`。
- 每次提交只解决一类问题，不把前后端无关修改混在一起。
- PR 需要说明：
  - 修改目标
  - 影响路径
  - 验证方式
  - UI 变更截图或录屏

## 配置与安全
- 生产环境通过 `DATABASE_URL` 切换数据库，不要直接修改代码中的连接信息。
- 不提交密钥、令牌、`.env` 内容。
- 调整前端 API 地址或后端 CORS 时，前后端要一起验证。
