"""
数据库迁移脚本：将版本管理模式改为时间戳历史记录模式
"""
import sqlite3
from datetime import datetime

db_path = "./ontology_editor.db"

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("开始迁移数据库...")

# 检查旧表是否存在
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='ontology_models'")
table_exists = cursor.fetchone()

if table_exists:
    print("发现旧表，开始迁移...")
    # 1. 创建新表结构
    cursor.execute("""
    CREATE TABLE ontology_models_new (
        id VARCHAR(50) PRIMARY KEY,
        code VARCHAR(100) NOT NULL,
        name VARCHAR(200) NOT NULL,
        save_time DATETIME DEFAULT CURRENT_TIMESTAMP,
        status VARCHAR(20) DEFAULT 'DRAFT',
        description TEXT,
        metadata TEXT,
        created_date DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 2. 迁移现有数据
    cursor.execute("""
    INSERT INTO ontology_models_new (id, code, name, save_time, status, description, metadata, created_date)
    SELECT id, code, name, created_date, status, description, metadata, created_date
    FROM ontology_models
    """)

    # 3. 删除旧表
    cursor.execute("DROP TABLE ontology_models")

    # 4. 重命名新表
    cursor.execute("ALTER TABLE ontology_models_new RENAME TO ontology_models")
else:
    print("旧表不存在，直接创建新表...")
    cursor.execute("""
    CREATE TABLE ontology_models (
        id VARCHAR(50) PRIMARY KEY,
        code VARCHAR(100) NOT NULL,
        name VARCHAR(200) NOT NULL,
        save_time DATETIME DEFAULT CURRENT_TIMESTAMP,
        status VARCHAR(20) DEFAULT 'DRAFT',
        description TEXT,
        metadata TEXT,
        created_date DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)

conn.commit()
print("数据库迁移完成！")
print(f"迁移了 {cursor.rowcount} 条记录")

# 验证新表结构
cursor.execute("PRAGMA table_info(ontology_models)")
columns = cursor.fetchall()
print("\n新表结构：")
for col in columns:
    print(f"  {col[1]} {col[2]}")

conn.close()
