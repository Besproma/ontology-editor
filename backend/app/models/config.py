from datetime import datetime
from sqlalchemy import Column, String, Text, Boolean, JSON, TIMESTAMP, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship

from app.db.base_class import Base

class Model(Base):
    __tablename__ = "ontology_models"

    id = Column(String(50), primary_key=True)
    code = Column(String(100), nullable=False, unique=True, index=True)
    name = Column(String(200), nullable=False)
    version = Column(String(50), nullable=False)
    status = Column(String(20), default='DRAFT', index=True)
    published_time = Column(TIMESTAMP)
    environment = Column(String(20), default='DEVELOPMENT')
    domain_ids = Column(JSON) # JSON array of domain IDs. If you want proper FK, you need an association table, but JSON matches schema.
    description = Column(Text)
    metadata_json = Column("metadata", JSON, default={})
    created_by = Column(String(100))
    created_date = Column(TIMESTAMP, default=datetime.utcnow)
    last_updated_by = Column(String(100))
    last_updated_date = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    model_processes = relationship("ModelProcess", back_populates="model", cascade="all, delete")
    nodes = relationship("NodeConfig", back_populates="model", cascade="all, delete")
    edges = relationship("EdgeConfig", back_populates="model", cascade="all, delete")
    versions = relationship("ModelVersion", back_populates="model", cascade="all, delete")

class ModelProcess(Base):
    __tablename__ = "ontology_model_processes"

    id = Column(String(50), primary_key=True)
    model_id = Column(String(50), ForeignKey("ontology_models.id", ondelete="CASCADE"), nullable=False, index=True)
    process_id = Column(String(50), ForeignKey("ontology_business_processes.id"), nullable=False, index=True)
    relation_type = Column(String(20), nullable=False) # COVERS/EXTENDS/REFERENCES/SUPPORTS
    covered_stages = Column(JSON)
    description = Column(Text)
    metadata_json = Column("metadata", JSON, default={})
    created_by = Column(String(100))
    created_date = Column(TIMESTAMP, default=datetime.utcnow)
    last_updated_by = Column(String(100))
    last_updated_date = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (UniqueConstraint('model_id', 'process_id', name='uk_model_process'),)

    model = relationship("Model", back_populates="model_processes")
    process = relationship("BusinessProcess", back_populates="model_processes")

class NodeConfig(Base):
    __tablename__ = "ontology_nodes_config"

    id = Column(String(50), primary_key=True)
    model_id = Column(String(50), ForeignKey("ontology_models.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_template_id = Column(String(50), ForeignKey("ontology_entities_template.id"), nullable=False, index=True)
    node_name = Column(String(200), nullable=False)
    display_name = Column(String(200))
    style_config = Column(JSON, default={})
    metadata_json = Column("metadata", JSON, default={})
    created_by = Column(String(100))
    created_date = Column(TIMESTAMP, default=datetime.utcnow)
    last_updated_by = Column(String(100))
    last_updated_date = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (UniqueConstraint('model_id', 'node_name', name='uk_model_node_name'),)

    model = relationship("Model", back_populates="nodes")
    entity_template = relationship("EntityTemplate")
    properties = relationship("NodePropertyConfig", back_populates="node", cascade="all, delete")

class NodePropertyConfig(Base):
    __tablename__ = "ontology_node_properties_config"

    id = Column(String(50), primary_key=True)
    node_config_id = Column(String(50), ForeignKey("ontology_nodes_config.id", ondelete="CASCADE"), nullable=False, index=True)
    property_template_id = Column(String(50), ForeignKey("ontology_properties_template.id"), nullable=False)
    property_value = Column(Text)
    is_custom = Column(Boolean, default=False)
    created_by = Column(String(100))
    created_date = Column(TIMESTAMP, default=datetime.utcnow)
    last_updated_by = Column(String(100))
    last_updated_date = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (UniqueConstraint('node_config_id', 'property_template_id', name='uk_node_property'),)

    node = relationship("NodeConfig", back_populates="properties")
    property_template = relationship("PropertyTemplate")

class EdgeConfig(Base):
    __tablename__ = "ontology_edges_config"

    id = Column(String(50), primary_key=True)
    model_id = Column(String(50), ForeignKey("ontology_models.id", ondelete="CASCADE"), nullable=False, index=True)
    relation_template_id = Column(String(50), ForeignKey("ontology_relations_template.id"), nullable=False)
    source_node_config_id = Column(String(50), ForeignKey("ontology_nodes_config.id", ondelete="CASCADE"), nullable=False, index=True)
    target_node_config_id = Column(String(50), ForeignKey("ontology_nodes_config.id", ondelete="CASCADE"), nullable=False, index=True)
    edge_name = Column(String(200))
    style_config = Column(JSON, default={})
    property_values = Column(JSON, default={})
    metadata_json = Column("metadata", JSON, default={})
    created_by = Column(String(100))
    created_date = Column(TIMESTAMP, default=datetime.utcnow)
    last_updated_by = Column(String(100))
    last_updated_date = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (UniqueConstraint('model_id', 'source_node_config_id', 'target_node_config_id', 'relation_template_id', name='uk_model_edge'),)

    model = relationship("Model", back_populates="edges")
    relation_template = relationship("RelationTemplate")
    source_node = relationship("NodeConfig", foreign_keys=[source_node_config_id])
    target_node = relationship("NodeConfig", foreign_keys=[target_node_config_id])

class ModelVersion(Base):
    __tablename__ = "ontology_model_versions"

    id = Column(String(50), primary_key=True)
    model_id = Column(String(50), ForeignKey("ontology_models.id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(String(50), nullable=False)
    snapshot = Column(JSON, nullable=False)
    change_log = Column(Text)
    created_by = Column(String(100))
    created_date = Column(TIMESTAMP, default=datetime.utcnow)

    model = relationship("Model", back_populates="versions")
