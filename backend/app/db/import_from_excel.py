"""
从 Excel 文件导入本体建模数据到数据库
使用方法: python -m app.db.import_from_excel
"""
import pandas as pd
from sqlalchemy.orm import Session
from app.db.database import SessionLocal, engine
from app.models.metadata_models import (
    EntityCategory, PropertyCategory, BusinessSubtype,
    BusinessTag, Domain, RelationCategory
)
from app.models.template_models import (
    EntityTemplate, PropertyTemplate, PropertyTag,
    RelationTypeTemplate, RelationTemplate
)
from app.models.config_models import Model, NodeConfig, EdgeConfig
from sqlalchemy import text

EXCEL_FILE = '../本体建模数据整理.xlsx'

def clear_all_tables(db: Session):
    """清空所有表数据"""
    print("🗑️  清空数据库所有表...")

    tables_in_order = [
        'ontology_edges_config',
        'ontology_nodes_config',
        'ontology_models',
        'ontology_property_tags',
        'ontology_relations_template',
        'ontology_properties_template',
        'ontology_entities_template',
        'ontology_relation_types_template',
        'ontology_relation_categories',
        'ontology_domains',
        'ontology_business_tags',
        'ontology_business_subtypes',
        'ontology_property_categories',
        'ontology_entity_categories',
    ]

    for table in tables_in_order:
        try:
            db.execute(text(f"DELETE FROM {table}"))
            print(f"  ✓ 清空表: {table}")
        except Exception as e:
            print(f"  ⚠ 跳过表 {table}: {e}")

    db.commit()
    print("✅ 数据库清空完成\n")

def read_sheet_with_mapping(file_path: str, sheet_name: str) -> pd.DataFrame:
    """
    读取 Excel 表格并处理列名
    跳过前3行（标题、字段说明、类型说明），然后跳过示例行
    """
    df = pd.read_excel(file_path, sheet_name=sheet_name, skiprows=3)

    # 跳过示例行（第一行包含"示例:"）
    if len(df) > 0 and any('示例:' in str(val) for val in df.iloc[0].values):
        df = df.iloc[1:]

    df = df.dropna(how='all').reset_index(drop=True)

    # 过滤掉备注行（第一列包含"📌"或"备注"）
    if len(df) > 0:
        first_col = df.iloc[:, 0].astype(str)
        df = df[~first_col.str.contains('📌|备注', na=False, regex=True)]
        df = df.reset_index(drop=True)

    return df

def safe_str(val):
    """安全转换为字符串"""
    if pd.isna(val):
        return None
    return str(val).strip()

def safe_int(val, default=0):
    """安全转换为整数"""
    if pd.isna(val):
        return default
    try:
        return int(val)
    except:
        return default

def safe_bool(val, default=True):
    """安全转换为布尔值"""
    if pd.isna(val):
        return default
    if isinstance(val, bool):
        return val
    val_str = str(val).lower().strip()
    return val_str in ['true', '1', 'yes', 'y', '是', 'true']

def import_entity_categories(db: Session, file_path: str):
    """导入实体分类 (04_实体分类)"""
    print("📦 导入实体分类 (04_实体分类)...")
    df = read_sheet_with_mapping(file_path, '04_实体分类')

    count = 0
    for idx, row in df.iterrows():
        cols = list(row.values)
        if pd.isna(cols[0]):  # id为空则跳过
            continue

        try:
            category = EntityCategory(
                id=safe_str(cols[0]),
                code=safe_str(cols[1]),
                name_cn=safe_str(cols[2]),
                description=safe_str(cols[3]),
                graph_role=safe_str(cols[4]),
                color=safe_str(cols[5]),
                icon=safe_str(cols[6]),
                sort_order=safe_int(cols[7]),
                is_active=safe_bool(cols[8])
            )
            db.add(category)
            db.flush()  # 立即写入，便于调试
            count += 1
        except Exception as e:
            print(f"  ⚠ 第 {idx} 行导入失败: {e}")
            print(f"    数据: {cols[:3]}")
            raise

    db.commit()
    print(f"  ✓ 导入 {count} 条实体分类\n")

def import_property_categories(db: Session, file_path: str):
    """导入属性分类 (05_属性分类)"""
    print("📦 导入属性分类 (05_属性分类)...")
    df = read_sheet_with_mapping(file_path, '05_属性分类')

    count = 0
    for _, row in df.iterrows():
        cols = list(row.values)
        if pd.isna(cols[0]):
            continue

        category = PropertyCategory(
            id=safe_str(cols[0]),
            code=safe_str(cols[1]),
            name_cn=safe_str(cols[2]),
            color=safe_str(cols[3]),
            sort_order=safe_int(cols[4]),
            is_active=safe_bool(cols[5])
        )
        db.add(category)
        count += 1

    db.commit()
    print(f"  ✓ 导入 {count} 条属性分类\n")

