# 仓库开发规范

## 项目结构
- `frontend/`：Next.js 16 + TypeScript 前端。
- `frontend/src/app/`：页面入口，当前主入口是 `page.tsx`。
- `frontend/src/components/editor/`：编辑器核心组件，包括画布、左侧模板库、右侧检查器。
- `frontend/src/store/`：Zustand 状态管理，核心是 `editorStore.ts`。
- `frontend/src/lib/`：前端 API 封装。
- `backend/`：FastAPI + SQLAlchemy 后端。
- `backend/app/api/v1/endpoints/`：接口路由。
- `backend/app/models/`：数据库模型。
- `backend/app/db/`：数据库初始化与导入脚本。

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
- `uvicorn app.main:app --reload`：启动接口服务

## 代码风格
- 前端使用 TypeScript，缩进 2 空格。
- React 组件文件使用 `PascalCase`，变量和函数使用 `camelCase`。
- 后端使用 Python，遵循 PEP 8，缩进 4 空格，命名使用 `snake_case`。
- 优先写明确类型，避免 `any`；接口响应结构建议先定义类型再消费。
- 路由层只做参数校验和分发，业务逻辑尽量收敛到模型或服务层。

## 测试与自检
- 当前仓库没有完整自动化测试集，提交前至少做最小自检。
- 前端：运行 `npm run lint`。
- 后端：启动 `uvicorn` 后手动验证关键接口，如 `/api/v1/editor/models`。
- 新增测试时建议：
  - 前端放在同目录 `*.test.ts(x)` 或 `__tests__/`
  - 后端放在 `backend/tests/test_*.py`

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
