# eragent

采购分析工作台与本体建模编辑器的合并工程。

当前仓库以 `eragent/` 为后端主工程、`eragent-front/` 为前端主工程；仓库内不再保留旧 `backend/`、`frontend/` 工作区或迁移备份目录。

## 目录说明

- `eragent/`：FastAPI 主服务、数据库访问、编辑器后端、分析能力
- `eragent-front/`：Vite + React 前端，统一承载 `/` 与 `/editor`

## 前提条件

- Node.js 18+
- Python 3.11+
- Neo4j 5+（仅 Neo4j 发布或图库联调时需要）

## 本地开发

### 一键启动

在仓库根目录执行：

```bash
./start.sh
```

脚本会自动完成以下动作：

- 检查并安装 `eragent-front` 前端依赖
- 构建 `eragent-front/dist`
- 检查并创建 `eragent/.venv`
- 安装 `eragent` 后端依赖
- 执行 `alembic upgrade head`
- 若检测到历史失败迁移留下的本地 SQLite 开发库，会自动重建后重新迁移
- 启动同服务模式的 FastAPI

默认访问：

- 工作台：`http://127.0.0.1:8012/`
- 建模编辑器：`http://127.0.0.1:8012/editor`

### 前端开发模式

```bash
cd eragent-front
npm install
VITE_BACKEND_PORT=8012 npm run dev
```

默认访问：

- 工作台：`http://127.0.0.1:3000/`
- 建模编辑器：`http://127.0.0.1:3000/editor`

### 后端开发模式

```bash
cd eragent
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
mkdir -p .data
export DATABASE_URL=sqlite:///./.data/eragent-dev.db
alembic upgrade head
uvicorn api.main:app --host 127.0.0.1 --port 8012 --reload
```

后端入口：

- API 文档：`http://127.0.0.1:8012/docs`
- 健康检查：`http://127.0.0.1:8012/health`

## 单服务托管前后端

如需由 `eragent` 同时托管前端静态资源与 API：

```bash
cd eragent-front
npm install
npm run build
```

```bash
cd eragent
source .venv/bin/activate
export DATABASE_URL=sqlite:///./.data/eragent-dev.db
uvicorn api.main:app --host 127.0.0.1 --port 8012 --reload
```

访问：

- 工作台：`http://127.0.0.1:8012/`
- 建模编辑器：`http://127.0.0.1:8012/editor`

`eragent` 会默认查找仓库根目录下的 `eragent-front/dist`；如需自定义静态资源位置，可额外设置 `FRONTEND_DIST_DIR`。若直接运行 `uvicorn api.main:app`，服务启动时只校验 Alembic 版本，不再自动建表。

## 当前编辑器能力

- 实体分类、属性分类、业务标签、关系分类维护
- 画布建模、属性编辑、关系编辑、历史模型快照
- `bundle` 导入导出
- Neo4j 发布

当前编辑器不再保留 Graphiti 发布入口。

## 开发文档

- [`eragent/AGENTS.md`](./eragent/AGENTS.md)：后端主工程开发规范
- [`DEVELOPMENT_GUIDE.md`](./DEVELOPMENT_GUIDE.md)：当前工程入口、数据流与联调说明