def import_business_subtypes(db: Session, file_path: str):
    """导入业务属性子类 (06_业务属性子类)"""
    print("📦 导入业务属性子类 (06_业务属性子类)...")
    df = read_sheet_with_mapping(file_path, '06_业务属性子类')

    count = 0
    for _, row in df.iterrows():
        cols = list(row.values)
        if pd.isna(cols[0]):
            continue

        subtype = BusinessSubtype(
            id=safe_str(cols[0]),
            code=safe_str(cols[1]),
            name_cn=safe_str(cols[2]),
            description=safe_str(cols[3]),
            is_active=safe_bool(cols[4])
        )
        db.add(subtype)
        count += 1

    db.commit()
    print(f"  ✓ 导入 {count} 条业务属性子类\n")

def import_business_tags(db: Session, file_path: str):
    """导入业务标签 (07_业务标签)"""
    print("📦 导入业务标签 (07_业务标签)...")
    df = read_sheet_with_mapping(file_path, '07_业务标签')

    count = 0
    for _, row in df.iterrows():
        cols = list(row.values)
        if pd.isna(cols[0]):
            continue

        tag = BusinessTag(
            id=safe_str(cols[0]),
            code=safe_str(cols[1]),
            name_cn=safe_str(cols[2]),
            color=safe_str(cols[3]),
            icon=safe_str(cols[4]),
            description=safe_str(cols[5]),
            is_active=safe_bool(cols[6])
        )
        db.add(tag)
        count += 1

    db.commit()
    print(f"  ✓ 导入 {count} 条业务标签\n")

def import_domains(db: Session, file_path: str):
    """导入业务域 (08_业务域)"""
    print("📦 导入业务域 (08_业务域)...")
    df = read_sheet_with_mapping(file_path, '08_业务域')

    count = 0
    for _, row in df.iterrows():
        cols = list(row.values)
        if pd.isna(cols[0]):
            continue

        domain = Domain(
            id=safe_str(cols[0]),
            code=safe_str(cols[1]),
            name_cn=safe_str(cols[2]),
            description=safe_str(cols[3]),
            sort_order=safe_int(cols[4]),
            is_active=safe_bool(cols[5])
        )
        db.add(domain)
        count += 1

    db.commit()
    print(f"  ✓ 导入 {count} 条业务域\n")

def import_relation_categories(db: Session, file_path: str):
    """导入关系分类 (09_关系分类)"""
    print("📦 导入关系分类 (09_关系分类)...")
    df = read_sheet_with_mapping(file_path, '09_关系分类')

    count = 0
    for _, row in df.iterrows():
        cols = list(row.values)
        if pd.isna(cols[0]):
            continue

        category = RelationCategory(
            id=safe_str(cols[0]),
            code=safe_str(cols[1]),
            name_cn=safe_str(cols[2]),
            description=safe_str(cols[3]),
            sort_order=safe_int(cols[4])
        )
        db.add(category)
        count += 1

    db.commit()
    print(f"  ✓ 导入 {count} 条关系分类\n")

def import_entity_templates(db: Session, file_path: str):
    """导入实体模板 (10_实体模板)"""
    print("📦 导入实体模板 (10_实体模板)...")
    df = read_sheet_with_mapping(file_path, '10_实体模板')

    count = 0
    for _, row in df.iterrows():
        cols = list(row.values)
        if pd.isna(cols[0]):
            continue

        template = EntityTemplate(
            id=safe_str(cols[0]),
            code=safe_str(cols[1]),
            name_cn=safe_str(cols[2]),
            category_id=safe_str(cols[3]),
            domain_id=safe_str(cols[4]),
            parent_entity_id=safe_str(cols[5]),
            level=safe_int(cols[6], 1),
            neo4j_label=safe_str(cols[7]),
            source_table=safe_str(cols[8]),
            description=safe_str(cols[9]),
            is_active=safe_bool(cols[10])
        )
        db.add(template)
        count += 1

    db.commit()
    print(f"  ✓ 导入 {count} 条实体模板\n")

def import_relation_type_templates(db: Session, file_path: str):
    """导入关系类型模板 (13_关系类型模板)"""
    print("📦 导入关系类型模板 (13_关系类型模板)...")
    df = read_sheet_with_mapping(file_path, '13_关系类型模板')

    count = 0
    for _, row in df.iterrows():
        cols = list(row.values)
        if pd.isna(cols[0]):
            continue

        template = RelationTypeTemplate(
            code=safe_str(cols[0]),
            name_cn=safe_str(cols[1]),
            category_id=safe_str(cols[2]),
            description=safe_str(cols[3]),
            is_directional=safe_bool(cols[4]),
            is_active=safe_bool(cols[5])
        )
        db.add(template)
        count += 1

    db.commit()
    print(f"  ✓ 导入 {count} 条关系类型模板\n")

