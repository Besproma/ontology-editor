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
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. 初始化数据库 (建表)
```bash
PYTHONPATH=. python app/db/init_db.py
```

3. 启动服务
```bash
uvicorn app.main:app --reload
```
