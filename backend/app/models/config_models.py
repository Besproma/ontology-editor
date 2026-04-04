from sqlalchemy import Column, String, Text, Integer, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from app.db.database import Base

class Model(Base):
    """模型历史保存记录表 (ontology_models)"""
    __tablename__ = "ontology_models"

    id = Column(String(50), primary_key=True)
    code = Column(String(100), nullable=False)
    name = Column(String(200), nullable=False)
    save_time = Column(DateTime, default=func.now(), nullable=False)  # 保存时间
    status = Column(String(20), nullable=False, default="DRAFT")
    description = Column(Text)  # 可选的保存说明
    metadata_col = Column('metadata', JSON, default={})
    created_date = Column(DateTime, default=func.now())

class NodeConfig(Base):
    """节点配置表 (ontology_nodes_config)"""
    __tablename__ = "ontology_nodes_config"

    id = Column(String(50), primary_key=True)
    model_id = Column(String(50), nullable=False)
    entity_template_id = Column(String(50))
    node_name = Column(String(200))
    display_name = Column(String(200))
    style_config = Column(JSON)
    metadata_col = Column('metadata', JSON, default={})
    created_by = Column(String(100))
    created_date = Column(DateTime, default=func.now())
    last_updated_by = Column(String(100))
    last_updated_date = Column(DateTime, default=func.now(), onupdate=func.now())

class EdgeConfig(Base):
    """边配置表 (ontology_edges_config)"""
    __tablename__ = "ontology_edges_config"

    id = Column(String(50), primary_key=True)
    model_id = Column(String(50), nullable=False)
    relation_template_id = Column(String(50))
    source_node_config_id = Column(String(50), nullable=False)
    target_node_config_id = Column(String(50), nullable=False)
    edge_name = Column(String(200))
    style_config = Column(JSON)
    property_values = Column(JSON)
    metadata_col = Column('metadata', JSON, default={})
    created_by = Column(String(100))
    created_date = Column(DateTime, default=func.now())
    last_updated_by = Column(String(100))
    last_updated_date = Column(DateTime, default=func.now(), onupdate=func.now())