def import_relation_templates(db: Session, file_path: str):
    """导入关系定义 (14_关系定义)"""
    print("📦 导入关系定义 (14_关系定义)...")
    df = read_sheet_with_mapping(file_path, '14_关系定义')

    count = 0
    for _, row in df.iterrows():
        cols = list(row.values)
        if pd.isna(cols[0]):
            continue

        template = RelationTemplate(
            id=safe_str(cols[0]),
            code=safe_str(cols[1]),
            name_cn=safe_str(cols[2]),
            relation_type_code=safe_str(cols[3]),
            source_entity_id=safe_str(cols[4]),
            target_entity_id=safe_str(cols[5]),
            cardinality=safe_str(cols[6]),
            description=safe_str(cols[7]),
            is_directional=safe_bool(cols[8]),
            neo4j_relationship_type=safe_str(cols[9]),
            is_active=safe_bool(cols[10])
        )
        db.add(template)
        count += 1

    db.commit()
    print(f"  ✓ 导入 {count} 条关系定义\n")

def import_models(db: Session, file_path: str):
    """导入模型定义 (15_模型定义)"""
    print("📦 导入模型定义 (15_模型定义)...")
    df = read_sheet_with_mapping(file_path, '15_模型定义')

    count = 0
    for _, row in df.iterrows():
        cols = list(row.values)
        if pd.isna(cols[0]):
            continue

        model = Model(
            id=safe_str(cols[0]),
            code=safe_str(cols[1]),
            name=safe_str(cols[2]),
            version=safe_str(cols[3]),
            status=safe_str(cols[4]) or 'DRAFT',
            environment=safe_str(cols[5]) or 'DEVELOPMENT',
            description=safe_str(cols[7])
        )
        db.add(model)
        count += 1

    db.commit()
    print(f"  ✓ 导入 {count} 条模型定义\n")

def import_node_configs(db: Session, file_path: str):
    """导入节点配置 (17_节点配置)"""
    print("📦 导入节点配置 (17_节点配置)...")
    df = read_sheet_with_mapping(file_path, '17_节点配置')

    count = 0
    for _, row in df.iterrows():
        cols = list(row.values)
        if pd.isna(cols[0]):
            continue

        node = NodeConfig(
            id=safe_str(cols[0]),
            model_id=safe_str(cols[1]),
            entity_template_id=safe_str(cols[2]),
            node_name=safe_str(cols[3]),
            display_name=safe_str(cols[4]) or safe_str(cols[3])
        )
        db.add(node)
        count += 1

    db.commit()
    print(f"  ✓ 导入 {count} 条节点配置\n")

def import_edge_configs(db: Session, file_path: str):
    """导入边配置 (19_边配置)"""
    print("📦 导入边配置 (19_边配置)...")
    df = read_sheet_with_mapping(file_path, '19_边配置')

    count = 0
    for _, row in df.iterrows():
        cols = list(row.values)
        if pd.isna(cols[0]):
            continue

        edge = EdgeConfig(
            id=safe_str(cols[0]),
            model_id=safe_str(cols[1]),
            relation_template_id=safe_str(cols[2]),
            source_node_config_id=safe_str(cols[3]),
            target_node_config_id=safe_str(cols[4]),
            edge_name=safe_str(cols[5])
        )
        db.add(edge)
        count += 1

    db.commit()
    print(f"  ✓ 导入 {count} 条边配置\n")

def main():
    """主函数"""
    print("=" * 60)
    print("🚀 开始导入本体建模数据")
    print("=" * 60)
    print()

    db = SessionLocal()

    try:
        # 1. 清空所有表
        clear_all_tables(db)

        # 2. 按依赖顺序导入数据
        import_entity_categories(db, EXCEL_FILE)
        import_property_categories(db, EXCEL_FILE)
        import_business_subtypes(db, EXCEL_FILE)
        import_business_tags(db, EXCEL_FILE)
        import_domains(db, EXCEL_FILE)
        import_relation_categories(db, EXCEL_FILE)
        import_entity_templates(db, EXCEL_FILE)
        import_relation_type_templates(db, EXCEL_FILE)
        import_relation_templates(db, EXCEL_FILE)
        import_models(db, EXCEL_FILE)
        import_node_configs(db, EXCEL_FILE)
        import_edge_configs(db, EXCEL_FILE)

        print("=" * 60)
        print("✅ 数据导入完成！")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ 导入失败: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    main()
