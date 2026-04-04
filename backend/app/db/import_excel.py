import pandas as pd
import json
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from app.db.database import SessionLocal, engine
from sqlalchemy import text
from app.models.metadata_models import EntityCategory, Domain
from app.models.template_models import EntityTemplate, PropertyTemplate
from app.db.init_db import init_db

def import_data():
    # Use absolute path for DB engine matching the app 
    import app.db.database as db_module
    db_module.DATABASE_URL = "sqlite:////Users/iui/Desktop/dev/pro_agent_claude/backend/ontology_editor.db"
    
    # Must re-create engine explicitly here to bind the exact path
    from sqlalchemy import create_engine
    engine = create_engine(db_module.DATABASE_URL, connect_args={"check_same_thread": False})
    
    from sqlalchemy.orm import sessionmaker
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    db = SessionLocal()
    excel_path = '/Users/iui/Desktop/dev/pro_agent_claude/本体建模数据整理.xlsx'
    
    print("Clearing database...")
    db.execute(text("DELETE FROM ontology_entities_template"))
    db.execute(text("DELETE FROM ontology_properties_template"))
    db.execute(text("DELETE FROM ontology_entity_categories"))
    db.execute(text("DELETE FROM ontology_domains"))
    db.commit()

    print("Importing 04_实体分类...")
    df = pd.read_excel(excel_path, sheet_name='04_实体分类', header=None)
    for _, row in df.iterrows():
        try:
            id_val = str(row.iloc[0]).strip()
        except:
            continue
        if pd.isna(row.iloc[0]) or not id_val or id_val.startswith("示例:") or id_val.startswith("主键") or id_val == "nan" or id_val.startswith("*id") or id_val.startswith("⚠") or id_val.startswith("【") or id_val.startswith("📌"): 
            continue
        
        cat = EntityCategory(
            id=id_val,
            code=str(row.iloc[1]),
            name_cn=str(row.iloc[2]),
            description=str(row.iloc[3]) if not pd.isna(row.iloc[3]) else None,
            graph_role=str(row.iloc[4]) if not pd.isna(row.iloc[4]) else None,
            color=str(row.iloc[5]) if not pd.isna(row.iloc[5]) else None,
            icon=str(row.iloc[6]) if not pd.isna(row.iloc[6]) else None,
            sort_order=int(row.iloc[7]) if not pd.isna(row.iloc[7]) else 0
        )
        db.add(cat)
    
    print("Importing 08_业务域...")
    df = pd.read_excel(excel_path, sheet_name='08_业务域', header=None)
    for _, row in df.iterrows():
        try:
            id_val = str(row.iloc[0]).strip()
        except:
            continue
        if pd.isna(row.iloc[0]) or not id_val or id_val.startswith("示例:") or id_val.startswith("主键") or id_val == "nan" or id_val.startswith("*id") or id_val.startswith("⚠") or id_val.startswith("【") or id_val.startswith("📌"): 
            continue
        
        domain = Domain(
            id=id_val,
            code=str(row.iloc[1]),
            name_cn=str(row.iloc[2]),
            description=str(row.iloc[3]) if not pd.isna(row.iloc[3]) else None,
            sort_order=int(row.iloc[4]) if not pd.isna(row.iloc[4]) else 0
        )
        db.add(domain)
        
    print("Importing 10_实体模板...")
    df = pd.read_excel(excel_path, sheet_name='10_实体模板', header=None)
    for _, row in df.iterrows():
        try:
            id_val = str(row.iloc[0]).strip()
        except:
            continue
        if pd.isna(row.iloc[0]) or not id_val or id_val.startswith("示例:") or id_val.startswith("主键") or id_val == "nan" or id_val.startswith("*id") or id_val.startswith("⚠") or id_val.startswith("【") or id_val.startswith("📌"): 
            continue
        
        cat_id = str(row.iloc[3])
        meta = {}
        if cat_id == 'CAT_ENT001': # 参与者
            meta = {'colorClass': 'bg-blue-100 border-blue-500 text-blue-900', 'visColor': {'background': '#dbeafe', 'border': '#3b82f6', 'highlight': {'background': '#bfdbfe', 'border': '#2563eb'}}}
        elif cat_id == 'CAT_ENT002' or cat_id == 'CAT_ENT003': # 文档 / 交易文档
            meta = {'colorClass': 'bg-emerald-100 border-emerald-500 text-emerald-900', 'visColor': {'background': '#d1fae5', 'border': '#10b981', 'highlight': {'background': '#a7f3d0', 'border': '#059669'}}}
        elif cat_id == 'CAT_ENT004': # 事件
            meta = {'colorClass': 'bg-purple-100 border-purple-500 text-purple-900', 'visColor': {'background': '#f3e8ff', 'border': '#a855f7', 'highlight': {'background': '#e9d5ff', 'border': '#9333ea'}}}
        elif cat_id == 'CAT_ENT005': # 概念
            meta = {'colorClass': 'bg-amber-100 border-amber-500 text-amber-900', 'visColor': {'background': '#fef3c7', 'border': '#f59e0b', 'highlight': {'background': '#fde68a', 'border': '#d97706'}}}
            
        lvl = 1
        try:
            if not pd.isna(row.iloc[6]):
                lvl = int(row.iloc[6])
        except:
            pass

        tpl = EntityTemplate(
            id=id_val,
            code=str(row.iloc[1]),
            name_cn=str(row.iloc[2]),
            category_id=cat_id,
            domain_id=str(row.iloc[4]) if not pd.isna(row.iloc[4]) else None,
            parent_entity_id=str(row.iloc[5]) if not pd.isna(row.iloc[5]) else None,
            level=lvl,
            neo4j_label=str(row.iloc[7]) if not pd.isna(row.iloc[7]) else None,
            source_table=str(row.iloc[8]) if not pd.isna(row.iloc[8]) else None,
            description=str(row.iloc[9]) if not pd.isna(row.iloc[9]) else None,
            metadata_col=meta
        )
        db.add(tpl)

    print("Importing 11_属性模板...")
    df = pd.read_excel(excel_path, sheet_name='11_属性模板', header=None)
    for _, row in df.iterrows():
        try:
            id_val = str(row.iloc[0]).strip()
        except:
            continue
        if pd.isna(row.iloc[0]) or not id_val or id_val.startswith("示例:") or id_val.startswith("主键") or id_val == "nan" or id_val.startswith("*id") or id_val.startswith("⚠") or id_val.startswith("【") or id_val.startswith("📌"): 
            continue
        
        meta = {}
        if not pd.isna(row.iloc[10]): # description is at index 10 in sheet 11
            meta['description'] = str(row.iloc[10])
            
        prop = PropertyTemplate(
            id=id_val,
            entity_id=str(row.iloc[1]),
            code=str(row.iloc[2]),
            name_cn=str(row.iloc[3]),
            data_type=str(row.iloc[4]),
            category_id=str(row.iloc[5]),
            is_required=str(row.iloc[7]).lower() == 'true',
            is_unique=str(row.iloc[8]).lower() == 'true',
            is_key=str(row.iloc[9]).lower() == 'true',
            source_table=str(row.iloc[14]) if len(row) > 14 and not pd.isna(row.iloc[14]) else None,
            source_column=str(row.iloc[15]) if len(row) > 15 and not pd.isna(row.iloc[15]) else None,
            metadata_col=meta
        )
        db.add(prop)
        
    db.commit()
    db.close()
    print("Done!")

if __name__ == "__main__":
    import_data()
