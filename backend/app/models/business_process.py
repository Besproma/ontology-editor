from datetime import datetime
from sqlalchemy import Column, String, Text, Boolean, Integer, JSON, TIMESTAMP, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship

from app.db.base_class import Base

class BusinessProcess(Base):
    __tablename__ = "ontology_business_processes"

    id = Column(String(50), primary_key=True)
    code = Column(String(100), nullable=False, unique=True, index=True)
    name_cn = Column(String(100), nullable=False)
    name_en = Column(String(100))
    description = Column(Text)
    status = Column(String(20), default='ACTIVE', index=True)
    start_event = Column(String(200))
    end_event = Column(String(200))
    expected_duration = Column(String(50))
    owner_role = Column(String(100))
    owner_dept = Column(String(100))
    metadata_json = Column("metadata", JSON, default={})
    sort_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_by = Column(String(100))
    created_date = Column(TIMESTAMP, default=datetime.utcnow)
    last_updated_by = Column(String(100))
    last_updated_date = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    stages = relationship("ProcessStage", back_populates="process", cascade="all, delete")
    domains = relationship("ProcessDomain", back_populates="process", cascade="all, delete")
    model_processes = relationship("ModelProcess", back_populates="process")

class ProcessStage(Base):
    __tablename__ = "ontology_process_stages"

    id = Column(String(50), primary_key=True)
    process_id = Column(String(50), ForeignKey("ontology_business_processes.id", ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(100), nullable=False)
    name_cn = Column(String(100), nullable=False)
    name_en = Column(String(100))
    stage_order = Column(Integer, nullable=False)
    description = Column(Text)
    stage_type = Column(String(50), default='OPERATION')
    expected_output = Column(Text)
    output_entity = Column(String(100))
    min_duration = Column(String(50))
    max_duration = Column(String(50))
    sla_hours = Column(Integer)
    metadata_json = Column("metadata", JSON, default={})
    created_by = Column(String(100))
    created_date = Column(TIMESTAMP, default=datetime.utcnow)
    last_updated_by = Column(String(100))
    last_updated_date = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (UniqueConstraint('process_id', 'stage_order', name='uk_process_stage'),)

    process = relationship("BusinessProcess", back_populates="stages")
    domains = relationship("ProcessDomain", back_populates="stage")

class ProcessDomain(Base):
    __tablename__ = "ontology_process_domains"

    id = Column(String(50), primary_key=True)
    process_id = Column(String(50), ForeignKey("ontology_business_processes.id", ondelete="CASCADE"), nullable=False, index=True)
    domain_id = Column(String(50), ForeignKey("ontology_domains.id"), nullable=False, index=True)
    role_in_process = Column(String(100))
    stage_id = Column(String(50), ForeignKey("ontology_process_stages.id"))
    created_by = Column(String(100))
    created_date = Column(TIMESTAMP, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint('process_id', 'domain_id', name='uk_process_domain'),)

    process = relationship("BusinessProcess", back_populates="domains")
    domain = relationship("Domain")
    stage = relationship("ProcessStage", back_populates="domains")
