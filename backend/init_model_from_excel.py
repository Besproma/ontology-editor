"""从Excel初始化第一个模型（M001 - 采购合规检查模型）"""
import pandas as pd
import json
import uuid
from datetime import datetime
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.models.config_models import Model, NodeConfig, EdgeConfig

def clean_value(val):
    """清理数据值"""
    if pd.isna(val) or val == '':
        return None
    s = str(val).strip()
    if s.lower() in ['nan', 'none', '']:
        return None
    return s

def init_model_from_excel():
    excel_file = '../本体建模数据整理.xlsx'

    # 读取模型定义
    df_models = pd.read_excel(excel_file, sheet_name='15_模型定义', skiprows=2)
    # 读取节点配置
    df_nodes = pd.read_excel(excel_file, sheet_name='17_节点配置', skiprows=2)
    # 读取边配置
    df_edges = pd.read_excel(excel_file, sheet_name='19_边配置', skiprows=2)

    db = SessionLocal()

    try:
        # 只导入第一个有效模型 M001
        model_row = df_models[df_models['*id'] == 'M001'].iloc[0]

        model_id = clean_value(model_row['*id'])
        model_code = clean_value(model_row['*code'])
        model_name = clean_value(model_row['*name'])

        print(f"创建模型: {model_id} - {model_name}")

        # 创建模型记录
        db_model = Model(
            id=model_id,
            code=model_code,
            name=model_name,
            status='DRAFT',
            description=clean_value(model_row.get('description')),
            metadata_col=None
        )
        db.add(db_model)

        # 导入该模型的节点
        model_nodes = df_nodes[df_nodes['*model_id'] == model_id]
        node_count = 0
        for _, node_row in model_nodes.iterrows():
            node_id = clean_value(node_row['*id'])
            if not node_id or node_id.startswith('示例') or node_id.startswith('主键'):
                continue

            db_node = NodeConfig(
                id=node_id,
                model_id=model_id,
                entity_template_id=clean_value(node_row['*entity_template_id']),
                node_name=clean_value(node_row.get('*node_name')),
                display_name=clean_value(node_row.get('display_name')),
                style_config=None,
                metadata_col=None
            )
            db.add(db_node)
            node_count += 1
            print(f"  添加节点: {node_id} - {db_node.display_name}")

        # 导入该模型的边
        model_edges = df_edges[df_edges['*model_id'] == model_id]
        edge_count = 0
        for _, edge_row in model_edges.iterrows():
            edge_id = clean_value(edge_row['*id'])
            if not edge_id or edge_id.startswith('示例') or edge_id.startswith('主键'):
                continue

            db_edge = EdgeConfig(
                id=edge_id,
                model_id=model_id,
                relation_template_id=clean_value(edge_row['*relation_template_id']),
                source_node_config_id=clean_value(edge_row['*source_node_config_id']),
                target_node_config_id=clean_value(edge_row['*target_node_config_id']),
                edge_name=clean_value(edge_row.get('edge_name')),
                style_config=None,
                property_values=None,
                metadata_col=None
            )
            db.add(db_edge)
            edge_count += 1
            print(f"  添加边: {edge_id} - {db_edge.source_node_config_id} -> {db_edge.target_node_config_id}")

        db.commit()
        print(f"\n✅ 成功初始化模型 {model_name}")
        print(f"   节点数: {node_count}")
        print(f"   边数: {edge_count}")

    except Exception as e:
        db.rollback()
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == '__main__':
    init_model_from_excel()
