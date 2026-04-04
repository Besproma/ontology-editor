from sqlalchemy import Column, String, Text, Integer, Boolean, DateTime, ForeignKey, JSON, TIMESTAMP
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from app.db.database import Base

# =====================================================
# 2.2 元数据层 (Metadata Layer)
# =====================================================

class EntityCategory(Base):
    """实体分类表 (ontology_entity_categories)"""
    __tablename__ = "ontology_entity_categories"

    id = Column(String(50), primary_key=True)
    code = Column(String(50), nullable=False, unique=True)
    name_cn = Column(String(50), nullable=False)
    description = Column(Text)
    graph_role = Column(Text)
    color = Column(String(20))
    icon = Column(String(20))
    sort_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_by = Column(String(100))
    created_date = Column(DateTime, default=func.now())
    last_updated_by = Column(String(100))
    last_updated_date = Column(DateTime, default=func.now(), onupdate=func.now())

class PropertyCategory(Base):
    """属性分类表 (ontology_property_categories)"""
    __tablename__ = "ontology_property_categories"

    id = Column(String(50), primary_key=True)
    code = Column(String(50), nullable=False, unique=True)
    name_cn = Column(String(50), nullable=False)
    color = Column(String(20))
    sort_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_by = Column(String(100))
    created_date = Column(DateTime, default=func.now())
    last_updated_by = Column(String(100))
    last_updated_date = Column(DateTime, default=func.now(), onupdate=func.now())

class BusinessSubtype(Base):
    """业务属性子类表 (ontology_business_subtypes)"""
    __tablename__ = "ontology_business_subtypes"

    id = Column(String(50), primary_key=True)
    code = Column(String(50), nullable=False, unique=True)
    name_cn = Column(String(50), nullable=False)
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_by = Column(String(100))
    created_date = Column(DateTime, default=func.now())
    last_updated_by = Column(String(100))
    last_updated_date = Column(DateTime, default=func.now(), onupdate=func.now())

class BusinessTag(Base):
    """业务标签表 (ontology_business_tags)"""
    __tablename__ = "ontology_business_tags"

    id = Column(String(50), primary_key=True)
    code = Column(String(50), nullable=False, unique=True)
    name_cn = Column(String(50), nullable=False)
    color = Column(String(20))
    icon = Column(String(20))
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_by = Column(String(100))
    created_date = Column(DateTime, default=func.now())
    last_updated_by = Column(String(100))
    last_updated_date = Column(DateTime, default=func.now(), onupdate=func.now())

class PropertyTag(Base):
    """属性-标签关联表 (ontology_property_tags)"""
    __tablename__ = "ontology_property_tags"

    property_id = Column(String(50), ForeignKey("ontology_properties_template.id", ondelete="CASCADE"), primary_key=True)
    tag_id = Column(String(50), ForeignKey("ontology_business_tags.id"), primary_key=True)
    created_by = Column(String(100))
    created_date = Column(TIMESTAMP, default=datetime.utcnow)

    property = relationship("PropertyTemplate", back_populates="tags")
    tag = relationship("BusinessTag")

class Domain(Base):
    """业务域表 (ontology_domains)"""
    __tablename__ = "ontology_domains"

    id = Column(String(50), primary_key=True)
    code = Column(String(50), nullable=False, unique=True)
    name_cn = Column(String(50), nullable=False)
    description = Column(Text)
    sort_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_by = Column(String(100))
    created_date = Column(DateTime, default=func.now())
    last_updated_by = Column(String(100))
    last_updated_date = Column(DateTime, default=func.now(), onupdate=func.now())

class RelationCategory(Base):
    """关系分类表 (ontology_relation_categories)"""
    __tablename__ = "ontology_relation_categories"

    id = Column(String(50), primary_key=True)
    code = Column(String(50), nullable=False, unique=True)
    name_cn = Column(String(50), nullable=False)
    description = Column(Text)
    sort_order = Column(Integer, default=0)
    created_by = Column(String(100))
    created_date = Column(DateTime, default=func.now())
    last_updated_by = Column(String(100))
    last_updated_date = Column(DateTime, default=func.now(), onupdate=func.now())
