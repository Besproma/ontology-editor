"""
添加属性分类、业务标签和属性标签关联表
"""
from sqlalchemy import create_engine, text

DATABASE_URL = "sqlite:///./ontology_editor.db"
engine = create_engine(DATABASE_URL)

def migrate():
    with engine.connect() as conn:
        # 创建属性分类表
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS ontology_property_categories (
                id VARCHAR(50) PRIMARY KEY,
                code VARCHAR(100) NOT NULL,
                name VARCHAR(200) NOT NULL,
                color VARCHAR(20),
                sort_order INTEGER DEFAULT 0,
                is_active BOOLEAN DEFAULT 1,
                created_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                last_updated_date DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """))

        # 创建业务标签表
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS ontology_business_tags (
                id VARCHAR(50) PRIMARY KEY,
                code VARCHAR(100) NOT NULL,
                name VARCHAR(200) NOT NULL,
                color VARCHAR(20),
                icon VARCHAR(10),
                description TEXT,
                is_active BOOLEAN DEFAULT 1,
                created_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                last_updated_date DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """))

        # 创建属性-标签关联表
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS ontology_property_tags (
                property_id VARCHAR(50),
                tag_id VARCHAR(50),
                created_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (property_id, tag_id)
            )
        """))

        conn.commit()
        print("✅ 数据库表创建成功")

if __name__ == "__main__":
    migrate()
