"""
Pydantic 数据校验模型
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = ""


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    current_stage: Optional[int] = None


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str
    status: str
    current_stage: int
    created_at: datetime
    updated_at: datetime


class AIConfigOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    mode: str = "default"
    base_url: str = "https://aiping.cn/api/v1"
    model: str = "Kimi-K2.5"
    temperature: float = 0.3


class AIConfigUpdate(BaseModel):
    mode: str = "default"
    base_url: str = "https://aiping.cn/api/v1"
    api_key: str = ""
    model: str = "Kimi-K2.5"
    temperature: float = 0.3
