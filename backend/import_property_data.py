"""
从Excel导入属性分类、业务标签和属性标签关联数据
"""
import pandas as pd
from sqlalchemy import create_engine, text
from datetime import datetime

DATABASE_URL = "sqlite:///./ontology_editor.db"
engine = create_engine(DATABASE_URL)

def import_data():
    # 读取Excel文件
    excel_file = '../本体建模数据整理.xlsx'

    with engine.connect() as conn:
        # 1. 导入属性分类
        print("导入属性分类...")
        df_prop_cat = pd.read_excel(excel_file, sheet_name='05_属性分类')

        # 清空现有数据
        conn.execute(text("DELETE FROM ontology_property_categories"))

        # 从第4行开始读取（跳过表头说明）
        for idx, row in df_prop_cat.iloc[4:].iterrows():
            if pd.isna(row.iloc[0]):  # 如果id为空，跳过
                continue

            category_id = str(row.iloc[0]).strip()
            code = str(row.iloc[1]).strip()
            name_cn = str(row.iloc[2]).strip()
            color = str(row.iloc[3]).strip() if not pd.isna(row.iloc[3]) else None
            sort_order = int(row.iloc[4]) if not pd.isna(row.iloc[4]) else 0
            is_active = bool(row.iloc[5]) if not pd.isna(row.iloc[5]) else True

            conn.execute(text("""
                INSERT INTO ontology_property_categories
                (id, code, name_cn, color, sort_order, is_active, created_date, last_updated_date)
                VALUES (:id, :code, :name_cn, :color, :sort_order, :is_active, :created_date, :last_updated_date)
            """), {
                "id": category_id,
                "code": code,
                "name_cn": name_cn,
                "color": color,
                "sort_order": sort_order,
                "is_active": is_active,
                "created_date": datetime.now(),
                "last_updated_date": datetime.now()
            })

        print(f"✅ 导入了 {len(df_prop_cat) - 4} 条属性分类")

        # 2. 导入业务标签
        print("导入业务标签...")
        df_tags = pd.read_excel(excel_file, sheet_name='07_业务标签')

        # 清空现有数据
        conn.execute(text("DELETE FROM ontology_business_tags"))

        # 从第4行开始读取
        for idx, row in df_tags.iloc[4:].iterrows():
            if pd.isna(row.iloc[0]):  # 如果id为空，跳过
                continue

            tag_id = str(row.iloc[0]).strip()
            code = str(row.iloc[1]).strip()
            name_cn = str(row.iloc[2]).strip()
            color = str(row.iloc[3]).strip() if not pd.isna(row.iloc[3]) else None
            icon = str(row.iloc[4]).strip() if not pd.isna(row.iloc[4]) else None
            description = str(row.iloc[5]).strip() if not pd.isna(row.iloc[5]) else None
            is_active = bool(row.iloc[6]) if not pd.isna(row.iloc[6]) else True

            conn.execute(text("""
                INSERT INTO ontology_business_tags
                (id, code, name_cn, color, icon, description, is_active, created_date, last_updated_date)
                VALUES (:id, :code, :name_cn, :color, :icon, :description, :is_active, :created_date, :last_updated_date)
            """), {
                "id": tag_id,
                "code": code,
                "name_cn": name_cn,
                "color": color,
                "icon": icon,
                "description": description,
                "is_active": is_active,
                "created_date": datetime.now(),
                "last_updated_date": datetime.now()
            })

        print(f"✅ 导入了 {len(df_tags) - 4} 条业务标签")

        # 3. 导入属性标签关联
        print("导入属性标签关联...")
        df_prop_tags = pd.read_excel(excel_file, sheet_name='12_属性标签关联')

        # 清空现有数据
        conn.execute(text("DELETE FROM ontology_property_tags"))

        # 从第4行开始读取
        count = 0
        for idx, row in df_prop_tags.iloc[4:].iterrows():
            if pd.isna(row.iloc[0]) or pd.isna(row.iloc[1]):  # 如果任一字段为空，跳过
                continue

            property_id = str(row.iloc[0]).strip()
            tag_id = str(row.iloc[1]).strip()

            conn.execute(text("""
                INSERT INTO ontology_property_tags
                (property_id, tag_id, created_date)
                VALUES (:property_id, :tag_id, :created_date)
            """), {
                "property_id": property_id,
                "tag_id": tag_id,
                "created_date": datetime.now()
            })
            count += 1

        print(f"✅ 导入了 {count} 条属性标签关联")

        conn.commit()
        print("\n✅ 所有数据导入完成！")

if __name__ == "__main__":
    import_data()
