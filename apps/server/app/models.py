"""
数据库模型定义
"""

from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, Integer, Float, JSON, UniqueConstraint, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.database import Base


class User(Base):
    """用户模型"""
    __tablename__ = "users"

    id = Column(String(36), primary_key=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    projects = relationship("Project", back_populates="owner")


class Project(Base):
    """项目模型"""
    __tablename__ = "projects"

    id = Column(String(36), primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, default="")
    status = Column(String(50), default="draft")  # draft, active, archived
    current_stage = Column(Integer, default=0)  # 0-7
    owner_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    owner = relationship("User", back_populates="projects")


class StageState(Base):
    """阶段状态模型"""
    __tablename__ = "stage_states"

    __table_args__ = (
        UniqueConstraint("project_id", "stage_number", name="uix_project_stage"),
    )

    id = Column(String(36), primary_key=True)
    project_id = Column(String(36), nullable=False, index=True)
    stage_number = Column(Integer, nullable=False)  # 1-7
    status = Column(String(50), default="pending")  # pending, processing, completed
    input_data = Column(JSON, default=dict)
    output_data = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AIConfig(Base):
    """AI 配置模型 - 和用户绑定"""
    __tablename__ = "ai_configs"

    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True, unique=True)
    provider = Column(String(50), default="custom")
    mode = Column(String(20), default="default")  # default | custom
    base_url = Column(String(512), default="https://aiping.cn/api/v1")
    api_key = Column(String(512), default="")
    model = Column(String(100), default="Kimi-K2.5")
    temperature = Column(Float, default=0.3)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    user = relationship("User")
