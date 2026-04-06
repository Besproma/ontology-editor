# Ontology Editor

采购领域数据智能分析工作台与本体建模编辑器。

当前仓库包含两个核心入口：

- `/`：采购领域 Agent 工作台，支持多会话对话、按需图谱回显、Neo4j 图查询与 Graphiti 记忆接入
- `/editor`：本体建模页，支持实体、属性、关系、分类、标签和模型快照维护

## 当前能力

- 本体建模：画布拖拽建模、属性编辑、关系维护、实体分类/属性分类/标签管理
- 工作台对话：基于 LangGraph + LangChain 的 tool-first agent
- 图查询：从 Neo4j 读取本体层与实例层数据，前端按需展示图谱与节点详情
- 模型发布：生成可导入 Neo4j 或 Graphiti 的发布文件
- 模型导出/导入：导出 bundle 用于当前系统跨环境迁移，再导入恢复
- 实例数据脚本：支持生成采购领域样例实例并写入 Neo4j

## 技术栈

- 前端：Next.js 16、React、TypeScript、Tailwind CSS、Zustand、vis-network
- 后端：FastAPI、SQLAlchemy、Pydantic v2
- Agent：LangGraph、LangChain
- 图数据库：Neo4j
- 记忆层：Graphiti

## 快速开始

### 前提条件

- Node.js 18+
- Python 3.10+
- Neo4j 5+

### 1. 克隆仓库

```bash
git clone https://github.com/Besproma/ontology-editor.git
cd ontology-editor
```

### 2. 启动后端

```bash
cd backend
uv venv --python 3.10 .venv310
source .venv310/bin/activate
uv pip install -r requirements.txt
PYTHONPATH=. python app/db/init_db.py
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

后端依赖 `backend/.env`，至少需要配置：

```env
NEO4J_URI=bolt://127.0.0.1:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password
NEO4J_DATABASE=neo4j

AGENT_LLM_API_KEY=your_gateway_key
AGENT_LLM_MODEL_NAME=gpt-5.4
AGENT_LLM_BASE_URL=https://your-gateway.example.com/v1
AGENT_LLM_USE_RESPONSES_API=true
```

说明：

- Agent 和 Graphiti 都只走 `backend/.env` 中显式配置的 OpenAI 兼容网关
- 不再回退官方接口
- 如果网关不支持 `chat/completions`，请保持 `AGENT_LLM_USE_RESPONSES_API=true`

### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
```

访问：

- 工作台：`http://localhost:3000`
- 本体建模：`http://localhost:3000/editor`
- 后端文档：`http://127.0.0.1:8000/docs`

## 数据与发布

- 本体元数据与模型快照存储在业务库中
- 发布后的本体结构与业务实例数据写入 Neo4j
- `publish`：生成 Neo4j / Graphiti 可导入文件
- `export`：导出当前系统可再次导入的 bundle
- `import`：导入 bundle 恢复模型与元数据

采购实例数据可通过后端脚本生成，例如：

```bash
cd backend
PYTHONPATH=. .venv310/bin/python -m app.db.generate_procurement_instances --import-neo4j
```

## 开发文档

开始改代码前，建议先看：

- [`DEVELOPMENT_GUIDE.md`](./DEVELOPMENT_GUIDE.md)：项目速览、入口、数据流、数据库和约束
- [`AGENT_DEVELOPMENT_DOC.md`](./AGENT_DEVELOPMENT_DOC.md)：历史决策、遗留问题、联调注意点
- [`AGENTS.md`](./AGENTS.md)：仓库开发规范
- [`backend/README.md`](./backend/README.md)：后端环境与网关配置说明

## 当前注意点

- “本体实体”和“业务实例”是两层数据，不应混为一谈
- Neo4j 图查询已经支持两层数据回读，但图问题的最终回答仍依赖外部 LLM 网关稳定性
- Graphiti 与本体图当前共用同一个 Neo4j，代码里已做查询隔离
