import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker

# 数据库配置能力，方便未来迁移 (默认使用 SQLite，支持通过环境变量切换至 PostgreSQL/MySQL)
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ontology_editor.db")

# 对于 SQLite 需要添加特殊参数以支持并发
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    DATABASE_URL, connect_args=connect_args
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
