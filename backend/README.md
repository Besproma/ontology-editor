# Ontology Editor Backend (本体编辑器后端)

本项目为图谱本体建模编辑器的后端支撑系统，提供元数据层、模板层等核心结构的存储管理能力。采用 FastAPI + SQLAlchemy 构建，具有高度的可迁移性和扩展性。

## 技术栈
- 框架：FastAPI
- ORM：SQLAlchemy
- 数据库：SQLite (默认) / 可无缝迁移至 PostgreSQL/MySQL

## 项目结构
```
backend/
├── app/
│   ├── db/
│   │   ├── database.py       # 数据库引擎与会话配置
│   │   └── init_db.py        # 数据库初始化脚本
│   ├── models/
│   │   ├── metadata_models.py # 元数据层表结构定义
│   │   └── template_models.py # 模板层表结构定义
│   ├── services/             # 业务逻辑服务层 (LangChain/Graph 核心)
│   └── main.py               # FastAPI 启动入口
```

## 数据库配置与迁移
系统默认使用轻量级的 SQLite (`ontology_editor.db`) 方便本地快速启动。
若需迁移至生产环境（如 PostgreSQL），只需配置环境变量 `DATABASE_URL`：
```bash
export DATABASE_URL="postgresql://user:password@localhost/ontology_db"
```

## 快速启动
1. 安装依赖
```bash
uv venv --python 3.10 .venv310
source .venv310/bin/activate
uv pip install -r requirements.txt
```

2. 初始化数据库 (建表)
```bash
PYTHONPATH=. python app/db/init_db.py
```

3. 配置环境变量 (`backend/.env`)
```env
# Neo4j
NEO4J_URI=bolt://127.0.0.1:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password
NEO4J_DATABASE=neo4j

# Agent LLM（仅支持 OpenAI 兼容网关，必须显式配置）
AGENT_LLM_API_KEY=your_gateway_key
AGENT_LLM_MODEL_NAME=gpt-5.4
AGENT_LLM_BASE_URL=https://your-gateway.example.com/v1
AGENT_LLM_USE_RESPONSES_API=true
AGENT_LLM_TEMPERATURE=0.0
AGENT_LLM_TIMEOUT_SECONDS=60

# Graphiti（仅支持 OpenAI 兼容网关，必须显式配置）
GRAPHITI_MEMORY_ENABLED=true
GRAPHITI_API_KEY=your_gateway_key
GRAPHITI_BASE_URL=https://your-gateway.example.com/v1
GRAPHITI_LLM_MODEL_NAME=gpt-5.4
GRAPHITI_LLM_SMALL_MODEL_NAME=gpt-5.4-nano
GRAPHITI_LLM_TEMPERATURE=1.0
GRAPHITI_LLM_MAX_TOKENS=128000
GRAPHITI_EMBEDDING_MODEL_NAME=text-embedding-3-small
GRAPHITI_RERANKER_MODEL_NAME=gpt-5.4
```

说明：
- Agent 当前通过 LangGraph 编排工具链，并使用 OpenAI 兼容 `responses` API 调用模型。
- 若网关不支持 `chat/completions`，请保持 `AGENT_LLM_USE_RESPONSES_API=true`。

4. 启动服务
```bash
uvicorn app.main:app --reload
```
