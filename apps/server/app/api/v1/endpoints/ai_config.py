"""
AI 配置 API - 每个用户一条配置记录
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user_required
from app.models import AIConfig, User
from app.schemas import AIConfigOut, AIConfigUpdate
from app.ai_provider import get_provider
from app.config import get_settings

router = APIRouter()


@router.get("/", response_model=AIConfigOut)
async def get_ai_config(
    current_user: User = Depends(get_current_user_required),
    db: AsyncSession = Depends(get_db),
):
    """获取当前用户的 AI 配置"""
    result = await db.execute(select(AIConfig).where(AIConfig.user_id == current_user.id))
    config = result.scalar_one_or_none()
    if not config:
        # 首次访问，返回默认值
        return AIConfigOut()
    return config


@router.put("/", response_model=AIConfigOut)
async def save_ai_config(
    config: AIConfigUpdate,
    current_user: User = Depends(get_current_user_required),
    db: AsyncSession = Depends(get_db),
):
    """保存用户的 AI 配置"""
    settings = get_settings()
    result = await db.execute(select(AIConfig).where(AIConfig.user_id == current_user.id))
    existing = result.scalar_one_or_none()

    if existing:
        existing.mode = config.mode
        existing.base_url = config.base_url
        # 如果 api_key 为空，使用系统默认 Key（aiping 内置）
        existing.api_key = config.api_key if config.api_key else settings.AI_API_KEY
        existing.model = config.model
        existing.temperature = config.temperature
    else:
        existing = AIConfig(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            mode=config.mode,
            base_url=config.base_url,
            api_key=config.api_key if config.api_key else settings.AI_API_KEY,
            model=config.model,
            temperature=config.temperature,
        )
        db.add(existing)

    await db.commit()
    await db.refresh(existing)
    return existing

@router.post("/test")
async def test_ai_connection(
    config: AIConfigUpdate,
    current_user: User = Depends(get_current_user_required),
):
    """测试 AI 连接"""
    try:
        # 如果 mode 是 default，使用系统默认配置
        if config.mode == "default":
            provider = get_provider()
        else:
            # 使用用户提供的配置
            provider = get_provider(
                base_url=config.base_url,
                api_key=config.api_key,
                model=config.model,
            )
        
        # 尝试调用 API
        await provider.chat(
            messages=[{"role": "user", "content": "Hello, please reply with OK."}],
            stream=False,
            max_tokens=10,
        )
        return {"success": True, "message": "连接成功"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"连接失败: {str(e)}")
