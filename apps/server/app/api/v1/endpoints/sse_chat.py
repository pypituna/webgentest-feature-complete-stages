"""
SSE 流式聊天端点 - Stage 1-7 统一支持

POST /api/v1/sse/chat?project_id={id}&stage={1-7}
Body: { "message": "...", "image_base64": "..." }

返回 EventSourceResponse，逐 token 推送 AI 回复。
"""

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_provider import get_provider
from app.database import get_db
from app.models import Project, StageState

# 复用 stages.py 中的已有 prompt 和 helper
from app.api.v1.endpoints.stages import (
    CHAT_SYSTEM_PROMPT,
    _get_or_create_stage,
    _build_project_context,
    _get_provider_for_user,
)
from app.dependencies import get_current_user_required

router = APIRouter()


class SSEChatRequest(BaseModel):
    message: str
    image_base64: Optional[str] = None


# Stage 专属 system prompt（复用/精简自 stages.py）
STAGE_SYSTEM_PROMPTS = {
    1: CHAT_SYSTEM_PROMPT,
    2: (
        "你是一位资深的全栈架构师。用户正在进行技术栈选型，"
        "请专注于**网站开发**相关的技术栈讨论（如前端框架、全栈方案、静态/动态网站、部署方式等）。"
        "如果用户提出与网站开发无直接关系的问题，请温和地引导他回到技术栈讨论主题。"
    ),
    3: "你是一位页面结构设计师。请根据用户需求，帮助设计网站的页面结构和导航方案。",
    4: "你是一位前端组件专家。请帮助用户设计页面组件和布局方案。",
    5: "你是一位 UI/UX 设计师。请帮助用户选择样式、配色和视觉方案。",
    6: "你是一位前端交互设计师。请帮助用户设计页面交互逻辑和动画效果。",
    7: (
        "你是一位资深的前端开发专家和 DevOps 工程师。用户正在进行网站开发、构建或部署。"
        "请专注于**网站开发、构建、预览和部署**相关的讨论（如代码结构、页面组件、样式调整、Nuxt/Vue/React、Vercel部署等）。"
        "如果用户提出与网站开发无关的问题，请温和地引导他回到主题。"
        "如果用户提出了具体的修改需求，简要说明修改思路即可（1-2句话）。"
        "注意：你只是一个顾问，不要声称已经修改了代码。"
    ),
}


def _get_stage_prompt(stage: int) -> str:
    """获取 Stage 的 system prompt，Stage 3+ 额外注入项目上下文"""
    base = STAGE_SYSTEM_PROMPTS.get(stage, f"你是 Stage {stage} 的前端专家。")
    return base


async def _load_chat_history(db: AsyncSession, project_id: str, stage: int) -> list:
    """加载指定 Stage 的聊天历史"""
    stage_state = await _get_or_create_stage(db, project_id, stage)

    if stage == 1:
        # Stage 1 使用 input_data["chat_history"]
        return dict(stage_state.input_data or {}).get("chat_history", [])
    else:
        # Stage 2-7 使用 output_data["messages"]
        output = dict(stage_state.output_data or {})
        return output.get("messages", [])


async def _save_chat_history(
    db: AsyncSession, project_id: str, stage: int, messages: list, reply: str,
) -> None:
    """保存聊天历史到数据库"""
    stage_state = await _get_or_create_stage(db, project_id, stage)

    if stage == 1:
        # Stage 1: chat_history 存在 input_data 中
        output = dict(stage_state.input_data or {})
        output["chat_history"] = messages
        stage_state.input_data = output
    else:
        # Stage 2-7
        output = dict(stage_state.output_data or {})
        output["messages"] = messages
        stage_state.output_data = output

    # Stage 状态只在生成操作时更新，聊天不应改变状态
    # 仅当原状态为 pending 时，标记为 in_progress（表示已开始使用）
    if stage_state.status == "pending":
        stage_state.status = "in_progress"

    try:
        await db.commit()
        print(f"[SSE_SAVE] Commit successful for Stage {stage}")
    except Exception as e:
        print(f"[SSE_SAVE] Commit FAILED for Stage {stage}: {e}")
        await db.rollback()
        raise


@router.post("/chat")
async def sse_chat(
    project_id: str = Query(...),
    stage: int = Query(..., ge=1, le=7),
    request: SSEChatRequest = ...,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user_required),
):
    """SSE 流式聊天 — 逐 token 推送 AI 回复"""

    # 验证项目存在
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # 加载聊天历史
    chat_history = await _load_chat_history(db, project_id, stage)

    # 构建 system prompt
    system_prompt = _get_stage_prompt(stage)

    # Stage 3+ 注入项目上下文
    if stage >= 3:
        project_context = await _build_project_context(db, project_id)
        system_prompt = f"{system_prompt}\n\n当前项目上下文：\n{project_context}"

    # 使用用户自定义配置（而非系统默认）
    provider = await _get_provider_for_user(db, current_user.id)

    # 处理图片：先分析为文本描述，兼容所有模型
    image_description = None
    if request.image_base64 and stage == 1:
        try:
            image_description = await provider.analyze_image(
                request.image_base64,
                "请描述这张图片中的页面结构、模块布局和主要元素，用中文简洁描述。",
            )
        except Exception:
            image_description = "[图片分析失败]"

    # 构建消息列表
    ai_messages = [{"role": "system", "content": system_prompt}]
    ai_messages.extend(chat_history)

    # 添加用户消息（带图片描述）
    user_content = request.message
    if image_description:
        user_content += f"\n\n[图片内容：{image_description}]"
    ai_messages.append({"role": "user", "content": user_content})

    async def event_generator():
        full_reply = ""
        saved = False
        # 在函数开始就创建副本，避免闭包变量重赋值问题
        local_history = list(chat_history)
        try:
            stream = await provider.chat(messages=ai_messages, stream=True, max_tokens=4096)
            async for token in stream:
                full_reply += token
                yield {"event": "token", "data": json.dumps({"content": token})}

            # 构建完整的聊天历史
            local_history.append({"role": "user", "content": user_content})
            local_history.append({"role": "assistant", "content": full_reply})

            # 尝试保存（失败不影响 UI 流程）
            if full_reply.strip():
                try:
                    await _save_chat_history(db, project_id, stage, local_history, full_reply)
                    saved = True
                except Exception as save_err:
                    print(f"[SSE] Save failed for Stage {stage}: {save_err}")
                    await db.rollback()

            yield {
                "event": "done",
                "data": json.dumps({
                    "reply": full_reply,
                    "messages": local_history,
                }, ensure_ascii=False),
            }
        except Exception as e:
            yield {
                "event": "error",
                "data": json.dumps({"detail": str(e)}),
            }

    return EventSourceResponse(event_generator())
