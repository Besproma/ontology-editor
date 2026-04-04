from sqlalchemy import Column, String, Text, Integer, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base

# =====================================================
# 2.3 模板层 (Template Layer)
# =====================================================

class EntityTemplate(Base):
    """实体模板表 (ontology_entities_template)"""
    __tablename__ = "ontology_entities_template"

    id = Column(String(50), primary_key=True)
    code = Column(String(100), nullable=False, unique=True)
    name_cn = Column(String(100), nullable=False)
    category_id = Column(String(50), nullable=False)
    parent_entity_id = Column(String(50))
    level = Column(Integer, default=1)
    description = Column(Text)
    source_table = Column(String(100))
    is_active = Column(Boolean, default=True)
    metadata_col = Column('metadata', JSON, default={})
    domain_id = Column(String(50))
    neo4j_label = Column(String(100))
    created_by = Column(String(100))
    created_date = Column(DateTime, default=func.now())
    last_updated_by = Column(String(100))
    last_updated_date = Column(DateTime, default=func.now(), onupdate=func.now())

class PropertyTemplate(Base):
    """属性模板表 (ontology_properties_template)"""
    __tablename__ = "ontology_properties_template"

    id = Column(String(50), primary_key=True)
    entity_id = Column(String(50), nullable=False)
    code = Column(String(100), nullable=False)
    name_cn = Column(String(100), nullable=False)
    data_type = Column(String(50), nullable=False)
    category_id = Column(String(50), nullable=False)
    business_subtype_id = Column(String(50))
    is_required = Column(Boolean, default=False)
    is_unique = Column(Boolean, default=False)
    is_indexed = Column(Boolean, default=False)
    is_key = Column(Boolean, default=False)
    default_value = Column(Text)
    enum_values = Column(JSON)
    validation_rules = Column(JSON)
    display_order = Column(Integer, default=0)
    display_in_card = Column(Boolean, default=True)
    source_table = Column(String(100))
    source_column = Column(String(100))
    metadata_col = Column('metadata', JSON, default={})
    is_active = Column(Boolean, default=True)
    created_by = Column(String(100))
    created_date = Column(DateTime, default=func.now())
    last_updated_by = Column(String(100))
    last_updated_date = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    tags = relationship("PropertyTag", back_populates="property", cascade="all, delete")

class RelationTypeTemplate(Base):
    """关系类型模板表 (ontology_relation_types_template)"""
    __tablename__ = "ontology_relation_types_template"

    code = Column(String(100), primary_key=True)
    name_cn = Column(String(100), nullable=False)
    category_id = Column(String(50), nullable=False)
    description = Column(Text)
    properties_schema = Column(JSON)
    is_directional = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    created_by = Column(String(100))
    created_date = Column(DateTime, default=func.now())
    last_updated_by = Column(String(100))
    last_updated_date = Column(DateTime, default=func.now(), onupdate=func.now())

class RelationTemplate(Base):
    """关系定义表 (ontology_relations_template)"""
    __tablename__ = "ontology_relations_template"

    id = Column(String(50), primary_key=True)
    code = Column(String(100), nullable=False, unique=True)
    name_cn = Column(String(100), nullable=False)
    relation_type_code = Column(String(100), nullable=False)
    source_entity_id = Column(String(50), nullable=False)
    target_entity_id = Column(String(50), nullable=False)
    cardinality = Column(String(20))
    description = Column(Text)
    is_directional = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    metadata_col = Column('metadata', JSON, default={})
    join_condition = Column(JSON)
    source_property_id = Column(String(50))
    target_property_id = Column(String(50))
    neo4j_relationship_type = Column(String(100))
    created_by = Column(String(100))
    created_date = Column(DateTime, default=func.now())
    last_updated_by = Column(String(100))
    last_updated_date = Column(DateTime, default=func.now(), onupdate=func.now())
