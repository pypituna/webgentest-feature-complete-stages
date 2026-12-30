"""
AI Provider 抽象层和具体实现
支持 OpenAI、Claude、自定义兼容 API
"""

import base64
from abc import ABC, abstractmethod
from typing import AsyncGenerator, Optional

from openai import AsyncOpenAI

from app.config import get_settings


class LLMProvider(ABC):
    """LLM Provider 抽象基类"""

    def __init__(self, base_url: str, api_key: str, model: str, temperature: float = 0.3):
        self.base_url = base_url
        self.api_key = api_key
        self.model = model
        self.temperature = temperature

    @abstractmethod
    async def chat(
        self,
        messages: list[dict],
        stream: bool = False,
        max_tokens: Optional[int] = None,
    ) -> str | AsyncGenerator[str, None]:
        """发起对话请求"""
        pass

    @abstractmethod
    async def analyze_image(
        self,
        image_base64: str,
        prompt: str,
        max_tokens: Optional[int] = 2048,
    ) -> str:
        """多模态图片分析"""
        pass


class OpenAICompatibleProvider(LLMProvider):
    """兼容 OpenAI API 格式的 Provider（包含 aiping.cn、Claude 等）"""

    def __init__(self, base_url: str, api_key: str, model: str, temperature: float = 0.3):
        super().__init__(base_url, api_key, model, temperature)
        # 避免 openai SDK 读取系统代理变量传入旧版 httpx 参数导致崩溃
        import httpx
        http_client = httpx.AsyncClient(timeout=300.0)  # 5分钟超时，适合长内容生成
        self.client = AsyncOpenAI(base_url=base_url, api_key=api_key, http_client=http_client)

    async def chat(
        self,
        messages: list[dict],
        stream: bool = False,
        max_tokens: Optional[int] = None,
    ) -> str | AsyncGenerator[str, None]:
        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "stream": stream,
        }
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens

        if stream:
            response = await self.client.chat.completions.create(**kwargs)

            async def _stream():
                async for chunk in response:
                    content = chunk.choices[0].delta.content
                    if content:
                        yield content

            return _stream()
        else:
            response = await self.client.chat.completions.create(**kwargs)
            return response.choices[0].message.content

    async def analyze_image(
        self,
        image_base64: str,
        prompt: str,
        max_tokens: Optional[int] = 2048,
    ) -> str:
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{image_base64}"
                        },
                    },
                ],
            }
        ]
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content


def get_provider(
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    temperature: Optional[float] = None,
) -> LLMProvider:
    """根据配置获取 Provider 实例"""
    settings = get_settings()
    return OpenAICompatibleProvider(
        base_url=base_url or settings.AI_BASE_URL,
        api_key=api_key or settings.AI_API_KEY,
        model=model or settings.AI_MODEL,
        temperature=temperature if temperature is not None else settings.AI_TEMPERATURE,
    )
