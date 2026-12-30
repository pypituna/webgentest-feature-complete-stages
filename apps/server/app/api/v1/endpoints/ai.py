"""
AI 测试和配置 API
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.ai_provider import get_provider
from app.config import get_settings

router = APIRouter()


class ChatRequest(BaseModel):
    messages: list[dict]
    stream: bool = False
    max_tokens: int | None = None


class ChatResponse(BaseModel):
    content: str
    model: str


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """测试 AI 对话"""
    settings = get_settings()
    provider = get_provider()
    try:
        content = await provider.chat(
            messages=request.messages,
            stream=request.stream,
            max_tokens=request.max_tokens,
        )
        if request.stream:
            content = "".join([chunk async for chunk in content])
        return ChatResponse(content=content, model=settings.AI_MODEL)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI request failed: {str(e)}")


@router.get("/config")
async def get_ai_config():
    """获取当前 AI 配置（脱敏）"""
    settings = get_settings()
    return {
        "base_url": settings.AI_BASE_URL,
        "model": settings.AI_MODEL,
        "temperature": settings.AI_TEMPERATURE,
    }
