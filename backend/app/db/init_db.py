from app.db.database import engine, Base
import app.models.metadata_models
import app.models.template_models
import app.models.config_models

def init_db():
    print("正在创建数据库表结构...")
    Base.metadata.create_all(bind=engine)
    print("数据库表结构创建完成！")

if __name__ == "__main__":
    init_db()
