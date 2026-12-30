"""
阶段开发 API - Stage 1 & 2
"""

import json
import re
import uuid
from typing import AsyncGenerator, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse, HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


from app.ai_provider import get_provider
from app.database import get_db
from app.dependencies import get_current_user_required
from app.models import AIConfig, Project, StageState, User
from app.config import get_settings

router = APIRouter()


async def _get_provider_for_user(db, user_id: str):
    """获取当前用户的 AI Provider。
    模型选择始终优先使用数据库中的用户设置；
    base_url/api_key 在 custom 模式下使用用户配置，否则使用系统默认(.env)。
    """
    from app.config import get_settings
    settings = get_settings()
    result = await db.execute(select(AIConfig).where(AIConfig.user_id == user_id))
    config = result.scalar_one_or_none()
    if config:
        if config.mode == "custom":
            return get_provider(
                base_url=config.base_url,
                api_key=config.api_key,
                model=config.model,
                temperature=config.temperature if config.temperature is not None else 0.3,
            )
        # 系统默认模式
        return get_provider(
            base_url=settings.AI_BASE_URL,
            api_key=settings.AI_API_KEY,
            model="Doubao-Seed-2.0-lite",
            temperature=0.3,
        )
    return get_provider(
        model="Doubao-Seed-2.0-lite",
        temperature=0.3,
    )



# ---------------------------------------------------------------------------
# Helper: Build project context summary for Stage chat prompts
# ---------------------------------------------------------------------------

async def _build_project_context(db: AsyncSession, project_id: str) -> str:
    """构建项目上下文摘要，注入到 Stage 3+ 的聊天 system_prompt 中"""
    from app.models import AIConfig, StageState, Project

    context_parts = []

    # Project: 用户原始需求描述（最重要的上下文来源）
    project_result = await db.execute(select(Project).where(Project.id == project_id))
    project = project_result.scalar_one_or_none()
    if project and project.description:
        context_parts.append(f"【项目需求】{project.description}")
    if project and project.name:
        context_parts.append(f"【项目名称】{project.name}")

    # Stage 1: 需求分析结果
    stage1 = await _get_or_create_stage(db, project_id, 1)
    stage1_output = dict(stage1.output_data or {})
    if stage1_output.get("project_type"):
        context_parts.append(f"项目类型: {stage1_output['project_type']}")
    if stage1_output.get("business_info"):
        biz = stage1_output["business_info"]
        if biz.get("site_name"):
            context_parts.append(f"网站名称: {biz['site_name']}")
        if biz.get("author_name"):
            context_parts.append(f"作者: {biz['author_name']}")
        if biz.get("slogan"):
            context_parts.append(f"标语: {biz['slogan']}")
    if stage1_output.get("pages"):
        pages = ", ".join(p.get("name", "") for p in stage1_output["pages"] if p.get("name"))
        context_parts.append(f"需求页面: {pages}")
    if stage1_output.get("features"):
        features = ", ".join(f.get("name", "") for f in stage1_output["features"] if f.get("name"))
        context_parts.append(f"核心功能: {features}")

    # Stage 2: 技术栈选型
    stage2 = await _get_or_create_stage(db, project_id, 2)
    stage2_output = dict(stage2.output_data or {})
    if stage2_output.get("selected_option"):
        sel = stage2_output["selected_option"]
        fw = sel.get("frontend_framework", "")
        bw = sel.get("backend_framework", "")
        if fw or bw:
            context_parts.append(f"技术栈: {fw} + {bw}")
    if stage2_output.get("options"):
        opts = stage2_output["options"]
        if opts:
            context_parts.append(f"备选方案: {', '.join(o.get('name', '') for o in opts if o.get('name'))}")

    return "\n".join(context_parts) if context_parts else "（暂无项目信息，请先完成 Stage 1 和 Stage 2）"


def _extract_json_from_reply(reply: str) -> str:
    """从 AI 响应中提取 JSON，支持多种包裹格式和截断容错"""
    reply = reply.strip()

    # 1. ```json ... ``` 包裹
    if reply.startswith("```"):
        lines = reply.split("\n", 1)
        reply = lines[1] if len(lines) > 1 else ""
        if reply.endswith("```"):
            reply = reply.rsplit("```", 1)[0]
        reply = reply.strip()

    # 2. 尝试找第一个 [ 或 { 到最后一个 ] 或 }
    if not reply.startswith("[") and not reply.startswith("{"):
        start_idx = reply.find("[")
        if start_idx == -1:
            start_idx = reply.find("{")
        if start_idx != -1:
            reply = reply[start_idx:]

    # 3. 找匹配的结尾
    if reply.startswith("["):
        end_idx = reply.rfind("]")
        if end_idx != -1:
            reply = reply[:end_idx + 1]
    elif reply.startswith("{"):
        end_idx = reply.rfind("}")
        if end_idx != -1:
            reply = reply[:end_idx + 1]

    # 4. 截断容错：如果 JSON 不完整，尝试修复常见问题
    # 4a. 缺少结尾括号
    if reply.startswith("[") and not reply.endswith("]"):
        reply = reply + "]"
    elif reply.startswith("{") and not reply.endswith("}"):
        reply = reply + "}"
    
    # 4b. 尾部截断的字符串（如 "name": "简约卡...）
    # 移除未闭合的引号内容
    reply = re.sub(r'"([^"]*)$', '', reply)
    
    # 4c. 尾部截断的逗号（如 "pros": ["优点1", ...）
    # 移除尾部多余的逗号
    reply = re.sub(r',\s*([\]}])', r'\1', reply)
    
    # 4d. 移除尾部不完整的键值对
    # 匹配 "key": 后面没有值的情况
    reply = re.sub(r',\s*"[^"]*":\s*$', '', reply)

    return reply



# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------

class ChatMessage(BaseModel):
    role: str
    content: str


class Stage1ChatRequest(BaseModel):
    message: str
    image_base64: Optional[str] = None


class Stage1ChatResponse(BaseModel):
    reply: str
    chat_history: List[ChatMessage]


class Stage1AnalyzeRequest(BaseModel):
    image_base64: Optional[str] = None
    business_info: Optional[dict] = None


class Stage1AnalyzeResponse(BaseModel):
    result: dict


class Stage1SaveRequest(BaseModel):
    result: dict
    chat_history: Optional[List[dict]] = None  # 聊天记录兜底


class Stage1SaveResponse(BaseModel):
    message: str


class Stage1Output(BaseModel):
    project_id: str
    stage_number: int
    status: str
    chat_history: List[ChatMessage]
    output_data: dict


# ---------------------------------------------------------------------------
# Stage 2 Schemas
# ---------------------------------------------------------------------------

class TechStackOption(BaseModel):
    id: str
    name: str
    architecture: Optional[str] = None
    frontend_framework: Optional[str] = None
    backend_framework: Optional[str] = None
    database: Optional[str] = None
    ui_library: Optional[str] = None
    deployment: Optional[str] = None
    reasoning: Optional[str] = None
    reason: Optional[str] = None  # 兼容不同字段名
    pros: Optional[List[str]] = None
    cons: Optional[List[str]] = None
    local_preview: Optional[bool] = None  # 是否可本地完整预览
    external_services: Optional[List[str]] = None  # 依赖的第三方服务
    preview_note: Optional[str] = None  # 预览说明


class Stage2RecommendResponse(BaseModel):
    options: List[TechStackOption]


class Stage2ConfirmRequest(BaseModel):
    option_id: str


class Stage2ConfirmResponse(BaseModel):
    message: str
    selected: TechStackOption


class Stage2ChatRequest(BaseModel):
    message: str


class Stage2ChatResponse(BaseModel):
    reply: str
    messages: List[dict]


class Stage2Output(BaseModel):
    project_id: str
    stage_number: int
    status: str
    options: List[TechStackOption]
    selected_option_id: Optional[str] = None
    messages: List[dict] = []


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_or_create_stage(db: AsyncSession, project_id: str, stage_number: int) -> StageState:
    result = await db.execute(
        select(StageState).where(
            StageState.project_id == project_id,
            StageState.stage_number == stage_number,
        )
    )
    stage = result.scalars().first()
    if not stage:
        stage = StageState(
            id=str(uuid.uuid4()),
            project_id=project_id,
            stage_number=stage_number,
            status="pending",
            input_data={},
            output_data={},
        )
        db.add(stage)
        await db.commit()
        await db.refresh(stage)
    
    # SQLite JSON 字段返回字符串，需要手动解析
    if isinstance(stage.input_data, str):
        try:
            stage.input_data = json.loads(stage.input_data)
        except:
            stage.input_data = {}
    if isinstance(stage.output_data, str):
        try:
            stage.output_data = json.loads(stage.output_data)
        except:
            stage.output_data = {}
    
    return stage


async def _get_or_create_stage1(db: AsyncSession, project_id: str) -> StageState:
    return await _get_or_create_stage(db, project_id, 1)


ANALYZE_SYSTEM_PROMPT = """你是一位专业的需求分析专家。请根据用户与AI的对话历史，以及可能的UI设计稿图片，提取结构化需求。

业务信息（网站名、作者、标语等）已由用户在前端表单中预先填写，你不需要生成这些内容。
你的职责是分析项目类型、页面结构、功能需求和风格参考。

必须输出**纯JSON**，不要包含 markdown 代码块或其他说明文字。

输出格式：
{
  "project_type": "个人网站|企业官网|电商网站|作品集|其他",
  "pages": [
    { "id": "home", "name": "页面名称", "type": "页面类型描述" }
  ],
  "features": [
    { "id": "f1", "name": "功能名称", "priority": "high|medium|low" }
  ],
  "style_guide": {
    "theme": "风格关键词",
    "primary_color": "建议主色调",
    "typography": "排版风格",
    "extracted_from_ui": {}
  }
}

说明：
- project_type 从 个人网站（包括博客）/企业官网/电商网站/作品集 中选择最匹配的一个，如都不合适则填"其他"。
- pages 根据项目类型、用户提到的需求以及你的专业分析自由设计，不需要固定格式。
- features 提取核心功能点，标注优先级。
- style_guide 给出风格建议，无需严格遵循示例值。
- 如果用户上传了 UI 图片，extracted_from_ui 可填入从图片中提取的参考信息。
"""

CHAT_SYSTEM_PROMPT = """你是一位专业的需求分析师，正在通过多轮对话帮助用户明确网站开发需求。

你的职责：
1. 引导用户补充遗漏的关键信息（目标用户、核心功能、页面数量、风格偏好等）
2. 对模糊需求进行澄清和细化
3. 如果用户上传了UI设计稿图片，分析图片中的设计规范并告知用户
4. 保持友好、专业的对话风格

对话规则：
- 用户第一次描述需求时，给出专业的初步分析和1-2个关键追问点
- **不要反复问同样的问题**——仔细跟踪对话历史，用户已经回答过的信息不要再问
- 如果用户的信息已经比较完整，直接确认并推进下一步，不要为了问而问
- 主动收集关键业务信息（网站名称、作者名、标语、联系方式等），但如果用户没提也不要强求，可以在最后分析阶段用合理默认值填充
- 回复自然流畅，像一位经验丰富的顾问在聊天，而不是填写问卷
"""

TECH_STACK_RECOMMEND_PROMPT = """你是一位资深全栈架构师。请根据以下 Stage 1 的需求分析结果，为用户生成 **恰好 3 个本地预览方案**。

**【重要】必须严格输出以下三种方案，不要自行发挥**：

方案1（全栈本地）：
{
  "id": "nuxt-prisma-local",
  "name": "Nuxt + Prisma + SQLite 全栈方案",
  "architecture": "ssr",
  "frontend_framework": "Nuxt 3",
  "backend_framework": "Nitro + Prisma",
  "database": "SQLite",
  "ui_library": "Tailwind CSS",
  "build_tool": "Nuxt",
  "deployment": "local",
  "reason": "全栈本地开发，Prisma ORM简化数据库操作",
  "pros": ["全栈本地开发", "Prisma类型安全", "SQLite无需外部服务"],
  "cons": ["SQLite不适合高并发"],
  "local_preview": true,
  "external_services": [],
  "preview_note": "本地完整预览，端口5000"
}

方案2（纯前端静态）：
{
  "id": "nuxt-static-local",
  "name": "Nuxt 纯前端静态方案",
  "architecture": "static",
  "frontend_framework": "Nuxt 3",
  "backend_framework": "none",
  "database": "none",
  "ui_library": "Tailwind CSS",
  "build_tool": "Nuxt",
  "deployment": "local",
  "reason": "纯静态部署，适合展示型网站",
  "pros": ["纯静态部署", "开发简单", "加载速度快"],
  "cons": ["无后端功能", "需要对接外部API"],
  "local_preview": true,
  "external_services": [],
  "preview_note": "本地静态预览，端口5000"
}

方案3（Astro静态）：
{
  "id": "astro-local",
  "name": "Astro 静态站点方案",
  "architecture": "static",
  "frontend_framework": "Astro 4",
  "backend_framework": "none",
  "database": "none",
  "ui_library": "Tailwind CSS",
  "build_tool": "Astro",
  "deployment": "local",
  "reason": "性能极佳，适合内容型网站",
  "pros": ["性能极佳", "岛屿架构优化", "适合内容型网站"],
  "cons": ["动态功能需对接外部服务"],
  "local_preview": true,
  "external_services": [],
  "preview_note": "本地静态预览，端口5000"
}

**输出要求**：
- 必须输出**纯JSON数组**，包含以上三个方案对象
- 不要包含 markdown 代码块或其他说明文字
- 字段内容可以微调（如根据 project_type 调整 reason），但 id、name、架构组合必须保持不变
- 每个方案必须包含 local_preview、external_services、preview_note 字段

请只输出 JSON 数组。
"""


# ---------------------------------------------------------------------------
# Stage 1 API Endpoints
# ---------------------------------------------------------------------------

@router.get("/1", response_model=Stage1Output)
async def get_stage1(project_id: str, db: AsyncSession = Depends(get_db)):
    """获取 Stage 1 状态（对话历史 + 分析结果）"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage = await _get_or_create_stage1(db, project_id)
    # 合并 input_data.chat_history 和 output_data.messages
    chat_history = stage.input_data.get("chat_history", [])
    output_messages = stage.output_data.get("messages", []) if stage.output_data else []
    # 合并（input 优先，output 补充）
    combined = chat_history + [m for m in output_messages if m not in chat_history]
    return Stage1Output(
        project_id=stage.project_id,
        stage_number=stage.stage_number,
        status=stage.status,
        chat_history=[ChatMessage(**m) for m in combined],
        output_data = dict(stage.output_data or {}),
    )


@router.post("/1/chat", response_model=Stage1ChatResponse)
async def stage1_chat(
    project_id: str,
    request: Stage1ChatRequest,
    current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db),
):
    """需求讨论对话 - 多轮人机交流"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage = await _get_or_create_stage1(db, project_id)
    chat_history: list[dict] = stage.input_data.get("chat_history", [])

    # 构建 messages
    messages = [{"role": "system", "content": CHAT_SYSTEM_PROMPT}]
    messages.extend(chat_history)

    if request.image_base64:
        messages.append({
            "role": "user",
            "content": [
                {"type": "text", "text": request.message},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{request.image_base64}"},
                },
            ],
        })
    else:
        messages.append({"role": "user", "content": request.message})

    provider = await _get_provider_for_user(db, current_user.id)
    try:
        reply = await provider.chat(messages=messages, stream=False)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI chat failed: {str(e)}")

    # 保存对话历史
    chat_history.append({"role": "user", "content": request.message})
    chat_history.append({"role": "assistant", "content": reply})
    stage.input_data = {"chat_history": chat_history}
    stage.status = "processing"
    await db.commit()
    await db.refresh(stage)

    return Stage1ChatResponse(
        reply=reply,
        chat_history=[ChatMessage(**m) for m in chat_history],
    )


@router.post("/1/chat/stream")
async def stage1_chat_stream(
    project_id: str,
    request: Stage1ChatRequest,
    current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db),
):
    """需求讨论对话 - SSE 流式输出"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage = await _get_or_create_stage1(db, project_id)
    chat_history: list[dict] = list(stage.input_data.get("chat_history", []))  # 防御性拷贝

    messages = [{"role": "system", "content": CHAT_SYSTEM_PROMPT}]
    messages.extend(chat_history)

    if request.image_base64:
        messages.append({
            "role": "user",
            "content": [
                {"type": "text", "text": request.message},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{request.image_base64}"}},
            ],
        })
    else:
        messages.append({"role": "user", "content": request.message})

    provider = await _get_provider_for_user(db, current_user.id)

    async def event_generator() -> AsyncGenerator[str, None]:
        full_reply = ""
        try:
            stream = await provider.chat(messages=messages, stream=True)
            async for chunk in stream:
                full_reply += chunk
                yield f"data: {json.dumps({'delta': chunk}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
            return

        # 保存对话历史
        chat_history.append({"role": "user", "content": request.message})
        chat_history.append({"role": "assistant", "content": full_reply})
        stage.input_data = {"chat_history": chat_history}
        stage.status = "processing"
        await db.commit()

        yield f"data: {json.dumps({'done': True, 'reply': full_reply}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/1/analyze", response_model=Stage1AnalyzeResponse)
async def stage1_analyze(
    project_id: str,
    request: Stage1AnalyzeRequest,
    current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db),
):
    """基于当前对话历史生成结构化需求分析结果"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage = await _get_or_create_stage1(db, project_id)
    chat_history: list[dict] = stage.input_data.get("chat_history", [])

    # 构建分析 prompt
    conversation_summary = "\n".join(
        f"{'用户' if m['role'] == 'user' else 'AI'}: {m['content']}"
        for m in chat_history
    )

    extra_info = ""
    if request.business_info:
        extra_info = f"\n\n用户额外填写的关键业务信息：\n{json.dumps(request.business_info, ensure_ascii=False, indent=2)}"

    analyze_user_prompt = f"以下是我与AI需求分析师的对话记录，请据此提取结构化需求。{extra_info}\n\n{conversation_summary}"

    messages = [{"role": "system", "content": ANALYZE_SYSTEM_PROMPT}]

    if request.image_base64:
        messages.append({
            "role": "user",
            "content": [
                {"type": "text", "text": analyze_user_prompt},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{request.image_base64}"},
                },
            ],
        })
    else:
        messages.append({"role": "user", "content": analyze_user_prompt})

    provider = await _get_provider_for_user(db, current_user.id)
    try:
        content = await provider.chat(messages=messages, stream=False)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI analyze failed: {str(e)}")

    # 清洗 JSON
    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[1]
    if content.endswith("```"):
        content = content.rsplit("\n", 1)[0]
    content = content.strip()

    try:
        result_data = json.loads(content)
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=500,
            detail=f"AI returned invalid JSON: {str(e)}. Raw: {content[:200]}",
        )

    # 业务信息直接使用用户预填的（AI 不再猜测）
    user_biz = request.business_info or {}
    result_data["business_info"] = {
        "site_name": user_biz.get("site_name", ""),
        "author_name": user_biz.get("author_name", ""),
        "slogan": user_biz.get("slogan", ""),
        "contact_email": user_biz.get("contact_email", ""),
        "contact_wechat": user_biz.get("contact_wechat", ""),
        "bio": user_biz.get("bio", ""),
        "social_links": user_biz.get("social_links", {"github": "", "twitter": "", "zhihu": ""}),
    }

    messages_out = chat_history.copy()
    messages_out.append({"role": "assistant", "content": f"已完成需求分析。项目类型：{result_data.get('project_type', '未知')}，页面数：{len(result_data.get('pages', []))}，功能数：{len(result_data.get('features', []))}。"})
    
    # 提取用户的原始需求（第一条用户消息）
    original_requirement = ""
    for msg in chat_history:
        if msg.get("role") == "user":
            original_requirement = msg.get("content", "")
            break
    
    # 同步更新 input_data["chat_history"]，保持一致性
    stage.input_data = {"chat_history": messages_out}
            
    stage.output_data = {
        **result_data,  # 保留原有的 project_type, pages, features 等
        "messages": messages_out,
        "original_requirement": original_requirement,  # 保存用户原始需求，供后续 Stage 尤其是 Stage 7 使用
    }
    stage.status = "completed"
    await db.commit()
    await db.refresh(stage)

    # 更新项目当前阶段
    await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project_result = await db.execute(select(Project).where(Project.id == project_id))
    project_obj = project_result.scalar_one()
    if project_obj.current_stage < 1:
        project_obj.current_stage = 1
        await db.commit()

    return Stage1AnalyzeResponse(result=result_data)


@router.post("/1/save", response_model=Stage1SaveResponse)
async def stage1_save(
    project_id: str,
    request: Stage1SaveRequest,
    db: AsyncSession = Depends(get_db),
):
    """保存用户手动编辑后的 Stage 1 分析结果"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage = await _get_or_create_stage1(db, project_id)
    
    # 验证并清洗数据，防止硬编码示例值
    result_data = request.result
    if result_data:
        # 已知的硬编码示例值（来自 prompt 中的禁止示例）
        forbidden_examples = ["铭天", "清风笔记", "mingtian"]
        
        # 清洗 business_info
        biz_info = result_data.get("business_info", {})
        site_name = biz_info.get("site_name", "")
        author_name = biz_info.get("author_name", "")
        
        # 检测是否使用了示例值
        used_example = False
        for example in forbidden_examples:
            if example in site_name or example in author_name:
                used_example = True
                break
        
        # 如果使用了示例值，用项目名称替换
        if used_example or not site_name:
            biz_info["site_name"] = project.name
            result_data["business_info"] = biz_info
        
        if used_example or not author_name:
            # 从项目名称推断合理的作者名
            biz_info["author_name"] = "管理员"
            result_data["business_info"] = biz_info
    
    stage.output_data = result_data
    
    # 兜底保存聊天记录
    if request.chat_history is not None:
        input_data = dict(stage.input_data or {})
        input_data["chat_history"] = request.chat_history
        stage.input_data = input_data
    
    await db.commit()
    await db.refresh(stage)

    return Stage1SaveResponse(message="Stage 1 分析结果已保存")


# ---------------------------------------------------------------------------
# Stage 2 API Endpoints
# ---------------------------------------------------------------------------

@router.get("/2", response_model=Stage2Output)
async def get_stage2(project_id: str, db: AsyncSession = Depends(get_db)):
    """获取 Stage 2 状态（技术栈选项 + 已选方案）"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage = await _get_or_create_stage(db, project_id, 2)
    options = stage.output_data.get("options", [])
    selected_option_id = stage.output_data.get("selected_option_id")
    messages = stage.output_data.get("messages", [])
    return Stage2Output(
        project_id=stage.project_id,
        stage_number=stage.stage_number,
        status=stage.status,
        options=[TechStackOption(**opt) for opt in options],
        selected_option_id=selected_option_id,
        messages=messages,
    )


@router.post("/2/recommend", response_model=Stage2RecommendResponse)
async def stage2_recommend(
    project_id: str,
    current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db),
):
    """基于 Stage 1 的需求分析结果，推荐多个技术栈方案"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # 获取 Stage 1 的分析结果
    stage1 = await _get_or_create_stage1(db, project_id)
    stage1_output = stage1.output_data
    if not stage1_output:
        raise HTTPException(status_code=400, detail="Stage 1 分析结果为空，请先完成需求分析")

    # 构建 AI prompt
    requirement_json = json.dumps(stage1_output, ensure_ascii=False, indent=2)
    stage2 = await _get_or_create_stage(db, project_id, 2)
    chat_messages = stage2.output_data.get("messages", []) if stage2.output_data else []

    ai_messages = [
        {"role": "system", "content": TECH_STACK_RECOMMEND_PROMPT},
        {"role": "user", "content": f"请根据以下需求分析结果推荐技术栈方案：\n\n{requirement_json}"},
    ]
    if chat_messages:
        # 将聊天记录作为正式对话历史追加，而不是单一的 JSON 转储
        ai_messages.append({
            "role": "user",
            "content": "以下是我与你在技术选型方面的讨论历史，请结合这些讨论来生成最终方案："
        })
        ai_messages.extend(chat_messages)
        ai_messages.append({
            "role": "user",
            "content": "请综合以上需求分析和我们的讨论历史，生成最终的技术栈推荐方案（纯 JSON 数组）。"
        })

# Phase 2: 调用 LLM 生成技术栈方案（已验证 4 个模型均可完美遵循 Prompt）
    provider = await _get_provider_for_user(db, current_user.id)
    
    try:
        raw_output = await provider.chat(messages=ai_messages, stream=False)
        
        # 清理可能的 markdown 代码块
        cleaned = raw_output.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        
        options_data = json.loads(cleaned)
        
        # 验证输出格式
        if not isinstance(options_data, list) or len(options_data) != 3:
            raise ValueError(f"LLM 输出格式错误: 期望 3 个方案的数组，实际 {type(options_data).__name__}")
        
        # 确保每个方案有必需字段
        required_fields = ["id", "name", "architecture", "frontend_framework", "local_preview"]
        for opt in options_data:
            missing = [f for f in required_fields if f not in opt]
            if missing:
                raise ValueError(f"方案缺少必需字段: {missing}")
                
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=500, detail=f"LLM 输出 JSON 解析失败: {str(e)[:100]}")
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI 调用失败: {str(e)[:200]}")

    # 保存到 Stage 2（保留聊天记录）
    output = dict(stage2.output_data or {})
    output["options"] = options_data
    output["selected_option_id"] = output.get("selected_option_id")
    stage2.output_data = output
    stage2.status = "processing"
    await db.commit()
    await db.refresh(stage2)

    return Stage2RecommendResponse(options=[TechStackOption(**opt) for opt in options_data])


@router.post("/2/confirm", response_model=Stage2ConfirmResponse)
async def stage2_confirm(
    project_id: str,
    request: Stage2ConfirmRequest,
    db: AsyncSession = Depends(get_db),
):
    """确认选择某个技术栈方案"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage2 = await _get_or_create_stage(db, project_id, 2)
    options = stage2.output_data.get("options", [])
    selected = next((opt for opt in options if opt.get("id") == request.option_id), None)
    if not selected:
        raise HTTPException(status_code=400, detail="无效的方案 ID")

    # 修复 SQLAlchemy JSON 原地修改不触发更新的问题
    output = dict(stage2.output_data or {})
    output["selected_option_id"] = request.option_id
    stage2.output_data = output
    stage2.status = "completed"
    await db.commit()
    await db.refresh(stage2)

    # 更新项目当前阶段
    project_result = await db.execute(select(Project).where(Project.id == project_id))
    project_obj = project_result.scalar_one()
    if project_obj.current_stage < 2:
        project_obj.current_stage = 2
        await db.commit()

    return Stage2ConfirmResponse(
        message="技术栈选型已确认",
        selected=TechStackOption(**selected),
    )


@router.post("/2/chat", response_model=Stage2ChatResponse)
async def stage2_chat(
    project_id: str,
    request: Stage2ChatRequest,
    current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db),
):
    """与 AI 讨论技术栈选型"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    provider = await _get_provider_for_user(db, current_user.id)
    stage2 = await _get_or_create_stage(db, project_id, 2)
    output = dict(stage2.output_data or {})

    messages = output.get("messages", [])
    messages.append({"role": "user", "content": request.message})

    system_prompt = (
        "你是一位资深的全栈架构师。用户正在进行技术栈选型，"
        "请专注于**网站开发**相关的技术栈讨论（如前端框架、全栈方案、静态/动态网站、部署方式等）。"
        "如果用户提出与网站开发无直接关系的问题，请温和地引导他回到技术栈讨论主题。"
        "如果用户提出了具体偏好或约束（如'我只想做静态博客'、'我要前端全栈'），"
        "请简要说明会如何在下一轮推荐中体现，并引导他点击 'AI 重新生成推荐' 获取更符合需求的方案。"
    )

    ai_messages = [{"role": "system", "content": system_prompt}]
    ai_messages.extend(messages)

    try:
        reply = await provider.chat(messages=ai_messages, stream=False, max_tokens=1024)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI chat failed: {str(e)}")

    messages.append({"role": "assistant", "content": reply})
    output["messages"] = messages
    stage2.output_data = output
    await db.commit()
    await db.refresh(stage2)

    return Stage2ChatResponse(reply=reply, messages=messages)


@router.post("/2/chat/stream")
async def stage2_chat_stream(
    project_id: str,
    request: Stage2ChatRequest,
    current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db),
):
    """与 AI 讨论技术栈选型 - SSE 流式输出"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    provider = await _get_provider_for_user(db, current_user.id)
    stage2 = await _get_or_create_stage(db, project_id, 2)
    output = dict(stage2.output_data or {})

    messages = output.get("messages", [])
    messages.append({"role": "user", "content": request.message})

    system_prompt = (
        "你是一位资深的全栈架构师。用户正在进行技术栈选型，"
        "请专注于**网站开发**相关的技术栈讨论（如前端框架、全栈方案、静态/动态网站、部署方式等）。"
        "如果用户提出与网站开发无直接关系的问题，请温和地引导他回到技术栈讨论主题。"
        "如果用户提出了具体偏好或约束（如'我只想做静态博客'、'我要前端全栈'），"
        "请简要说明会如何在下一轮推荐中体现，并引导他点击 'AI 重新生成推荐' 获取更符合需求的方案。"
    )

    ai_messages = [{"role": "system", "content": system_prompt}]
    ai_messages.extend(messages)

    async def event_generator() -> AsyncGenerator[str, None]:
        full_reply = ""
        try:
            stream = await provider.chat(messages=ai_messages, stream=True, max_tokens=1024)
            async for chunk in stream:
                full_reply += chunk
                yield f"data: {json.dumps({'delta': chunk}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
            return

        messages.append({"role": "assistant", "content": full_reply})
        output["messages"] = messages
        stage2.output_data = output
        await db.commit()

        yield f"data: {json.dumps({'done': True, 'reply': full_reply}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ---------------------------------------------------------------------------
# Stage 3 Schemas
# ---------------------------------------------------------------------------

class SectionItem(BaseModel):
    id: str
    name: str
    type: str
    order: int = 0  # 默认值，save时会自动按索引补全


class PageItem(BaseModel):
    id: Optional[str] = None
    name: str
    route: str
    layout: Optional[str] = None
    sections: List[SectionItem] = []
    components: List[str] = []  # LLM 可能用 components 而非 sections


class LayoutItem(BaseModel):
    id: Optional[str] = None
    name: str
    components: List[str] = []


class Stage3Option(BaseModel):
    id: str
    name: str
    description: str
    pages: List[PageItem] = []
    layouts: List[LayoutItem] = []


class Stage3Structure(BaseModel):
    pages: List[PageItem] = []
    layouts: List[LayoutItem] = []
    options: List[Stage3Option] = []
    selected_option_id: Optional[str] = None
    messages: List[dict] = []


class Stage3GenerateResponse(BaseModel):
    options: List[Stage3Option]


class Stage3SelectRequest(BaseModel):
    option_id: str


class Stage3SelectResponse(BaseModel):
    message: str


class Stage3SaveRequest(BaseModel):
    result: Optional[Stage3Structure] = None
    pages: Optional[List[PageItem]] = None
    layouts: Optional[List[LayoutItem]] = None
    messages: Optional[List[dict]] = None


class Stage3SaveResponse(BaseModel):
    message: str


class Stage3ChatRequest(BaseModel):
    message: str


class Stage3ChatResponse(BaseModel):
    reply: str
    messages: List[dict]


class Stage3Output(BaseModel):
    project_id: str
    stage_number: int
    status: str
    output_data: Stage3Structure


STAGE3_DESIGN_PROMPT = """你是一位资深的前端架构师。请根据以下需求分析结果、关键业务信息和技术栈选型，设计 2-3 个差异化的页面结构方案。

必须输出**纯JSON**，不要包含 markdown 代码块或其他说明文字。

输出格式：
{
  "options": [
    {
      "id": "opt-a",
      "name": "方案名称（如：简约企业站、全屏作品集）",
      "description": "一句话描述这个方案的核心特点和适合场景",
      "pages": [
        {
          "id": "home",
          "name": "首页",
          "route": "/",
          "layout": "default",
          "sections": [
            {
              "id": "hero",
              "name": "Hero区域",
              "type": "hero",
              "order": 1,
              "components": [
                {"id": "c1", "name": "主标题", "type": "heading", "props": {"level": 1, "text": "网站名称"}, "classes": "text-4xl font-bold", "styles": {}, "interactions": []},
                {"id": "c2", "name": "副标题", "type": "text", "props": {"text": "标语"}, "classes": "text-lg", "styles": {}, "interactions": []}
              ]
            }
          ]
        }
      ],
      "layouts": [
        {"id": "default", "name": "默认布局", "components": ["Navbar", "Footer"]}
      ]
    }
  ]
}

设计原则：
1. 提供 2-3 个风格迥异的方案，让用户有选择感（如：极简/丰富/创意）
2. 页面数量和名称要与 Stage 1 的 pages 字段对应
3. 根据项目类型选择合理的 layout（default|empty|sidebar）
4. sections 要与页面类型匹配（如博客首页应包含 article-list）
5. 页面应有实际意义的路由，不要太深
6. layout 的 components 是全局组件名（如 Navbar、Footer、Sidebar）
7. **重要：如果提供了 business_info，请将真实业务信息填充到对应组件的 props 中，不要用占位符**。例如：
   - home 页面的 hero section，heading 组件的 text 用 site_name 或 slogan
   - about 页面的 text/heading 组件内容用 bio
   - 联系相关 section 的 text 组件用 contact_email 或 contact_wechat
   - 作者名可以放在 footer 或 about 页面
"""


# ---------------------------------------------------------------------------
# Stage 3 API Endpoints
# ---------------------------------------------------------------------------

@router.get("/3/preview/{option_id}")
async def get_stage3_preview(project_id: str, option_id: str, db: AsyncSession = Depends(get_db)):
    """返回 Stage 3 方案的预览 HTML — 优先使用 AI 生成的文件"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    from pathlib import Path
    from app.core.workspace import get_project_dir
    project_dir = get_project_dir(project_id)

    # 优先使用 AI 生成的 HTML 文件
    from fastapi.responses import HTMLResponse
    html = _find_workspace_preview(project_dir, 3, option_id)
    if html:
        return html

    stage3 = await _get_or_create_stage(db, project_id, 3)
    if not stage3.output_data:
        raise HTTPException(status_code=404, detail="No options generated yet")
    options = stage3.output_data.get("options", [])
    opt = next((o for o in options if o.get("id") == option_id), None)
    if not opt:
        raise HTTPException(status_code=404, detail=f"Option {option_id} not found")
    from app.core.preview_html import gen_stage3_skeleton
    html = gen_stage3_skeleton(opt)
    return HTMLResponse(content=html)


def _find_workspace_preview(project_dir, stage: int, option_id: str):
    """智能匹配工作区中 AI 生成的 HTML 预览文件（优先 artifacts/，回退根目录）"""
    from pathlib import Path
    from fastapi.responses import HTMLResponse

    # 原始 option_id 及变体
    variants = [
        option_id,
        option_id.replace("-", "_"),
        option_id.replace("opt-", ""),
        option_id.replace(f"stage{stage}-", ""),  # 去除 stage 前缀
    ]
    variants = list(dict.fromkeys(variants))  # 去重

    # 优先搜索 artifacts/ 目录
    artifacts_dir = project_dir / "artifacts"
    for name in variants:
        for search_dir in [artifacts_dir, project_dir]:
            html_file = search_dir / f"preview-stage{stage}-{name}.html"
            if html_file.exists():
                return HTMLResponse(content=html_file.read_text(encoding="utf-8"))

    # 如果精确匹配都失败，尝试 glob 模糊匹配
    for search_dir in [artifacts_dir, project_dir]:
        if not search_dir.exists():
            continue
        for f in search_dir.glob(f"preview-stage{stage}-*.html"):
            if option_id in f.stem:
                return HTMLResponse(content=f.read_text(encoding="utf-8"))

    return None


def _serve_workspace_preview(project_id: str, stage: int, option_id: str):
    """通用：从工作区读取 AI 生成的 HTML 预览文件"""
    from app.core.workspace import get_project_dir
    project_dir = get_project_dir(project_id)
    return _find_workspace_preview(project_dir, stage, option_id)


@router.get("/4/preview/{option_id}")
async def get_stage4_preview(project_id: str, option_id: str, db: AsyncSession = Depends(get_db)):
    """返回 Stage 4 方案的预览 HTML（AI 生成的文件）"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    html = _serve_workspace_preview(project_id, 4, option_id)
    if html:
        return html
    raise HTTPException(status_code=404, detail=f"Preview file for option {option_id} not found")


@router.get("/4/component/{component_name}/preview/{option_id}")
async def get_stage4_component_preview(project_id: str, component_name: str, option_id: str, db: AsyncSession = Depends(get_db)):
    """返回 Stage 4 单个组件的预览 HTML（优先读取 AI 生成的文件，回退动态生成）"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # 尝试读取 AI 生成的预览文件（优先 artifacts/，回退根目录）
    from app.core.workspace import safe_read
    preview_file = f"preview-{component_name}-{option_id}.html"
    html_content = safe_read(project_id, f"artifacts/{preview_file}")
    if not html_content:
        html_content = safe_read(project_id, preview_file)
    
    if html_content:
        return HTMLResponse(content=html_content)
    
    # 回退：从 Stage 4 数据中获取组件信息并动态生成
    stage4 = await _get_or_create_stage(db, project_id, 4)
    components = stage4.output_data.get("components", [])
    
    comp = next((c for c in components if c.get("name") == component_name), None)
    if not comp:
        raise HTTPException(status_code=404, detail=f"Component {component_name} not found")
    
    opt = next((o for o in comp.get("options", []) if o.get("id") == option_id), None)
    if not opt:
        raise HTTPException(status_code=404, detail=f"Option {option_id} not found for component {component_name}")
    
    opt_name = opt.get("name", "样式")
    opt_desc = opt.get("description", "")
    
    component_preview = _generate_component_preview_html(component_name, opt_name, opt_desc, option_id)
    return HTMLResponse(content=component_preview)


def _generate_component_preview_html(component_name: str, style_name: str, description: str, option_id: str) -> str:
    """根据组件类型和样式生成差异化的预览 HTML"""
    
    # 组件类型分类和示例内容
    if "Header" in component_name or "Nav" in component_name:
        # 导航类组件
        if "简洁" in style_name or "标准" in style_name or "opt-1" == option_id:
            sample_html = '''
<nav class="bg-white border-b border-gray-200 px-6 py-4">
    <div class="flex items-center justify-between max-w-6xl mx-auto">
        <div class="flex items-center gap-2">
            <span class="text-xl font-bold text-gray-900">网站名称</span>
        </div>
        <div class="flex items-center gap-6 text-sm">
            <a href="#" class="text-gray-600 hover:text-gray-900">首页</a>
            <a href="#" class="text-gray-600 hover:text-gray-900">关于</a>
            <a href="#" class="text-gray-600 hover:text-gray-900">联系</a>
        </div>
    </div>
</nav>'''
        else:
            sample_html = '''
<nav class="bg-gradient-to-r from-indigo-600 to-purple-600 px-6 py-4 shadow-lg">
    <div class="flex items-center justify-between max-w-6xl mx-auto">
        <div class="flex items-center gap-3">
            <div class="w-8 h-8 bg-white rounded-full flex items-center justify-center">
                <span class="text-indigo-600 font-bold">W</span>
            </div>
            <span class="text-xl font-bold text-white">网站名称</span>
        </div>
        <div class="flex items-center gap-6 text-sm">
            <a href="#" class="text-white/80 hover:text-white transition">首页</a>
            <a href="#" class="text-white/80 hover:text-white transition">关于</a>
            <a href="#" class="bg-white/20 px-4 py-2 rounded-full text-white hover:bg-white/30 transition">联系</a>
        </div>
    </div>
</nav>'''
    
    elif "Hero" in component_name or "Banner" in component_name:
        if "简约" in style_name or "经典" in style_name or "opt-1" == option_id:
            sample_html = '''
<section class="bg-gray-50 py-16 px-6">
    <div class="max-w-4xl mx-auto text-center">
        <h1 class="text-4xl font-bold text-gray-900 mb-4">欢迎来到我们的网站</h1>
        <p class="text-lg text-gray-600 mb-6">这里是一段简短的介绍文案，展示网站的核心价值与特色</p>
        <a href="#" class="inline-block bg-gray-900 text-white px-6 py-3 rounded-lg hover:bg-gray-800 transition">了解更多</a>
    </div>
</section>'''
        else:
            sample_html = '''
<section class="relative bg-gradient-to-br from-indigo-900 via-purple-900 to-pink-800 py-20 px-6 overflow-hidden">
    <div class="absolute inset-0 opacity-20">
        <div class="absolute top-10 left-10 w-72 h-72 bg-blue-500 rounded-full blur-3xl"></div>
        <div class="absolute bottom-10 right-10 w-96 h-96 bg-purple-500 rounded-full blur-3xl"></div>
    </div>
    <div class="max-w-4xl mx-auto text-center relative z-10">
        <h1 class="text-5xl font-bold text-white mb-6 leading-tight">欢迎来到<br/>我们的网站</h1>
        <p class="text-xl text-white/80 mb-8">这里是一段简短的介绍文案，展示网站的核心价值与特色</p>
        <a href="#" class="inline-block bg-white text-indigo-900 px-8 py-4 rounded-full font-semibold hover:shadow-xl hover:scale-105 transition-all">了解更多 →</a>
    </div>
</section>'''
    
    elif "Article" in component_name or "Content" in component_name or "Post" in component_name:
        if "简洁" in style_name or "经典" in style_name or "opt-1" == option_id:
            sample_html = '''
<article class="max-w-3xl mx-auto px-6 py-8">
    <div class="prose prose-lg">
        <p class="text-gray-700 leading-relaxed mb-4">这是一段示例文章内容。您可以在这里填充真实的文章、产品描述或任何需要展示的信息...</p>
        <p class="text-gray-700 leading-relaxed mb-4">这里是文章的第二段内容，用于展示段落之间的排版效果和间距。鼓励用户使用真实的文案替换这些占位符。</p>
        <code class="block bg-gray-100 p-4 rounded-lg text-sm text-gray-800 mb-4">
// 示例代码块<br/>
function example() {<br/>
  return "Hello World";<br/>
}
        </code>
    </div>
</article>'''
        else:
            sample_html = '''
<article class="max-w-3xl mx-auto px-6 py-8 bg-white rounded-2xl shadow-sm border border-gray-100">
    <div class="border-l-4 border-indigo-500 pl-6">
        <p class="text-gray-700 leading-relaxed mb-4 font-serif">这是一段示例文章内容。您可以在这里填充真实的文章、产品描述或任何需要展示的信息...</p>
        <p class="text-gray-700 leading-relaxed mb-4 font-serif">这里是文章的第二段内容，用于展示段落之间的排版效果和间距。鼓励用户使用真实的文案替换这些占位符。</p>
        <code class="block bg-indigo-50 p-4 rounded-lg text-sm text-indigo-900 mb-4 border border-indigo-200">
// 示例代码块<br/>
function example() {<br/>
  <span class="text-purple-600">return</span> "Hello World";<br/>
}
        </code>
    </div>
</article>'''
    
    elif "List" in component_name or "Card" in component_name or "Grid" in component_name:
        if "列表" in style_name or "经典" in style_name or "opt-1" == option_id:
            sample_html = '''
<section class="max-w-4xl mx-auto px-6 py-8">
    <div class="space-y-4">
        <a href="#" class="block bg-white p-6 rounded-lg border border-gray-200 hover:border-gray-300 hover:shadow-sm transition">
            <h3 class="text-lg font-semibold text-gray-900 mb-2">文章标题示例一</h3>
            <p class="text-gray-600 text-sm">这里是文章的简短摘要描述...</p>
            <span class="text-xs text-gray-400 mt-2 inline-block">2026-04-20</span>
        </a>
        <a href="#" class="block bg-white p-6 rounded-lg border border-gray-200 hover:border-gray-300 hover:shadow-sm transition">
            <h3 class="text-lg font-semibold text-gray-900 mb-2">文章标题示例二</h3>
            <p class="text-gray-600 text-sm">这里是文章的简短摘要描述...</p>
            <span class="text-xs text-gray-400 mt-2 inline-block">2026-04-15</span>
        </a>
    </div>
</section>'''
        else:
            sample_html = '''
<section class="max-w-4xl mx-auto px-6 py-8">
    <div class="grid grid-cols-2 gap-6">
        <a href="#" class="group bg-white rounded-2xl shadow-md hover:shadow-xl transition-all overflow-hidden border border-gray-100">
            <div class="h-32 bg-gradient-to-br from-blue-400 to-indigo-500"></div>
            <div class="p-5">
                <h3 class="text-lg font-semibold text-gray-900 mb-2 group-hover:text-indigo-600 transition">文章标题示例一</h3>
                <p class="text-gray-600 text-sm">简短摘要描述...</p>
            </div>
        </a>
        <a href="#" class="group bg-white rounded-2xl shadow-md hover:shadow-xl transition-all overflow-hidden border border-gray-100">
            <div class="h-32 bg-gradient-to-br from-purple-400 to-pink-500"></div>
            <div class="p-5">
                <h3 class="text-lg font-semibold text-gray-900 mb-2 group-hover:text-indigo-600 transition">文章标题示例二</h3>
                <p class="text-gray-600 text-sm">简短摘要描述...</p>
            </div>
        </a>
    </div>
</section>'''
    
    elif "Footer" in component_name:
        if "简洁" in style_name or "opt-1" == option_id:
            sample_html = '''
<footer class="bg-gray-100 border-t border-gray-200 py-8 px-6">
    <div class="max-w-6xl mx-auto flex items-center justify-between text-sm text-gray-500">
        <span>© 2026 网站名称</span>
        <div class="flex gap-4">
            <a href="#" class="hover:text-gray-700">关于我们</a>
            <a href="#" class="hover:text-gray-700">联系方式</a>
        </div>
    </div>
</footer>'''
        else:
            sample_html = '''
<footer class="bg-gray-900 py-12 px-6">
    <div class="max-w-6xl mx-auto">
        <div class="flex items-center justify-between mb-8">
            <span class="text-xl font-bold text-white">网站名称</span>
            <div class="flex gap-6">
                <a href="#" class="text-gray-400 hover:text-white transition">关于我们</a>
                <a href="#" class="text-gray-400 hover:text-white transition">联系方式</a>
                <a href="#" class="text-gray-400 hover:text-white transition">帮助中心</a>
            </div>
        </div>
        <div class="border-t border-gray-800 pt-6 text-center text-gray-500 text-sm">
            © 2026 网站名称 · 保留所有权利
        </div>
    </div>
</footer>'''
    
    elif "Author" in component_name or "Bio" in component_name:
        if "卡片" in style_name or "opt-1" == option_id:
            sample_html = '''
<div class="max-w-2xl mx-auto px-6 py-8">
    <div class="flex items-center gap-4 bg-white p-6 rounded-xl border border-gray-200">
        <div class="w-16 h-16 bg-gradient-to-br from-indigo-400 to-purple-500 rounded-full flex items-center justify-center text-white font-bold text-xl">A</div>
        <div>
            <h3 class="font-semibold text-gray-900">作者名称</h3>
            <p class="text-gray-600 text-sm">职业标题 · 经验年限</p>
            <div class="flex gap-3 mt-2 text-xs text-gray-400">
                <span>XX篇文章</span>
                <span>·</span>
                <span>城市</span>
            </div>
        </div>
    </div>
</div>'''
        else:
            sample_html = '''
<div class="max-w-2xl mx-auto px-6 py-8">
    <div class="text-center bg-gradient-to-b from-gray-50 to-white p-8 rounded-2xl border border-gray-100">
        <div class="w-24 h-24 bg-gradient-to-br from-indigo-400 to-purple-500 rounded-full mx-auto mb-4 flex items-center justify-center text-white font-bold text-2xl">A</div>
        <h3 class="font-bold text-xl text-gray-900 mb-1">作者名称</h3>
        <p class="text-gray-500 mb-4">职业标题 · 个人描述 · 兴趣爱好</p>
        <div class="flex justify-center gap-4">
            <a href="#" class="text-gray-400 hover:text-indigo-500 transition">社交平台A</a>
            <a href="#" class="text-gray-400 hover:text-indigo-500 transition">社交平台B</a>
            <a href="#" class="text-gray-400 hover:text-indigo-500 transition">社交平台C</a>
        </div>
    </div>
</div>'''
    
    else:
        # 默认通用预览
        sample_html = f'''
<div class="p-8 bg-white rounded-xl border border-gray-200">
    <h3 class="text-lg font-semibold text-gray-900 mb-4">{component_name}</h3>
    <p class="text-gray-600">{description}</p>
    <div class="mt-4 p-4 bg-gray-50 rounded-lg text-center text-gray-400">
        样式：{style_name}
    </div>
</div>'''
    
    # 组装完整 HTML
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{component_name} - {style_name}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        body {{ font-family: system-ui, -apple-system, sans-serif; background: #f5f5f5; margin: 0; padding: 20px; }}
        .preview-label {{ position: fixed; top: 0; left: 0; right: 0; background: rgba(0,0,0,0.8); color: white; padding: 8px 16px; font-size: 12px; z-index: 100; }}
    </style>
</head>
<body>
    <div class="preview-label">
        <strong>{component_name}</strong> · {style_name} · ID: {option_id}
    </div>
    <div style="margin-top: 40px;">
        {sample_html}
    </div>
</body>
</html>'''


@router.get("/5/preview/{option_id}")
async def get_stage5_preview(project_id: str, option_id: str, db: AsyncSession = Depends(get_db)):
    """返回 Stage 5 方案的预览 HTML（AI 生成的文件）"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    html = _serve_workspace_preview(project_id, 5, option_id)
    if html:
        return html
    raise HTTPException(status_code=404, detail=f"Preview file for option {option_id} not found")


@router.get("/6/preview/{option_id}")
async def get_stage6_preview(project_id: str, option_id: str, db: AsyncSession = Depends(get_db)):
    """返回 Stage 6 方案的预览 HTML（AI 生成的文件）"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    html = _serve_workspace_preview(project_id, 6, option_id)
    if html:
        return html
    raise HTTPException(status_code=404, detail=f"Preview file for option {option_id} not found")


@router.get("/3", response_model=Stage3Output)
async def get_stage3(project_id: str, db: AsyncSession = Depends(get_db)):
    """获取 Stage 3 状态（页面结构）"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage = await _get_or_create_stage(db, project_id, 3)
    output_data = stage.output_data or {"pages": [], "layouts": []}
    return Stage3Output(
        project_id=stage.project_id,
        stage_number=stage.stage_number,
        status=stage.status,
        output_data=Stage3Structure(**output_data),
    )


# @router.post("/3/generate", response_model=Stage3GenerateResponse) [moved to async]
async def stage3_generate(
    project_id: str,
    db: AsyncSession = Depends(get_db),
):
    """基于 Stage 1 + Stage 2，通过 Stage Agent 生成页面结构（AI 自己写 HTML 预览）"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage1 = await _get_or_create_stage(db, project_id, 1)
    stage2 = await _get_or_create_stage(db, project_id, 2)

    if not stage1.output_data:
        raise HTTPException(status_code=400, detail="Stage 1 分析结果为空")
    if not stage2.output_data.get("selected_option_id"):
        raise HTTPException(status_code=400, detail="Stage 2 技术栈方案尚未确认")

    selected_option_id = stage2.output_data["selected_option_id"]
    selected_option = next(
        (opt for opt in stage2.output_data.get("options", [])
         if opt.get("id") == selected_option_id),
        None,
    )

    requirement_json = json.dumps(stage1.output_data, ensure_ascii=False, indent=2)
    tech_stack_json = json.dumps(selected_option, ensure_ascii=False, indent=2) if selected_option else "{}"

    # 初始化 design-context.md
    from app.core.workspace import safe_write, ensure_project_dir
    ensure_project_dir(project_id)
    safe_write(project_id, "design-context.md", f"""# 项目设计记忆

## 项目信息
{requirement_json}

## 技术栈选型
{tech_stack_json}

## Stage 3: 页面结构
（待设计）
""")

    user_message = (
        f"请根据以下需求分析和已选技术栈，设计 2-3 个页面结构方案，并为每个方案生成 HTML 骨架预览文件。\n\n"
        f"需求分析结果（含 business_info 业务信息）：\n\n{requirement_json}\n\n"
        f"已选技术栈：\n\n{tech_stack_json}"
    )

    try:
        from app.agent.stage_agent import run_stage_agent
        agent_result = await run_stage_agent(
            stage=3,
            project_id=project_id,
            user_message=user_message,
            max_iterations=20,
            max_tokens=16384,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Stage Agent failed: {str(e)}")

    # 解析 AI 返回的 JSON
    reply = agent_result.get("reply", "")
    reply = _extract_json_from_reply(reply)

    try:
        result_data = json.loads(reply)
    except json.JSONDecodeError as e:
        # 尝试从 tool_calls 中找 JSON
        for tc in agent_result.get("tool_calls", []):
            if tc.get("name") == "write_file" and ".html" in tc.get("arguments", {}).get("path", ""):
                pass  # 找到了文件写入，说明 AI 在工作
        raise HTTPException(
            status_code=500,
            detail=f"AI returned invalid JSON: {str(e)}. Raw: {reply[:200]}",
        )

    # 获取 options
    options = result_data.get("options", []) if isinstance(result_data, dict) else result_data
    if not isinstance(options, list) and "pages" in (result_data if isinstance(result_data, dict) else {}):
        options = [{
            "id": "opt-default",
            "name": "默认方案",
            "description": "AI 生成的页面结构",
            "pages": result_data.get("pages", []),
            "layouts": result_data.get("layouts", [])
        }]

    # 保存到 Stage 3
    stage3 = await _get_or_create_stage(db, project_id, 3)
    output = dict(stage3.output_data or {})
    messages = output.get("messages", [])
    messages.append({"role": "assistant", "content": agent_result.get("reply", "")})
    output["messages"] = messages
    output["options"] = options
    output["agent_reply"] = agent_result.get("reply", "")
    stage3.output_data = output
    stage3.status = "processing"
    await db.commit()
    await db.refresh(stage3)

    return Stage3GenerateResponse(options=[Stage3Option(**opt) for opt in options])


def _normalize_section_orders(pages_data: list) -> list:
    """自动补全 sections 的 order 字段，按数组索引生成"""
    for page in pages_data:
        sections = page.get("sections", [])
        for idx, sec in enumerate(sections):
            sec["order"] = idx + 1
    return pages_data


@router.post("/3/save", response_model=Stage3SaveResponse)
async def stage3_save(
    project_id: str,
    request: Stage3SaveRequest,
    db: AsyncSession = Depends(get_db),
):
    """保存用户编辑后的页面结构"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage3 = await _get_or_create_stage(db, project_id, 3)
    output = dict(stage3.output_data or {})

    if request.result:
        output.update(request.result.model_dump())
    if request.pages is not None:
        # 自动补全 order 字段
        pages_data = [p.model_dump() for p in request.pages]
        output["pages"] = _normalize_section_orders(pages_data)
    if request.layouts is not None:
        output["layouts"] = [l.model_dump() for l in request.layouts]
    if request.messages is not None:
        output["messages"] = request.messages

    stage3.output_data = output
    stage3.status = "completed"
    await db.commit()
    await db.refresh(stage3)

    # 更新项目当前阶段
    project_result = await db.execute(select(Project).where(Project.id == project_id))
    project_obj = project_result.scalar_one()
    if project_obj.current_stage < 3:
        project_obj.current_stage = 3
        await db.commit()

    return Stage3SaveResponse(message="页面结构已保存")


@router.post("/3/select", response_model=Stage3SelectResponse)
async def stage3_select(
    project_id: str,
    request: Stage3SelectRequest,
    db: AsyncSession = Depends(get_db),
):
    """用户选择某个方案"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage3 = await _get_or_create_stage(db, project_id, 3)
    output = dict(stage3.output_data or {})
    options = output.get("options", [])

    selected = next((o for o in options if o.get("id") == request.option_id), None)
    if not selected:
        raise HTTPException(status_code=400, detail="Invalid option_id")

    output["selected_option_id"] = request.option_id
    output["pages"] = selected.get("pages", [])
    output["layouts"] = selected.get("layouts", [])
    stage3.output_data = output
    await db.commit()
    await db.refresh(stage3)

    return Stage3SelectResponse(message="方案已选择")


@router.post("/3/chat", response_model=Stage3ChatResponse)
async def stage3_chat(
    project_id: str,
    request: Stage3ChatRequest,
    current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db),
):
    """与 AI 讨论 Stage 3 的页面结构"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    provider = await _get_provider_for_user(db, current_user.id)
    stage3 = await _get_or_create_stage(db, project_id, 3)
    output = dict(stage3.output_data or {})

    messages = output.get("messages", [])
    messages.append({"role": "user", "content": request.message})

    # 注入 Stage 1 和 Stage 2 的上下文
    project_context = await _build_project_context(db, project_id)

    system_prompt = (
        "你是一位前端架构师。用户正在进行页面结构设计，当前项目信息如下：\n\n"
        f"{project_context}\n\n"
        "请根据以上项目信息回答用户的问题、建议或接受他的反馈。"
        "如果用户提出改进需求，你可以简要说明会如何调整，并在适当时候请他点击 'AI 重新生成方案'。"
    )

    ai_messages = [{"role": "system", "content": system_prompt}]
    ai_messages.extend(messages)

    try:
        reply = await provider.chat(messages=ai_messages, stream=False, max_tokens=1024)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI chat failed: {str(e)}")

    messages.append({"role": "assistant", "content": reply})
    output["messages"] = messages
    stage3.output_data = output
    await db.commit()
    await db.refresh(stage3)

    return Stage3ChatResponse(reply=reply, messages=messages)


@router.post("/3/chat/stream")
async def stage3_chat_stream(
    project_id: str,
    request: Stage3ChatRequest,
    current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db),
):
    """与 AI 讨论 Stage 3 的页面结构 - SSE 流式输出"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    provider = await _get_provider_for_user(db, current_user.id)
    stage3 = await _get_or_create_stage(db, project_id, 3)
    output = dict(stage3.output_data or {})

    messages = output.get("messages", [])
    messages.append({"role": "user", "content": request.message})

    project_context = await _build_project_context(db, project_id)

    system_prompt = (
        "你是一位前端架构师。用户正在进行页面结构设计，当前项目信息如下：\n\n"
        f"{project_context}\n\n"
        "请根据以上项目信息回答用户的问题、建议或接受他的反馈。"
        "如果用户提出改进需求，你可以简要说明会如何调整，并在适当时候请他点击 'AI 重新生成方案'。"
    )

    ai_messages = [{"role": "system", "content": system_prompt}]
    ai_messages.extend(messages)

    async def event_generator() -> AsyncGenerator[str, None]:
        full_reply = ""
        try:
            stream = await provider.chat(messages=ai_messages, stream=True, max_tokens=1024)
            async for chunk in stream:
                full_reply += chunk
                yield f"data: {json.dumps({'delta': chunk}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
            return

        messages.append({"role": "assistant", "content": full_reply})
        output["messages"] = messages
        stage3.output_data = output
        await db.commit()

        yield f"data: {json.dumps({'done': True, 'reply': full_reply}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ---------------------------------------------------------------------------
# Stage 4 Schemas
# ---------------------------------------------------------------------------

class ComponentItem(BaseModel):
    id: str
    name: str
    type: str
    props: dict = {}


class SectionComponentItem(BaseModel):
    id: Optional[str] = None
    name: str = ""
    type: Optional[str] = None
    order: int = 0  # 默认值，save时会自动按索引补全
    layout_template: str = "default"
    components: List[ComponentItem] = []


class PageComponentItem(BaseModel):
    id: Optional[str] = None
    name: str = ""
    route: str = ""
    layout: Optional[str] = None
    sections: List[SectionComponentItem] = []


class Stage4Option(BaseModel):
    id: str
    name: str = ""
    description: str = ""
    pages: List[PageComponentItem] = []


class Stage4Structure(BaseModel):
    pages: List[PageComponentItem] = []
    components: List[dict] = []  # 新格式：批量生成的组件列表
    options: List[Stage4Option] = []
    selected_option_id: Optional[str] = None
    messages: List[dict] = []


class Stage4GenerateResponse(BaseModel):
    options: List[Stage4Option]
    result: Optional[Stage4Structure] = None


class Stage4SaveRequest(BaseModel):
    result: Stage4Structure


class Stage4SaveResponse(BaseModel):
    message: str


class Stage4ChatRequest(BaseModel):
    message: str


class Stage4ChatResponse(BaseModel):
    reply: str
    messages: List[dict]


class Stage4Output(BaseModel):
    project_id: str
    stage_number: int
    status: str
    output_data: Stage4Structure
    options: List[Stage4Option] = []
    selected_option_id: Optional[str] = None
    messages: List[dict] = []


STAGE4_COMPONENT_PROMPT = """你是一位资深的前端组件专家。请根据以下页面结构，为每个 Section 设计合适的组件组合和布局模板。

必须输出**纯JSON**，不要包含 markdown 代码块或其他说明文字。

输出格式：
{
  "pages": [
    {
      "id": "home",
      "name": "首页",
      "route": "/",
      "layout": "default",
      "sections": [
        {
          "id": "hero",
          "name": "Hero区域",
          "type": "hero",
          "order": 1,
          "layout_template": "full-width",
          "components": [
            {"id": "c1", "name": "主标题", "type": "heading", "props": {"level": 1, "align": "center"}},
            {"id": "c2", "name": "副标题", "type": "text", "props": {"align": "center"}},
            {"id": "c3", "name": "CTA按钮", "type": "button", "props": {"variant": "primary", "size": "large"}}
          ]
        }
      ]
    }
  ]
}

布局模板可选值：
- default: 默认流式布局
- full-width: 全宽背景
- two-column: 两列布局
- three-column: 三列布局
- left-image-right-text: 左图右文
- centered: 居中紧凑

组件类型可选值（根据 section type 智能选择）：
- heading: 标题
- text: 文本段落
- button: 按钮
- image: 图片
- card: 卡片
- grid: 网格容器
- list: 列表
- form: 表单
- input: 输入框
- avatar: 头像
- badge: 徽章
- divider: 分隔线
- icon: 图标
- hero: Hero区
- features: 特性展示
- testimonials: 客户评价
- pricing: 价格表
- cta: 行动号召
- faq: 常见问题
- contact: 联系信息
- social-links: 社交链接
- copyright: 版权信息

设计原则：
1. 保留输入中的 page 和 section 基本信息不变
2. 根据 section 的 type 和 name 推断合适的 layout_template
3. 每个 section 的 components 数量控制在 1-5 个
4. props 只包含最常用、最简化的属性（如 align、level、variant）
5. 组件 id 使用 c1, c2 这样的简短编号即可
6. 简洁为主，不要过度设计
"""


# ---------------------------------------------------------------------------
# Stage 4 API Endpoints
# ---------------------------------------------------------------------------

@router.get("/4", response_model=Stage4Output)
async def get_stage4(project_id: str, db: AsyncSession = Depends(get_db)):
    """获取 Stage 4 状态（组件配置）"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage4 = await _get_or_create_stage(db, project_id, 4)
    
    # Stage 4 支持两种数据结构：
    # 1. 新格式：components 列表（批量生成）
    # 2. 旧格式：pages 结构（逐页生成）
    if stage4.output_data:
        components = stage4.output_data.get("components", [])
        pages = stage4.output_data.get("pages", [])
        
        if components:
            # 新格式：直接返回 components
            output_data = {"components": components, "pages": pages}
        elif pages:
            # 旧格式：从 Stage 3 初始化
            output_data = stage4.output_data
        else:
            # 从 Stage 3 初始化
            stage3 = await _get_or_create_stage(db, project_id, 3)
            stage3_data = stage3.output_data or {"pages": [], "layouts": []}
            pages = stage3_data.get("pages", [])
            for page in pages:
                for sec in page.get("sections", []):
                    sec.setdefault("layout_template", "default")
                    sec.setdefault("components", [])
            output_data = {"pages": pages}
    else:
        # 从 Stage 3 初始化
        stage3 = await _get_or_create_stage(db, project_id, 3)
        stage3_data = stage3.output_data or {"pages": [], "layouts": []}
        pages = stage3_data.get("pages", [])
        for page in pages:
            for sec in page.get("sections", []):
                sec.setdefault("layout_template", "default")
                sec.setdefault("components", [])
        output_data = {"pages": pages}

    options = stage4.output_data.get("options", []) if stage4.output_data else []
    selected_option_id = stage4.output_data.get("selected_option_id") if stage4.output_data else None
    messages = stage4.output_data.get("messages", []) if stage4.output_data else []

    return Stage4Output(
        project_id=stage4.project_id,
        stage_number=stage4.stage_number,
        status=stage4.status,
        output_data=Stage4Structure(**output_data),
        options=[Stage4Option(**opt) for opt in options],
        selected_option_id=selected_option_id,
        messages=messages,
    )


# @router.post("/4/generate", response_model=Stage4GenerateResponse) [moved to async]
async def stage4_generate(
    project_id: str,
    db: AsyncSession = Depends(get_db),
):
    """基于 Stage 3 页面结构，通过 Stage Agent 生成 2-3 个组件方案"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage3 = await _get_or_create_stage(db, project_id, 3)
    if not stage3.output_data or not stage3.output_data.get("pages"):
        raise HTTPException(status_code=400, detail="Stage 3 页面结构为空")

    # 更新 design-context.md 追加 Stage 3 结构
    from app.core.workspace import safe_write, ensure_project_dir
    ensure_project_dir(project_id)
    try:
        from app.core.workspace import safe_read
        current = safe_read(project_id, "design-context.md")
        if "## Stage 4: 组件布局" in current and "（待设计）" in current:
            current = current.replace("## Stage 4: 组件布局\n（待设计）", "## Stage 4: 组件布局\n" + json.dumps(stage3.output_data, ensure_ascii=False, indent=2))
            safe_write(project_id, "design-context.md", current)
    except Exception:
        pass

    user_message = (
        f"请根据以下 Stage 3 页面结构，为每个 Section 设计 2-3 个差异化的组件配置方案，"
        f"并为每个方案生成 HTML 组件预览文件。\n\n"
        f"Stage 3 页面结构：\n\n{json.dumps(stage3.output_data, ensure_ascii=False, indent=2)}"
    )

    try:
        from app.agent.stage_agent import run_stage_agent
        agent_result = await run_stage_agent(
            stage=4,
            project_id=project_id,
            user_message=user_message,
            max_iterations=15,
            max_tokens=8192,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Stage Agent failed: {str(e)}")

    # 解析 JSON
    reply = _extract_json_from_reply(agent_result.get("reply", ""))

    try:
        options_data = json.loads(reply)
        if not isinstance(options_data, list):
            # 尝试从字典中提取 options
            if isinstance(options_data, dict) and "options" in options_data:
                options_data = options_data["options"]
            elif isinstance(options_data, dict) and "pages" in options_data:
                options_data = [{
                    "id": "opt-default",
                    "name": "默认方案",
                    "description": "AI 生成的组件配置",
                    "pages": options_data.get("pages", [])
                }]
            else:
                raise ValueError("AI returned non-list JSON")
    except (json.JSONDecodeError, ValueError) as e:
        # 尝试从 tool_calls 中找写入的文件
        for tc in agent_result.get("tool_calls", []):
            if tc.get("name") == "write_file" and ".html" in tc.get("arguments", {}).get("path", ""):
                pass
        raise HTTPException(
            status_code=500,
            detail=f"AI returned invalid JSON: {str(e)}. Raw: {reply[:200]}",
        )

    # 保存到 Stage 4
    stage4 = await _get_or_create_stage(db, project_id, 4)
    output = dict(stage4.output_data or {})
    messages = output.get("messages", [])
    messages.append({"role": "assistant", "content": agent_result.get("reply", "")})
    output["messages"] = messages
    output["options"] = options_data
    output["agent_reply"] = agent_result.get("reply", "")
    stage4.output_data = output
    stage4.status = "processing"
    await db.commit()
    await db.refresh(stage4)

    return Stage4GenerateResponse(
        options=[Stage4Option(**opt) for opt in options_data] if options_data else [],
        result=Stage4Structure(pages=options_data[0].get("pages", [])) if options_data else Stage4Structure(pages=[]),
    )


@router.post("/4/select")
async def stage4_select(
    project_id: str,
    request: dict,
    db: AsyncSession = Depends(get_db),
):
    """用户选择组件样式方案 - 支持三种模式：
    1. 单组件选择：{component_name: "Header", option_id: "opt-1"}
    2. 批量选择：{option_id: "opt-1"} - 所有组件选择 opt-1
    3. 确认：{option_id: "confirmed"} - 标记已确认
    """
    component_name = request.get("component_name")
    option_id = request.get("option_id")
    
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    stage4 = await _get_or_create_stage(db, project_id, 4)
    output = dict(stage4.output_data or {})
    components = output.get("components", [])
    
    if component_name and option_id:
        # 模式1：单组件选择
        comp = next((c for c in components if c.get("name") == component_name), None)
        if comp:
            comp["selected_option_id"] = option_id
        output["components"] = components
    elif option_id == "confirmed":
        # 模式3：确认（所有组件已选择）
        output["selected_option_id"] = "confirmed"
        stage4.status = "completed"
    elif option_id:
        # 模式2：批量选择所有组件
        for comp in components:
            comp["selected_option_id"] = option_id
        output["components"] = components
        output["selected_option_id"] = "confirmed"
        stage4.status = "completed"
    
    stage4.output_data = output
    await db.commit()
    await db.refresh(stage4)
    
    project_result = await db.execute(select(Project).where(Project.id == project_id))
    project_obj = project_result.scalar_one()
    if project_obj.current_stage < 4:
        project_obj.current_stage = 4
        await db.commit()
    
    return {"message": "组件样式已选择", "components_count": len(components)}


@router.post("/4/chat", response_model=Stage4ChatResponse)
async def stage4_chat(
    project_id: str,
    request: Stage4ChatRequest,
    current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db),
):
    """与 AI 讨论组件选择和布局方案"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    provider = await _get_provider_for_user(db, current_user.id)
    stage4 = await _get_or_create_stage(db, project_id, 4)
    output = dict(stage4.output_data or {})

    messages = output.get("messages", [])
    messages.append({"role": "user", "content": request.message})

    system_prompt = (
        "你是一位资深的前端组件架构师。用户正在进行组件选择和布局设计。当前项目信息如下：\n\n"
        f"{await _build_project_context(db, project_id)}\n\n"
        "请专注于**前端组件、布局方案、Section 组合**相关的讨论（如组件类型选择、布局模板、响应式设计等）。"
        "如果用户提出与组件布局无直接关系的问题，请温和地引导他回到主题。"
        "如果用户提出了具体偏好或约束（如'我想要卡片式布局'、'不要太多图标'），"
        "请简要说明会如何在下一轮生成中体现，并引导他点击 'AI 重新生成组件方案' 获取更符合需求的方案。"
    )

    ai_messages = [{"role": "system", "content": system_prompt}]
    ai_messages.extend(messages)

    try:
        reply = await provider.chat(messages=ai_messages, stream=False, max_tokens=1024)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI chat failed: {str(e)}")

    messages.append({"role": "assistant", "content": reply})
    output["messages"] = messages
    stage4.output_data = output
    await db.commit()
    await db.refresh(stage4)

    return Stage4ChatResponse(reply=reply, messages=messages)


@router.post("/4/chat/stream")
async def stage4_chat_stream(
    project_id: str,
    request: Stage4ChatRequest,
    current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db),
):
    """与 AI 讨论组件选择和布局方案 - SSE 流式输出"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    provider = await _get_provider_for_user(db, current_user.id)
    stage4 = await _get_or_create_stage(db, project_id, 4)
    output = dict(stage4.output_data or {})

    messages = output.get("messages", [])
    messages.append({"role": "user", "content": request.message})

    system_prompt = (
        "你是一位资深的前端组件架构师。用户正在进行组件选择和布局设计。当前项目信息如下：\n\n"
        f"{await _build_project_context(db, project_id)}\n\n"
        "请专注于**前端组件、布局方案、Section 组合**相关的讨论（如组件类型选择、布局模板、响应式设计等）。"
        "如果用户提出与组件布局无直接关系的问题，请温和地引导他回到主题。"
        "如果用户提出了具体偏好或约束（如'我想要卡片式布局'、'不要太多图标'），"
        "请简要说明会如何在下一轮生成中体现，并引导他点击 'AI 重新生成组件方案' 获取更符合需求的方案。"
    )

    ai_messages = [{"role": "system", "content": system_prompt}]
    ai_messages.extend(messages)

    async def event_generator() -> AsyncGenerator[str, None]:
        full_reply = ""
        try:
            stream = await provider.chat(messages=ai_messages, stream=True, max_tokens=1024)
            async for chunk in stream:
                full_reply += chunk
                yield f"data: {json.dumps({'delta': chunk}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
            return

        messages.append({"role": "assistant", "content": full_reply})
        output["messages"] = messages
        stage4.output_data = output
        await db.commit()

        yield f"data: {json.dumps({'done': True, 'reply': full_reply}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/4/save", response_model=Stage4SaveResponse)
async def stage4_save(
    project_id: str,
    request: Stage4SaveRequest,
    db: AsyncSession = Depends(get_db),
):
    """保存用户编辑后的组件配置"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage4 = await _get_or_create_stage(db, project_id, 4)
    # 合并保存，保留已有数据
    output = dict(stage4.output_data or {})
    request_data = request.result.model_dump()
    # 自动补全 order 字段
    _normalize_section_orders(request_data.get("pages", []))
    # 合并各字段，不直接覆盖
    output["pages"] = request_data.get("pages", [])
    output["components"] = request_data.get("components", [])
    output["options"] = request_data.get("options", [])
    output["selected_option_id"] = request_data.get("selected_option_id")
    output["messages"] = request_data.get("messages", [])
    stage4.output_data = output
    stage4.status = "completed"
    await db.commit()
    await db.refresh(stage4)

    # 更新项目当前阶段
    project_result = await db.execute(select(Project).where(Project.id == project_id))
    project_obj = project_result.scalar_one()
    if project_obj.current_stage < 4:
        project_obj.current_stage = 4
        await db.commit()

    return Stage4SaveResponse(message="组件配置已保存")


# ---------------------------------------------------------------------------
# Stage 5 Schemas
# ---------------------------------------------------------------------------

class GlobalStyles(BaseModel):
    primary_color: str = "#3b82f6"
    secondary_color: str = "#64748b"
    background_color: str = "#ffffff"
    text_color: str = "#1f2937"
    heading_color: str = "#111827"
    font_family: str = "Inter, system-ui, sans-serif"
    heading_font_family: str = "Inter, system-ui, sans-serif"
    base_font_size: str = "16px"
    border_radius: str = "8px"
    section_padding_y: str = "80px"


class ComponentStyleItem(BaseModel):
    id: str
    classes: str = ""
    styles: dict = {}


class SectionStyleItem(BaseModel):
    id: str
    classes: str = ""
    styles: dict = {}
    components: List[ComponentStyleItem] = []


class PageStyleItem(BaseModel):
    id: str
    sections: List[SectionStyleItem]


class Stage5Structure(BaseModel):
    global_styles: GlobalStyles = GlobalStyles()
    pages: List[PageStyleItem] = []


class Stage5Option(BaseModel):
    id: str
    name: str = ""
    description: str = ""
    colors: Optional[dict] = None  # 简化格式：直接提供 colors
    global_styles: Optional[GlobalStyles] = None
    pages: Optional[List[PageStyleItem]] = None
    features: Optional[List[str]] = None


class Stage5GenerateResponse(BaseModel):
    options: List[Stage5Option]
    result: Optional[Stage5Structure] = None


class Stage5SaveRequest(BaseModel):
    result: Optional[Stage5Structure] = None
    selected_option_id: Optional[str] = None  # 支持只选择 option
    messages: Optional[List[dict]] = None  # 聊天记录兜底


class Stage5SaveResponse(BaseModel):
    message: str


class Stage5ChatRequest(BaseModel):
    message: str


class Stage5ChatResponse(BaseModel):
    reply: str
    messages: List[dict]


class Stage5Output(BaseModel):
    project_id: str
    stage_number: int
    status: str
    output_data: Stage5Structure
    options: List[Stage5Option] = []
    selected_option_id: Optional[str] = None
    messages: List[dict] = []


STAGE5_STYLE_PROMPT = """你是一位资深的前端样式设计师。请根据项目的组件结构和风格偏好，生成全局样式和每个 Section/组件的具体样式。

必须输出**纯JSON**，不要包含 markdown 代码块或其他说明文字。

输出格式：
{
  "global_styles": {
    "primary_color": "#3b82f6",
    "secondary_color": "#64748b",
    "background_color": "#ffffff",
    "text_color": "#1f2937",
    "heading_color": "#111827",
    "font_family": "Inter, system-ui, sans-serif",
    "heading_font_family": "Inter, system-ui, sans-serif",
    "base_font_size": "16px",
    "border_radius": "8px",
    "section_padding_y": "80px"
  },
  "pages": [
    {
      "id": "home",
      "sections": [
        {
          "id": "hero",
          "classes": "relative overflow-hidden",
          "styles": {"backgroundColor": "#f8fafc", "paddingTop": "120px", "paddingBottom": "120px", "textAlign": "center"},
          "components": [
            {"id": "c1", "classes": "text-5xl font-bold tracking-tight mb-6", "styles": {"color": "#111827"}}
          ]
        }
      ]
    }
  ]
}

设计原则：
1. 保持 page 和 section 的 id 与输入一致
2. global_styles 要统一协调，颜色不要过多
3. classes 使用类似 Tailwind 的实用类名（如 text-4xl, font-bold, mb-4, flex, gap-4）
4. styles 中只放置需要确切数值的属性（如 paddingTop, backgroundColor, textAlign）
5. 根据 section 的 layout_template 选择合理的样式（如 full-width 应该有较大的 padding）
6. 根据组件 type 选择合理的 classes（如 heading 用 text-大小 font-bold， button 用 inline-flex items-center）
7. 简洁为主，不要过度设计
"""


# ---------------------------------------------------------------------------
# Stage 5 API Endpoints
# ---------------------------------------------------------------------------

def _init_stage5_from_stage4(stage4_data: dict) -> dict:
    """Stage 4 数据转换为 Stage 5 初始结构"""
    pages = []
    for page in stage4_data.get("pages", []):
        sections = []
        for sec in page.get("sections", []):
            components = []
            for comp in sec.get("components", []):
                components.append({
                    "id": comp.get("id"),
                    "classes": "",
                    "styles": {},
                })
            sections.append({
                "id": sec.get("id"),
                "classes": "",
                "styles": {},
                "components": components,
            })
        pages.append({"id": page.get("id"), "sections": sections})
    return {
        "global_styles": {
            "primary_color": "#3b82f6",
            "secondary_color": "#64748b",
            "background_color": "#ffffff",
            "text_color": "#1f2937",
            "heading_color": "#111827",
            "font_family": "Inter, system-ui, sans-serif",
            "heading_font_family": "Inter, system-ui, sans-serif",
            "base_font_size": "16px",
            "border_radius": "8px",
            "section_padding_y": "80px",
        },
        "pages": pages,
    }


@router.get("/5", response_model=Stage5Output)
async def get_stage5(project_id: str, db: AsyncSession = Depends(get_db)):
    """获取 Stage 5 状态（样式配置）"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage5 = await _get_or_create_stage(db, project_id, 5)
    
    # 新格式：generate 输出 {options: [...], messages: [...]}
    options = stage5.output_data.get("options", []) if stage5.output_data else []
    selected_option_id = stage5.output_data.get("selected_option_id") if stage5.output_data else None
    messages = stage5.output_data.get("messages", []) if stage5.output_data else []
    
    # output_data 用于编辑器显示，新格式下使用空结构
    if stage5.output_data and stage5.output_data.get("pages"):
        output_data = stage5.output_data
    else:
        output_data = {"pages": []}  # 新格式下无需初始化 pages 结构

    return Stage5Output(
        project_id=stage5.project_id,
        stage_number=stage5.stage_number,
        status=stage5.status,
        output_data=Stage5Structure(pages=output_data.get("pages", [])),
        options=[Stage5Option(**opt) for opt in options] if options else [],
        selected_option_id=selected_option_id,
        messages=messages,
    )


# @router.post("/5/generate", response_model=Stage5GenerateResponse) [moved to async]
async def stage5_generate(
    project_id: str,
    db: AsyncSession = Depends(get_db),
):
    """基于 Stage 4 组件结构，通过 Stage Agent 生成 2-3 个样式方案"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage1 = await _get_or_create_stage(db, project_id, 1)
    stage4 = await _get_or_create_stage(db, project_id, 4)

    if not stage4.output_data or not stage4.output_data.get("pages"):
        raise HTTPException(status_code=400, detail="Stage 4 组件配置为空")

    # 更新 design-context.md 追加 Stage 4 结构
    from app.core.workspace import safe_write, ensure_project_dir, safe_read
    ensure_project_dir(project_id)
    try:
        current = safe_read(project_id, "design-context.md")
        if "## Stage 5: 样式配色" in current and "（待设计）" in current:
            current = current.replace("## Stage 5: 样式配色\n（待设计）", "## Stage 5: 样式配色\n" + json.dumps(stage4.output_data, ensure_ascii=False, indent=2))
            safe_write(project_id, "design-context.md", current)
    except Exception:
        pass

    style_guide = stage1.output_data.get("style_guide", {}) if stage1.output_data else {}

    user_message = (
        f"请根据以下组件结构和风格偏好，为每个 Section 和组件设计 2-3 个差异化的样式方案，"
        f"并为每个方案生成 HTML 样式预览文件。\n\n"
        f"Stage 4 组件结构：\n\n{json.dumps(stage4.output_data, ensure_ascii=False, indent=2)}\n\n"
        f"风格偏好：\n\n{json.dumps(style_guide, ensure_ascii=False, indent=2)}"
    )

    try:
        from app.agent.stage_agent import run_stage_agent
        agent_result = await run_stage_agent(
            stage=5,
            project_id=project_id,
            user_message=user_message,
            max_iterations=15,
            max_tokens=8192,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Stage Agent failed: {str(e)}")

    # 解析 JSON
    reply = _extract_json_from_reply(agent_result.get("reply", ""))

    try:
        options_data = json.loads(reply)
        if not isinstance(options_data, list):
            if isinstance(options_data, dict) and "options" in options_data:
                options_data = options_data["options"]
            elif isinstance(options_data, dict) and ("global_styles" in options_data or "pages" in options_data):
                options_data = [{
                    "id": "opt-default",
                    "name": "默认方案",
                    "description": "AI 生成的样式方案",
                    "global_styles": options_data.get("global_styles", {}),
                    "pages": options_data.get("pages", [])
                }]
            else:
                raise ValueError("AI returned non-list JSON")
    except (json.JSONDecodeError, ValueError) as e:
        for tc in agent_result.get("tool_calls", []):
            if tc.get("name") == "write_file" and ".html" in tc.get("arguments", {}).get("path", ""):
                pass
        raise HTTPException(
            status_code=500,
            detail=f"AI returned invalid JSON: {str(e)}. Raw: {reply[:200]}",
        )

    # 保存到 Stage 5
    stage5 = await _get_or_create_stage(db, project_id, 5)
    output = dict(stage5.output_data or {})
    messages = output.get("messages", [])
    messages.append({"role": "assistant", "content": agent_result.get("reply", "")})
    output["messages"] = messages
    output["options"] = options_data
    output["agent_reply"] = agent_result.get("reply", "")
    stage5.output_data = output
    stage5.status = "processing"
    await db.commit()
    await db.refresh(stage5)

    first = options_data[0] if options_data else {}
    gs = first.get("global_styles", {})
    pg = first.get("pages", [])
    return Stage5GenerateResponse(
        options=[Stage5Option(**opt) for opt in options_data] if options_data else [],
        result=Stage5Structure(global_styles=GlobalStyles(**gs) if gs else GlobalStyles(), pages=pg),
    )


@router.post("/5/select")
async def stage5_select(project_id: str, request: dict, db: AsyncSession = Depends(get_db)):
    """用户选择配色方案"""
    option_id = request.get("option_id")
    if not option_id:
        raise HTTPException(status_code=400, detail="Missing option_id")

    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage5 = await _get_or_create_stage(db, project_id, 5)
    output = dict(stage5.output_data or {})
    options = output.get("options", [])
    if not options:
        # 与异步生成预设保持一致的硬编码方案
        options = [
            {
                "id": "opt-dark",
                "name": "深色科技",
                "global_styles": {
                    "primary_color": "#1a1a2e",
                    "secondary_color": "#16213e",
                    "background_color": "#0f0f23",
                    "text_color": "#e0e0e0",
                    "heading_color": "#ffffff",
                    "font_family": "Inter, system-ui, -apple-system, sans-serif",
                    "heading_font_family": "Inter, system-ui, -apple-system, sans-serif",
                    "base_font_size": "16px",
                    "border_radius": "8px",
                    "section_padding_y": "80px"
                },
                "description": "适合科技感、SaaS、开发者工具类项目，深逐专业"
            },
            {
                "id": "opt-light",
                "name": "简约明亮",
                "global_styles": {
                    "primary_color": "#3b82f6",
                    "secondary_color": "#64748b",
                    "background_color": "#ffffff",
                    "text_color": "#1f2937",
                    "heading_color": "#111827",
                    "font_family": "Inter, system-ui, -apple-system, sans-serif",
                    "heading_font_family": "Inter, system-ui, -apple-system, sans-serif",
                    "base_font_size": "16px",
                    "border_radius": "8px",
                    "section_padding_y": "80px"
                },
                "description": "通用型配色，清晰易读，适合大多数商业和展示类项目"
            },
            {
                "id": "opt-warm",
                "name": "自然森林",
                "global_styles": {
                    "primary_color": "#f97316",
                    "secondary_color": "#fbbf24",
                    "background_color": "#fff7ed",
                    "text_color": "#431407",
                    "heading_color": "#9a3412",
                    "font_family": "Inter, system-ui, -apple-system, sans-serif",
                    "heading_font_family": "Inter, system-ui, -apple-system, sans-serif",
                    "base_font_size": "16px",
                    "border_radius": "12px",
                    "section_padding_y": "80px"
                },
                "description": "适合电商、生活、教育类项目，亲和有温度"
            }
        ]
    selected = next((opt for opt in options if opt.get("id") == option_id), None)
    if not selected:
        raise HTTPException(status_code=400, detail="无效的方案 ID")

    # 支持简化结构（只有 colors 字段）和完整结构（有 global_styles/pages）
    if selected.get("colors"):
        output["colors"] = selected["colors"]
    if selected.get("global_styles"):
        output["global_styles"] = selected["global_styles"]
    if selected.get("pages"):
        output["pages"] = selected["pages"]
    output["selected_option_id"] = option_id
    stage5.output_data = output
    stage5.status = "completed"
    db.add(stage5)  # 确保对象在会话中
    await db.commit()
    await db.refresh(stage5)

    project_result = await db.execute(select(Project).where(Project.id == project_id))
    project_obj = project_result.scalar_one()
    if project_obj.current_stage < 5:
        project_obj.current_stage = 5
        await db.commit()

    return {"message": "配色方案已选择", "selected": selected}


@router.post("/5/chat", response_model=Stage5ChatResponse)
async def stage5_chat(project_id: str, request: Stage5ChatRequest, current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db)):
    """与 AI 讨论样式和主题设计"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    provider = await _get_provider_for_user(db, current_user.id)
    stage5 = await _get_or_create_stage(db, project_id, 5)
    output = dict(stage5.output_data or {})

    messages = output.get("messages", [])
    messages.append({"role": "user", "content": request.message})

    system_prompt = (
        "你是一位资深的 UI/UX 设计师。用户正在进行样式和主题设计。当前项目信息如下：\n\n"
        f"{await _build_project_context(db, project_id)}\n\n"
        "请专注于**前端样式、配色方案、字体选择、Tailwind CSS、设计风格**相关的讨论。"
        "如果用户提出与样式设计无直接关系的问题，请温和地引导他回到主题。"
        "如果用户提出了具体偏好或约束（如'我想用深色主题'、'主色换成蓝色'），"
        "请简要说明会如何在下一轮生成中体现，并引导他点击 'AI 重新生成样式方案' 获取更符合需求的方案。"
    )

    ai_messages = [{"role": "system", "content": system_prompt}]
    ai_messages.extend(messages)

    try:
        reply = await provider.chat(messages=ai_messages, stream=False, max_tokens=1024)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI chat failed: {str(e)}")

    messages.append({"role": "assistant", "content": reply})
    output["messages"] = messages
    stage5.output_data = output
    db.add(stage5)
    await db.commit()
    await db.refresh(stage5)

    return Stage5ChatResponse(reply=reply, messages=messages)


@router.post("/5/chat/stream")
async def stage5_chat_stream(project_id: str, request: Stage5ChatRequest, current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db)):
    """与 AI 讨论样式和主题设计 - SSE 流式输出"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    provider = await _get_provider_for_user(db, current_user.id)
    stage5 = await _get_or_create_stage(db, project_id, 5)
    output = dict(stage5.output_data or {})

    messages = output.get("messages", [])
    messages.append({"role": "user", "content": request.message})

    system_prompt = (
        "你是一位资深的 UI/UX 设计师。用户正在进行样式和主题设计。当前项目信息如下：\n\n"
        f"{await _build_project_context(db, project_id)}\n\n"
        "请专注于**前端样式、配色方案、字体选择、Tailwind CSS、设计风格**相关的讨论。"
        "如果用户提出与样式设计无直接关系的问题，请温和地引导他回到主题。"
        "如果用户提出了具体偏好或约束（如'我想用深色主题'、'主色换成蓝色'），"
        "请简要说明会如何在下一轮生成中体现，并引导他点击 'AI 重新生成样式方案' 获取更符合需求的方案。"
    )

    ai_messages = [{"role": "system", "content": system_prompt}]
    ai_messages.extend(messages)

    async def event_generator() -> AsyncGenerator[str, None]:
        full_reply = ""
        try:
            stream = await provider.chat(messages=ai_messages, stream=True, max_tokens=1024)
            async for chunk in stream:
                full_reply += chunk
                yield f"data: {json.dumps({'delta': chunk}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
            return

        messages.append({"role": "assistant", "content": full_reply})
        output["messages"] = messages
        stage5.output_data = output
        db.add(stage5)
        await db.commit()

        yield f"data: {json.dumps({'done': True, 'reply': full_reply}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/5/save", response_model=Stage5SaveResponse)
async def stage5_save(
    project_id: str,
    request: Stage5SaveRequest,
    db: AsyncSession = Depends(get_db),
):
    """保存用户编辑后的样式配置或选择配色方案"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage5 = await _get_or_create_stage(db, project_id, 5)
    
    # 合并保存，保留已有数据
    output = dict(stage5.output_data or {})
    
    # 处理两种保存方式
    if request.result:
        # 保存完整的样式配置（合并各字段）
        request_data = request.result.model_dump()
        output["global_styles"] = request_data.get("global_styles", {})
        output["pages"] = request_data.get("pages", [])
    
    if request.selected_option_id is not None:
        output["selected_option_id"] = request.selected_option_id
    
    if request.messages is not None:
        output["messages"] = request.messages

    stage5.output_data = output
    stage5.status = "completed"
    await db.commit()
    await db.refresh(stage5)

    # 更新项目当前阶段
    project_result = await db.execute(select(Project).where(Project.id == project_id))
    project_obj = project_result.scalar_one()
    if project_obj.current_stage < 5:
        project_obj.current_stage = 5
        await db.commit()

    return Stage5SaveResponse(message="样式配置已保存")


# ---------------------------------------------------------------------------
# Stage 6 Schemas
# ---------------------------------------------------------------------------

class InteractionItem(BaseModel):
    type: str
    config: dict = {}


class ComponentInteractionItem(BaseModel):
    id: str
    interactions: List[InteractionItem] = []


class SectionInteractionItem(BaseModel):
    id: str
    components: List[ComponentInteractionItem] = []


class PageInteractionItem(BaseModel):
    id: str
    sections: List[SectionInteractionItem] = []


class Stage6Structure(BaseModel):
    pages: List[PageInteractionItem] = []


class Stage6Option(BaseModel):
    id: str
    name: str
    description: str = ""
    features: Optional[List[str]] = None  # 简化格式
    pages: List[PageInteractionItem] = []


class Stage6GenerateResponse(BaseModel):
    options: List[Stage6Option]
    result: Optional[Stage6Structure] = None


class Stage6SaveRequest(BaseModel):
    result: Optional[Stage6Structure] = None
    selected_option_id: Optional[str] = None  # 支持只选择 option
    messages: Optional[List[dict]] = None  # 聊天记录兜底


class Stage6SaveResponse(BaseModel):
    message: str


class Stage6ChatRequest(BaseModel):
    message: str


class Stage6ChatResponse(BaseModel):
    reply: str
    messages: List[dict]


class Stage6Output(BaseModel):
    project_id: str
    stage_number: int
    status: str
    output_data: Stage6Structure
    options: List[Stage6Option] = []
    selected_option_id: Optional[str] = None
    messages: List[dict] = []


STAGE6_INTERACTION_PROMPT = """你是一位资深的前端交互设计师。请根据项目的组件配置，为每个需要交互的组件生成合适的交互逻辑。

必须输出**纯JSON**，不要包含 markdown 代码块或其他说明文字。

输出格式：
{
  "pages": [
    {
      "id": "home",
      "sections": [
        {
          "id": "hero",
          "components": [
            {
              "id": "c1",
              "interactions": [
                {"type": "scroll_reveal", "config": {"duration": 600, "delay": 0, "direction": "up"}}
              ]
            },
            {
              "id": "c3",
              "interactions": [
                {"type": "click_navigate", "config": {"target": "/contact"}}
              ]
            }
          ]
        }
      ]
    }
  ]
}

交互类型说明：
- scroll_reveal: 滚动时淡入/滑动显示，config包含 duration(ms)、delay(ms)、direction("up"|"down"|"left"|"right"|"fade")
- hover_scale: 悬停时放大效果，config包含 scale(如 1.05)、duration(ms)
- hover_color: 悬停时颜色变化，config包含 color(如 "#3b82f6")
- click_navigate: 点击跳转到页面，config包含 target(路径如 "/about")
- click_scroll_to: 点击平滑滚动到section，config包含 target(section id 如 "#features")
- click_external: 点击打开外链，config包含 url、new_tab(boolean)
- form_submit: 表单提交，config包含 endpoint(接口地址)、method("POST"|"GET")
- toggle_menu: 切换移动菜单显示/隐藏，config为空对象
- carousel_auto: 轮播自动播放，config包含 interval(ms)
- carousel_nav: 轮播手动切换，config包含 direction("next"|"prev")

设计原则：
1. 只为真正需要交互的组件添加交互（如按钮、卡片、表单、图片等）
2. 不要为普通文本、段落等静态内容添加无意义的交互
3. 根据组件 type 推断合理的交互（如 button 可用 click_navigate、card 可用 hover_scale、form 可用 form_submit）
4. 滚动动画适合用于大部分视觉元素
5. 不要过度设计，简洁实用为主
"""


# ---------------------------------------------------------------------------
# Stage 6 API Endpoints
# ---------------------------------------------------------------------------

def _init_stage6_from_stage4(stage4_data: dict) -> dict:
    """Stage 4 数据转换为 Stage 6 初始结构"""
    pages = []
    for page in stage4_data.get("pages", []):
        sections = []
        for sec in page.get("sections", []):
            components = []
            for comp in sec.get("components", []):
                components.append({
                    "id": comp.get("id"),
                    "interactions": [],
                })
            sections.append({
                "id": sec.get("id"),
                "components": components,
            })
        pages.append({"id": page.get("id"), "sections": sections})
    return {"pages": pages}


@router.get("/6", response_model=Stage6Output)
async def get_stage6(project_id: str, db: AsyncSession = Depends(get_db)):
    """获取 Stage 6 状态（交互配置）"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage6 = await _get_or_create_stage(db, project_id, 6)
    
    # 新格式：generate 输出 {options: [...], messages: [...]}
    options = stage6.output_data.get("options", []) if stage6.output_data else []
    selected_option_id = stage6.output_data.get("selected_option_id") if stage6.output_data else None
    messages = stage6.output_data.get("messages", []) if stage6.output_data else []
    
    # output_data 用于编辑器显示，新格式下使用空结构
    if stage6.output_data and stage6.output_data.get("pages"):
        output_data = stage6.output_data
    else:
        output_data = {"pages": []}  # 新格式下无需初始化 pages 结构

    return Stage6Output(
        project_id=stage6.project_id,
        stage_number=stage6.stage_number,
        status=stage6.status,
        output_data=Stage6Structure(pages=output_data.get("pages", [])),
        options=[Stage6Option(**opt) for opt in options] if options else [],
        selected_option_id=selected_option_id,
        messages=messages,
    )


# @router.post("/6/generate", response_model=Stage6GenerateResponse) [moved to async]
async def stage6_generate(
    project_id: str,
    db: AsyncSession = Depends(get_db),
):
    """基于 Stage 4 组件结构，通过 Stage Agent 生成 2-3 个交互方案"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage4 = await _get_or_create_stage(db, project_id, 4)
    if not stage4.output_data or not stage4.output_data.get("pages"):
        raise HTTPException(status_code=400, detail="Stage 4 组件配置为空")

    # 更新 design-context.md 追加 Stage 4 结构
    from app.core.workspace import safe_write, ensure_project_dir, safe_read
    ensure_project_dir(project_id)
    try:
        current = safe_read(project_id, "design-context.md")
        if "## Stage 6: 交互逻辑" in current and "（待设计）" in current:
            current = current.replace("## Stage 6: 交互逻辑\n（待设计）", "## Stage 6: 交互逻辑\n" + json.dumps(stage4.output_data, ensure_ascii=False, indent=2))
            safe_write(project_id, "design-context.md", current)
    except Exception:
        pass

    user_message = (
        f"请根据以下组件结构，为每个需要交互的组件设计 2-3 个差异化的交互方案，"
        f"并为每个方案生成 HTML 交互预览文件。\n\n"
        f"Stage 4 组件结构：\n\n{json.dumps(stage4.output_data, ensure_ascii=False, indent=2)}"
    )

    try:
        from app.agent.stage_agent import run_stage_agent
        agent_result = await run_stage_agent(
            stage=6,
            project_id=project_id,
            user_message=user_message,
            max_iterations=15,
            max_tokens=8192,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Stage Agent failed: {str(e)}")

    # 解析 JSON
    reply = _extract_json_from_reply(agent_result.get("reply", ""))

    try:
        options_data = json.loads(reply)
        if not isinstance(options_data, list):
            if isinstance(options_data, dict) and "options" in options_data:
                options_data = options_data["options"]
            elif isinstance(options_data, dict) and "pages" in options_data:
                options_data = [{
                    "id": "opt-default",
                    "name": "默认方案",
                    "description": "AI 生成的交互方案",
                    "pages": options_data.get("pages", [])
                }]
            else:
                raise ValueError("AI returned non-list JSON")
    except (json.JSONDecodeError, ValueError) as e:
        for tc in agent_result.get("tool_calls", []):
            if tc.get("name") == "write_file" and ".html" in tc.get("arguments", {}).get("path", ""):
                pass
        raise HTTPException(
            status_code=500,
            detail=f"AI returned invalid JSON: {str(e)}. Raw: {reply[:200]}",
        )

    # 保存到 Stage 6
    stage6 = await _get_or_create_stage(db, project_id, 6)
    output = dict(stage6.output_data or {})
    messages = output.get("messages", [])
    messages.append({"role": "assistant", "content": agent_result.get("reply", "")})
    output["messages"] = messages
    output["options"] = options_data
    output["agent_reply"] = agent_result.get("reply", "")
    stage6.output_data = output
    stage6.status = "processing"
    await db.commit()
    await db.refresh(stage6)

    first = options_data[0] if options_data else {}
    pg = first.get("pages", [])
    return Stage6GenerateResponse(
        options=[Stage6Option(**opt) for opt in options_data] if options_data else [],
        result=Stage6Structure(pages=pg),
    )


@router.post("/6/select")
async def stage6_select(project_id: str, request: dict, db: AsyncSession = Depends(get_db)):
    """用户选择交互方案"""
    option_id = request.get("option_id")
    if not option_id:
        raise HTTPException(status_code=400, detail="Missing option_id")

    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage6 = await _get_or_create_stage(db, project_id, 6)
    output = dict(stage6.output_data or {})
    options = output.get("options", [])
    if not options:
        # 与异步生成预设保持一致的硬编码方案
        options = [
            {
                "id": "opt-effect",
                "name": "轻量效果",
                "summary": "纯前端交互效果，无状态管理，适合静态展示页面",
                "description": "基础交互效果，无状态管理，适合静态网站和简单展示页面。包含滚动导航高亮、平滑滚动、响应式布局、图片懒加载、返回顶部、Hover动画等效果。",
                "type": "effect",
                "features": ["滚动导航高亮", "平滑滚动", "响应式布局", "图片懒加载", "返回顶部", "Hover动画"],
                "modules": [],
                "data_flow": "纯前端效果，无数据持久化"
            },
            {
                "id": "opt-arch",
                "name": "标准架构",
                "summary": "Pinia状态管理 + API封装，适合电商、SaaS等动态项目",
                "description": "完整的前端状态管理 + API交互，适合电商、SaaS等动态项目。包含Pinia状态管理、API请求封装、路由守卫、表单验证、错误处理、Loading状态。",
                "type": "architecture",
                "features": ["Pinia状态管理", "API请求封装", "路由守卫", "表单验证", "错误处理", "Loading状态"],
                "modules": [
                    "stores/cart.js - 购物车状态管理",
                    "stores/user.js - 用户状态管理",
                    "composables/useApi.js - API请求封装",
                    "composables/useAuth.js - 认证逻辑",
                    "middleware/auth.js - 路由守卫",
                    "utils/validation.js - 表单验证",
                    "utils/format.js - 数据格式化"
                ],
                "data_flow": "Pinia统一管理状态 → composables处理业务逻辑 → API与后端通信 → middleware控制路由权限"
            }
        ]
    selected = next((opt for opt in options if opt.get("id") == option_id), None)
    if not selected:
        raise HTTPException(status_code=400, detail="无效的方案 ID")

    # 支持简化结构（只有 features 字段）和完整结构（有 pages）
    if selected.get("features"):
        output["features"] = selected["features"]
    if selected.get("pages"):
        output["pages"] = selected["pages"]
    output["selected_option_id"] = option_id
    stage6.output_data = output
    stage6.status = "completed"
    db.add(stage6)  # 确保对象在会话中
    await db.commit()
    await db.refresh(stage6)

    project_result = await db.execute(select(Project).where(Project.id == project_id))
    project_obj = project_result.scalar_one()
    if project_obj.current_stage < 6:
        project_obj.current_stage = 6
        await db.commit()

    return {"message": "交互方案已选择", "features": selected.get("features", [])}


@router.post("/6/chat", response_model=Stage6ChatResponse)
async def stage6_chat(project_id: str, request: Stage6ChatRequest, current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db)):
    """与 AI 讨论交互设计"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    provider = await _get_provider_for_user(db, current_user.id)
    stage6 = await _get_or_create_stage(db, project_id, 6)
    output = dict(stage6.output_data or {})

    messages = output.get("messages", [])
    messages.append({"role": "user", "content": request.message})

    system_prompt = (
        "你是一位资深的前端交互设计师。用户正在进行交互逻辑设计。当前项目信息如下：\n\n"
        f"{await _build_project_context(db, project_id)}\n\n"
        "请专注于**前端交互、动画效果、事件处理、滚动效果、用户体验**相关的讨论。"
        "如果用户提出与交互设计无直接关系的问题，请温和地引导他回到主题。"
        "如果用户提出了具体偏好或约束（如'我想要更流畅的动画'、'按钮点击要有反馈'），"
        "请简要说明会如何在下一轮生成中体现，并引导他点击 'AI 重新生成交互方案' 获取更符合需求的方案。"
    )

    ai_messages = [{"role": "system", "content": system_prompt}]
    ai_messages.extend(messages)

    try:
        reply = await provider.chat(messages=ai_messages, stream=False, max_tokens=1024)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI chat failed: {str(e)}")

    messages.append({"role": "assistant", "content": reply})
    output["messages"] = messages
    stage6.output_data = output
    await db.commit()
    await db.refresh(stage6)

    return Stage6ChatResponse(reply=reply, messages=messages)


@router.post("/6/chat/stream")
async def stage6_chat_stream(project_id: str, request: Stage6ChatRequest, current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db)):
    """与 AI 讨论交互设计 - SSE 流式输出"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    provider = await _get_provider_for_user(db, current_user.id)
    stage6 = await _get_or_create_stage(db, project_id, 6)
    output = dict(stage6.output_data or {})

    messages = output.get("messages", [])
    messages.append({"role": "user", "content": request.message})

    system_prompt = (
        "你是一位资深的前端交互设计师。用户正在进行交互逻辑设计。当前项目信息如下：\n\n"
        f"{await _build_project_context(db, project_id)}\n\n"
        "请专注于**前端交互、动画效果、事件处理、滚动效果、用户体验**相关的讨论。"
        "如果用户提出与交互设计无直接关系的问题，请温和地引导他回到主题。"
        "如果用户提出了具体偏好或约束（如'我想要更流畅的动画'、'按钮点击要有反馈'），"
        "请简要说明会如何在下一轮生成中体现，并引导他点击 'AI 重新生成交互方案' 获取更符合需求的方案。"
    )

    ai_messages = [{"role": "system", "content": system_prompt}]
    ai_messages.extend(messages)

    async def event_generator() -> AsyncGenerator[str, None]:
        full_reply = ""
        try:
            stream = await provider.chat(messages=ai_messages, stream=True, max_tokens=1024)
            async for chunk in stream:
                full_reply += chunk
                yield f"data: {json.dumps({'delta': chunk}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
            return

        messages.append({"role": "assistant", "content": full_reply})
        output["messages"] = messages
        stage6.output_data = output
        await db.commit()

        yield f"data: {json.dumps({'done': True, 'reply': full_reply}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/6/save", response_model=Stage6SaveResponse)
async def stage6_save(
    project_id: str,
    request: Stage6SaveRequest,
    db: AsyncSession = Depends(get_db),
):
    """保存用户编辑后的交互配置或选择交互方案"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage6 = await _get_or_create_stage(db, project_id, 6)
    
    # 合并保存，保留已有数据
    output = dict(stage6.output_data or {})
    
    # 处理两种保存方式
    if request.result:
        # 保存完整的交互配置（合并各字段）
        request_data = request.result.model_dump()
        output["pages"] = request_data.get("pages", [])
    
    if request.selected_option_id is not None:
        output["selected_option_id"] = request.selected_option_id
    
    if request.messages is not None:
        output["messages"] = request.messages

    stage6.output_data = output
    stage6.status = "completed"
    await db.commit()
    await db.refresh(stage6)

    # 更新项目当前阶段
    project_result = await db.execute(select(Project).where(Project.id == project_id))
    project_obj = project_result.scalar_one()
    if project_obj.current_stage < 6:
        project_obj.current_stage = 6
        await db.commit()

    return Stage6SaveResponse(message="交互配置已保存")


# ---------------------------------------------------------------------------
# Stage 7 Schemas
# ---------------------------------------------------------------------------

class Stage7ChatRequest(BaseModel):
    message: str


class Stage7ChatResponse(BaseModel):
    reply: str
    messages: List[dict]


class Stage7Output(BaseModel):
    project_id: str
    stage_number: int
    status: str
    generated: bool
    built: bool
    preview_url: Optional[str] = None
    generated_files: List[str] = []
    last_build_log: Optional[str] = None
    messages: List[dict] = []


class Stage7GenerateResponse(BaseModel):
    generated_files: List[str]
    message: str
    agent_reply: str
    tool_calls: List[dict] = []


class Stage7BuildResponse(BaseModel):
    success: bool
    stage: str
    stdout: str
    stderr: str


class Stage7PreviewResponse(BaseModel):
    project_id: str
    port: int
    url: str


class Stage7StopPreviewResponse(BaseModel):
    project_id: str
    stopped: bool
    message: str


class Stage7SaveResponse(BaseModel):
    message: str


class Stage7DownloadResponse(BaseModel):
    download_url: str
    filename: str


# ---------------------------------------------------------------------------
# Stage 7 Helpers
# ---------------------------------------------------------------------------

def _check_stage7_status(project_id: str) -> dict:
    from app.core.workspace import get_project_dir, get_build_dir, list_project_files
    from app.core.preview import get_preview_info

    project_dir = get_project_dir(project_id)
    build_dir = get_build_dir(project_id)
    all_files = list_project_files(project_id)
    generated = (build_dir / "package.json").exists() or any(f.endswith(".html") for f in all_files)

    # 支持多种技术栈的构建产物检测
    built = (
        (build_dir / ".output" / "public").exists()      # Nuxt 静态
        or (build_dir / ".output" / "server" / "index.mjs").exists()  # Nuxt 全栈
        or (build_dir / ".next" / "standalone" / "server.js").exists()  # Next.js
        or (build_dir / ".next").exists()                 # Next.js (非 standalone)
        or (build_dir / "dist").exists()                  # Astro / Vite 静态
    )

    preview_info = get_preview_info(project_id)
    generated_files = all_files if generated else []
    # 过滤构建产物和依赖
    generated_files = [
        f for f in generated_files
        if not f.startswith("node_modules/") and not f.startswith(".nuxt/") and not f.startswith(".output/")
    ]
    build_log = ""
    if (project_dir / ".output").exists() and not built:
        build_log = "Build directory exists but public output missing"
    return {
        "generated": generated,
        "built": built,
        "preview_url": preview_info["url"] if preview_info else None,
        "generated_files": generated_files,
        "last_build_log": build_log,
    }


async def _aggregate_stage_data(db: AsyncSession, project_id: str) -> dict:
    """汇聚 Stage 3/4/5/6 的数据用于代码生成

    数据流:
    - Stage 3: pages[].sections[].components = ["Header", "Hero", ...]  (组件名称列表)
    - Stage 4: components[] = [{name, options[], selected_option_id}]  (每个组件的样式选项和选择)
    - Stage 5: pages[].sections[].components[].{classes, styles}  (样式)
    - Stage 6: pages[].sections[].components[].{interactions}  (交互)

    输出: merged pages 结构，每个组件附带 selected_option、classes、styles、interactions
    """
    stage3 = await _get_or_create_stage(db, project_id, 3)
    stage4 = await _get_or_create_stage(db, project_id, 4)
    stage5 = await _get_or_create_stage(db, project_id, 5)
    stage6 = await _get_or_create_stage(db, project_id, 6)

    # ── Stage 3: 页面结构骨架 ──
    stage3_data = stage3.output_data or {}
    pages = stage3_data.get("pages", [])

    # ── Stage 4: 组件样式选项 ──
    # 支持两种数据结构：
    # 新格式（异步生成）: {"components": [{name, options[], selected_option_id}]}
    # 旧格式（同步生成）: {"pages": [{sections: [{components: [{id, name, ...}]}]}]}
    stage4_data = stage4.output_data or {}
    s4_components = stage4_data.get("components", [])  # 新格式: [{name, options, selected_option_id}]

    # 构建组件查找表: name → {options, selected_option}
    component_lookup = {}
    for comp in s4_components:
        comp_name = comp.get("name")
        if comp_name:
            selected_id = comp.get("selected_option_id")
            selected_opt = next(
                (o for o in comp.get("options", []) if o.get("id") == selected_id),
                None
            )
            component_lookup[comp_name] = {
                "all_options": comp.get("options", []),
                "selected_option": selected_opt,
            }

    # 如果新格式没有数据，尝试从旧格式的 pages 中提取组件
    if not component_lookup:
        old_pages = stage4_data.get("pages", [])
        for page in old_pages:
            for sec in page.get("sections", []):
                for comp in sec.get("components", []):
                    comp_name = comp.get("name", comp.get("id", ""))
                    if comp_name and comp_name not in component_lookup:
                        component_lookup[comp_name] = {
                            "all_options": [],
                            "selected_option": None,
                        }

    # ── Stage 5: 样式 ──
    style_pages = {}
    if stage5.output_data:
        for p in stage5.output_data.get("pages", []):
            style_pages[p["id"]] = p

    # ── Stage 6: 交互 ──
    interaction_pages = {}
    if stage6.output_data:
        for p in stage6.output_data.get("pages", []):
            interaction_pages[p["id"]] = p

    # ── 合并 ──
    merged_pages = []
    for page in pages:
        page_id = page.get("id")
        merged_page = {
            "id": page_id,
            "name": page.get("name", page_id),
            "route": page.get("route", f"/{page_id}"),
            "layout": page.get("layout", "default"),
            "sections": [],
        }
        for sec in page.get("sections", []):
            sec_id = sec.get("id")
            merged_sec = {
                "id": sec_id,
                "name": sec.get("name", sec_id),
                "type": sec.get("type", "default"),
                "order": sec.get("order", 1),
                "layout_template": sec.get("layout_template", "default"),
                "classes": "",
                "styles": {},
                "components": [],
            }
            # 合并样式
            style_sec = {}
            if page_id in style_pages:
                for s in style_pages[page_id].get("sections", []):
                    if s["id"] == sec_id:
                        style_sec = s
                        break
            merged_sec["classes"] = style_sec.get("classes", "")
            merged_sec["styles"] = style_sec.get("styles", {})

            # 合并组件：Stage 3 的 components 是字符串列表 ["Header", "Hero"]
            sec_components = sec.get("components", [])
            for comp_ref in sec_components:
                # 兼容字符串和对象两种格式
                if isinstance(comp_ref, str):
                    comp_name = comp_ref
                    comp_id = comp_ref.lower().replace(" ", "_")
                else:
                    comp_name = comp_ref.get("name", comp_ref.get("id", ""))
                    comp_id = comp_ref.get("id", comp_name.lower().replace(" ", "_"))

                # 从 Stage 4 查找该组件的选项和选择
                comp_info = component_lookup.get(comp_name, {})
                selected_opt = comp_info.get("selected_option")
                all_options = comp_info.get("all_options", [])

                merged_comp = {
                    "id": comp_id,
                    "name": comp_name,
                    "selected_option": selected_opt,  # 用户选择的样式方案
                    "all_options": all_options,       # 所有可选方案
                    "type": comp_ref.get("type", "text") if not isinstance(comp_ref, str) else "text",
                    "props": comp_ref.get("props", {}) if not isinstance(comp_ref, str) else {},
                    "classes": "",
                    "styles": {},
                    "interactions": [],
                }
                # 组件样式（从 Stage 5）
                for c in style_sec.get("components", []):
                    c_id = c.get("id", c.get("name", ""))
                    if c_id == comp_id or c_id == comp_name:
                        merged_comp["classes"] = c.get("classes", "")
                        merged_comp["styles"] = c.get("styles", {})
                        break
                # 组件交互（从 Stage 6）
                if page_id in interaction_pages:
                    for s in interaction_pages[page_id].get("sections", []):
                        if s["id"] == sec_id:
                            for c in s.get("components", []):
                                c_id = c.get("id", c.get("name", ""))
                                if c_id == comp_id or c_id == comp_name:
                                    merged_comp["interactions"] = c.get("interactions", [])
                                    break
                            break
                merged_sec["components"].append(merged_comp)
            merged_page["sections"].append(merged_sec)
        merged_pages.append(merged_page)

    global_styles = {}
    if stage5.output_data:
        global_styles = stage5.output_data.get("global_styles", {})

    return {
        "pages": merged_pages,
        "global_styles": global_styles,
    }


# ---------------------------------------------------------------------------
# Stage 7 Context Builder — 从 Stage 1-6 提取精简上下文
# ---------------------------------------------------------------------------


def _summarize_stage7_pages(pages: list[dict]) -> str:
    """将合并后的 pages 结构转换为精简文本"""
    lines = []
    for page in pages:
        page_name = page.get("name", "")
        route = page.get("route", "")
        components = []
        for sec in page.get("sections", []):
            for comp in sec.get("components", []):
                comp_name = comp.get("name", "")
                sel = comp.get("selected_option")
                style_name = sel.get("name", "") if sel else ""
                if comp_name:
                    parts = comp_name
                    if style_name:
                        parts += f" ({style_name})"
                    components.append(parts)
        comp_line = ", ".join(components) if components else "(无)"
        lines.append(f"  {page_name} {route} → {comp_line}")
    return "\n".join(lines)


def _extract_interactions_summary(pages: list[dict]) -> list[str]:
    """从合并数据中提取交互关键词"""
    keywords = set()
    interaction_type_map = {
        "carousel": "轮播切换", "slider": "滑动", "click": "点击展开",
        "hover": "悬停效果", "scroll": "滚动动画", "form": "表单验证",
        "pagination": "分页加载", "modal": "弹窗", "dropdown": "下拉菜单",
        "accordion": "折叠面板", "toggle": "开关切换", "validate": "输入校验",
        "autoplay": "自动播放", "filter": "筛选排序", "lazy": "懒加载",
        "tabs": "标签切换", "burger": "汉堡菜单", "sticky": "吸顶导航",
    }
    for page in pages:
        for sec in page.get("sections", []):
            for comp in sec.get("components", []):
                for ix in comp.get("interactions", []):
                    ix_type = ix.get("type", "").lower()
                    ix_name = ix.get("name", "")
                    for key, label in interaction_type_map.items():
                        if key in ix_type or key in ix_name.lower():
                            keywords.add(label)
                    # 如果没匹配到映射，用原始名称
                    if not any(key in ix_type for key in interaction_type_map):
                        label = ix_name or ix_type
                        if label:
                            keywords.add(label)
    return sorted(keywords)


def _extract_user_requirements(stage7_messages: list[dict]) -> str:
    """从 Stage 7 聊天记录中提取用户明确要求"""
    requirement_keywords = ["要求", "改成", "不要", "加", "去掉", "换", "用", "改成",
                            "必须是", "禁止", "用这个", "不用", "改为", "替换", "删除"]
    reqs = []
    for msg in stage7_messages:
        if msg.get("role") == "user":
            content = msg.get("content", "")
            # 包含需求关键词的消息
            if any(kw in content for kw in requirement_keywords):
                reqs.append(content)
    return "\n".join(f"- {r}" for r in reqs[-5:]) if reqs else "无特殊要求"


async def _build_stage7_context(db: AsyncSession, project_id: str) -> str:
    """从 Stage 1-7 数据中构建 Stage 7 代码生成的精简上下文

    输出结构化纯文本（~1-2KB），替代粗暴的 json.dumps(merged_data)。
    设计目标：
    1. 实体锚点置顶 — 项目名称/定位放在 LLM 注意力最高的位置
    2. 只取选定方案 — 丢弃 all_options，只留 selected_option
    3. 交互只取关键词 — "轮播图/表单校验/分页"，不取完整 JSON
    4. 聊天历史提取 — 只取含"要求/改成/不要"等关键词的用户发言
    """
    parts = []

    # ── Stage 1: 实体锚点（硬约束，最重要） ──
    stage1 = await _get_or_create_stage(db, project_id, 1)
    biz = stage1.output_data or {}
    site_name = biz.get("site_name", "")
    description = biz.get("description", "")
    project_type = biz.get("project_type", "")
    target_audience = biz.get("target_audience", "")
    industry = biz.get("industry", "")
    
    # 从 input_data 提取原始聊天记录（用户原始需求）
    chat_history = dict(stage1.input_data or {}).get("chat_history", [])
    original_requirement = biz.get("original_requirement", "")

    parts.append("=== 项目实体信息 ===")
    if site_name:
        parts.append(f"项目名称: {site_name}")
    if project_type:
        parts.append(f"项目类型: {project_type}")
    if industry:
        parts.append(f"行业领域: {industry}")
    if target_audience:
        parts.append(f"目标用户: {target_audience}")
    if description:
        parts.append(f"项目描述: {description}")
    
    # ── Stage 1 原始需求（聊天记录） ──
    if chat_history:
        parts.append("\n=== 用户原始需求（Stage 1 聊天记录） ===")
        # 提取用户发言中的关键需求（含"要求/改成/不要"等关键词）
        user_reqs_from_chat = _extract_user_requirements(chat_history)
        if user_reqs_from_chat:
            parts.append(user_reqs_from_chat)
        else:
            # 如果没有关键词，则直接展示前 3 条用户消息作为原始需求摘要
            user_msgs = [m.get("content", "")[:200] for m in chat_history if m.get("role") == "user"]
            for i, msg in enumerate(user_msgs[:3]):
                parts.append(f"用户需求 {i+1}: {msg}")
    elif original_requirement:
        parts.append(f"用户原始需求: {original_requirement}")

    # ── Stage 2: 技术栈 ──
    stage2 = await _get_or_create_stage(db, project_id, 2)
    tech = stage2.output_data or {}
    selected_tech_id = tech.get("selected_option_id", "")
    tech_options = tech.get("options", [])
    selected_tech = next((o for o in tech_options if o.get("id") == selected_tech_id), None)

    parts.append("\n=== 技术栈 ===")
    if selected_tech:
        tech_name = selected_tech.get("name", "")
        frontend = selected_tech.get("frontend_framework", "")
        backend = selected_tech.get("backend_framework", "")
        database = selected_tech.get("database", "")
        parts.append(f"技术选型: {tech_name}")
        if frontend:
            parts.append(f"前端框架: {frontend}")
        if backend:
            parts.append(f"后端框架: {backend}")
        if database:
            parts.append(f"数据库: {database}")
    else:
        parts.append("前端框架: Nuxt 3")

    # ── Stage 3+4: 页面结构 + 组件选择 ──
    merged = await _aggregate_stage_data(db, project_id)
    pages = merged.get("pages", [])

    if pages:
        parts.append("\n=== 页面结构 ===")
        parts.append(_summarize_stage7_pages(pages))

    # ── Stage 5: 视觉主题 ──
    global_styles = merged.get("global_styles", {})
    style_parts = []
    style_keys = [
        ("primary_color", "主色"), ("secondary_color", "辅助色"),
        ("background_color", "背景色"), ("text_color", "文字色"),
        ("heading_color", "标题色"), ("font_family", "字体"),
        ("border_radius", "圆角"), ("section_padding_y", "区块间距"),
    ]
    for key, label in style_keys:
        val = global_styles.get(key, "")
        if val:
            style_parts.append(f"{label}: {val}")

    if style_parts:
        parts.append("\n=== 视觉主题 ===")
        parts.extend(style_parts)

    # ── Stage 6: 交互功能 ──
    interactions = _extract_interactions_summary(pages)
    if interactions:
        parts.append("\n=== 交互功能 ===")
        parts.extend(f"- {ix}" for ix in interactions)

    # ── Stage 7 聊天: 用户要求 ──
    stage7 = await _get_or_create_stage(db, project_id, 7)
    chat_messages = stage7.output_data.get("messages", []) if stage7.output_data else []
    user_reqs = _extract_user_requirements(chat_messages)
    parts.append("\n=== 用户要求 ===")
    parts.append(user_reqs)

    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Stage 7 Endpoints
# ---------------------------------------------------------------------------

@router.get("/7", response_model=Stage7Output)
async def get_stage7(project_id: str, db: AsyncSession = Depends(get_db)):
    """获取 Stage 7 部署/构建状态"""
    stage7 = await _get_or_create_stage(db, project_id, 7)
    status_info = _check_stage7_status(project_id)
    messages = stage7.output_data.get("messages", []) if stage7.output_data else []
    return Stage7Output(
        project_id=project_id,
        stage_number=7,
        status=stage7.status,
        generated=status_info["generated"],
        built=status_info["built"],
        preview_url=status_info["preview_url"],
        generated_files=status_info["generated_files"],
        last_build_log=status_info["last_build_log"],
        messages=messages,
    )


# @router.post("/7/generate", response_model=Stage7GenerateResponse) [moved to async]
async def stage7_generate(project_id: str, db: AsyncSession = Depends(get_db)):
    """根据 Stage 3-6 数据，调用 CodeAgent 生成真实可运行的 Nuxt 3 项目代码"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage7_context = await _build_stage7_context(db, project_id)
    if not stage7_context:
        raise HTTPException(status_code=400, detail="No project context available from Stage 1-6")

    # 获取 Stage 2 技术栈信息
    stage2 = await _get_or_create_stage(db, project_id, 2)
    tech_stack = stage2.output_data.get("selected_option_id") if stage2.output_data else None

    # 获取工作区已有文件列表
    from app.core.workspace import list_project_files
    existing_files = list_project_files(project_id)
    files_section = "尚未生成任何文件，需要完整创建。" if not existing_files else "\n".join(f"- {f}" for f in existing_files[:20])

    system_prompt = """你是一位资深的前端开发专家。请严格按以下步骤执行，每个步骤必须调用对应工具：

【强制工作流】

⚠️ 【路径规则】所有文件必须写入 generated/ 子目录下。

步骤 1: 调用 list_files 查看工作区现有文件，了解当前状态

步骤 2-6: 按顺序使用 write_file 写入以下核心文件：
  - generated/package.json (Nuxt 3 + Vue 3 + Tailwind CSS 依赖)
  - generated/nuxt.config.ts (基本配置)
  - generated/tailwind.config.js (颜色配置基于 style 数据)
  - generated/assets/css/main.css (Tailwind 引入)
  - generated/layouts/default.vue (通用布局，包含导航和页脚)

步骤 7: 根据项目上下文的页面结构，使用 write_file 为每个页面写入 generated/pages/*.vue 文件

步骤 8: 使用 list_files 确认所有文件已写入

步骤 9: 使用 read_file 读取 generated/pages/index.vue，确认内容完整且符合设计要求

步骤 10: 进入 generated/ 目录后执行 "npm install" 安装依赖

【强制约束】
1. 所有文案必须使用项目上下文中的项目名称和描述，禁止虚构任何名称
2. 配色必须使用上下文中的颜色值
3. 页面结构必须与上下文中的页面列表一致
4. 使用 Tailwind CSS 进行样式编写

每完成一个步骤，继续执行下一个步骤。全部完成后回复"代码生成完成"。"""

    user_prompt = (
        f"请开始生成项目代码。\n\n"
        f"技术栈选型 ID: {tech_stack}\n\n"
        f"【项目上下文】\n{stage7_context}\n\n"
        f"【已生成文件】\n{files_section}\n"
    )

    try:
        from app.agent.code_agent import run_code_agent
        provider = await _get_provider_for_user(db, project.owner_id)
        agent_result = await run_code_agent(
            system_prompt=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
            project_id=project_id,
            max_iterations=20,
            max_tokens=8192,
            temperature=0.1,
            provider=provider,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CodeAgent failed: {str(e)}")

    # 更新状态
    output = dict(stage7.output_data or {})
    output["generated"] = True
    output["agent_reply"] = agent_result["reply"]
    output["tool_calls"] = agent_result["tool_calls"]
    stage7.output_data = output
    stage7.status = "completed"
    await db.commit()
    await db.refresh(stage7)

    # 获取最新文件列表
    from app.core.workspace import list_project_files
    files = list_project_files(project_id)
    files = [f for f in files if not f.startswith(("node_modules/", ".nuxt/", ".output/"))]

    return Stage7GenerateResponse(
        generated_files=files,
        message="代码生成任务已完成",
        agent_reply=agent_result["reply"],
        tool_calls=agent_result["tool_calls"],
    )


@router.post("/7/chat", response_model=Stage7ChatResponse)
async def stage7_chat(
    project_id: str,
    request: Stage7ChatRequest,
    current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db),
):
    """与 AI 讨论代码生成、构建和部署事宜 — 纯对话，不执行代码修改"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    provider = await _get_provider_for_user(db, current_user.id)
    stage7 = await _get_or_create_stage(db, project_id, 7)
    output = dict(stage7.output_data or {})
    messages = output.get("messages", [])
    messages.append({"role": "user", "content": request.message})

    is_generating = stage7.status == "processing"

    if is_generating:
        # ── 状态 2：生成中 — 固定回复，不调 API ──
        reply = "代码正在生成中，请稍后查看结果。你的修改意见已记录，生成完成后可在聊天中继续讨论。"

    else:
        # ── 状态 1/3：生成前或生成后 — 纯对话 ──
        system_prompt = (
            "你是一位资深的前端开发专家和 DevOps 工程师。用户正在进行网站开发、构建或部署。"
            "请专注于**网站开发、构建、预览和部署**相关的讨论（如代码结构、页面组件、样式调整、Nuxt/Vue/React、Vercel部署等）。"
            "如果用户提出与网站开发无关的问题，请温和地引导他回到主题。"
            "如果用户提出了具体的修改需求，请简要说明这些需求可以如何实现，"
            "并引导用户点击「本地修改」按钮来执行代码修改。"
            "注意：你只是一个顾问，不要声称已经修改了代码。"
        )
        ai_messages = [{"role": "system", "content": system_prompt}]
        ai_messages.extend(messages)
        try:
            reply = await provider.chat(messages=ai_messages, stream=False, max_tokens=1024)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"AI chat failed: {str(e)}")

    messages.append({"role": "assistant", "content": reply})
    output["messages"] = messages
    stage7.output_data = output
    await db.commit()
    await db.refresh(stage7)

    return Stage7ChatResponse(reply=reply, messages=messages)


@router.post("/7/chat/stream")
async def stage7_chat_stream(
    project_id: str,
    request: Stage7ChatRequest,
    current_user: User = Depends(get_current_user_required), db: AsyncSession = Depends(get_db),
):
    """与 AI 讨论代码生成、构建和部署事宜 — SSE 流式输出"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    provider = await _get_provider_for_user(db, current_user.id)
    stage7 = await _get_or_create_stage(db, project_id, 7)
    output = dict(stage7.output_data or {})
    messages = output.get("messages", [])
    messages.append({"role": "user", "content": request.message})

    is_generating = stage7.status == "processing"

    if is_generating:
        # 生成中，直接返回固定回复（不走流式）
        reply = "代码正在生成中，请稍后查看结果。你的修改意见已记录，生成完成后可在聊天中继续讨论。"
        messages.append({"role": "assistant", "content": reply})
        output["messages"] = messages
        stage7.output_data = output
        await db.commit()

        async def immediate_generator() -> AsyncGenerator[str, None]:
            yield f"data: {json.dumps({'delta': reply}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'done': True, 'reply': reply}, ensure_ascii=False)}\n\n"

        return StreamingResponse(immediate_generator(), media_type="text/event-stream")

    system_prompt = (
        "你是一位资深的前端开发专家和 DevOps 工程师。用户正在进行网站开发、构建或部署。"
        "请专注于**网站开发、构建、预览和部署**相关的讨论（如代码结构、页面组件、样式调整、Nuxt/Vue/React、Vercel部署等）。"
        "如果用户提出与网站开发无关的问题，请温和地引导他回到主题。"
        "如果用户提出了具体的修改需求，请简要说明这些需求可以如何实现，"
        "并引导用户点击「本地修改」按钮来执行代码修改。"
        "注意：你只是一个顾问，不要声称已经修改了代码。"
    )
    ai_messages = [{"role": "system", "content": system_prompt}]
    ai_messages.extend(messages)

    async def event_generator() -> AsyncGenerator[str, None]:
        full_reply = ""
        try:
            stream = await provider.chat(messages=ai_messages, stream=True, max_tokens=1024)
            async for chunk in stream:
                full_reply += chunk
                yield f"data: {json.dumps({'delta': chunk}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
            return

        messages.append({"role": "assistant", "content": full_reply})
        output["messages"] = messages
        stage7.output_data = output
        await db.commit()

        # 判断用户是否在提出修改需求，只有此时才提示点击"本地修改"
        modify_keywords = ["修改", "改一下", "改成", "增加", "添加", "删除", "移除", "调整", "优化", "修复", "bug", "错误", "换", "变", "颜色", "字体", "布局", "样式"]
        has_modify_intent = any(kw in request.message for kw in modify_keywords)

        if has_modify_intent:
            modify_hint = "\n\n💡 需求已记录，请点击聊天区下方的「本地修改」按钮，AI 将执行代码修改。"
            yield f"data: {json.dumps({'delta': modify_hint}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'done': True, 'reply': full_reply + modify_hint}, ensure_ascii=False)}\n\n"
        else:
            yield f"data: {json.dumps({'done': True, 'reply': full_reply}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


class Stage7ModifyResponse(BaseModel):
    reply: str

class Stage7ModifyRequest(BaseModel):
    messages: Optional[list] = None


@router.post("/7/modify", response_model=Stage7ModifyResponse)
async def stage7_modify(
    project_id: str,
    request: Stage7ModifyRequest = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """根据 Stage 7 聊天历史，执行增量代码修改"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # 检查是否已生成代码（兼容旧版根目录和新版 generated/ 目录）
    from app.core.workspace import get_project_dir, list_project_files
    project_dir = get_project_dir(project_id)
    has_generated = (
        (project_dir / "generated" / "package.json").exists()  # 新版
        or (project_dir / "package.json").exists()              # 旧版（根目录）
    )
    if not has_generated:
        raise HTTPException(status_code=400, detail="请先完成代码生成")

    # 提取聊天历史中的最近一次对话（用户需求 + AI回复）
    stage7 = await _get_or_create_stage(db, project_id, 7)
    
    # 优先使用前端传入的 messages（防止 SSE 落库延迟/失败）
    frontend_messages = request.messages if request and request.messages else None
    
    print(f"[STAGE7_MODIFY] Received {len(frontend_messages) if frontend_messages else 0} messages from frontend", flush=True)
    if frontend_messages:
        last_msg = frontend_messages[-1]
        print(f"[STAGE7_MODIFY] Last msg role: {last_msg.get('role')}, content snippet: {str(last_msg.get('content', ''))[:50]}...", flush=True)
    
    if frontend_messages:
        chat_messages = frontend_messages
        # 如果前端消息多于数据库，尝试落库
        db_messages = stage7.output_data.get("messages", []) if stage7.output_data else []
        if len(chat_messages) > len(db_messages):
            try:
                output = dict(stage7.output_data or {})
                output["messages"] = chat_messages
                stage7.output_data = output
                await db.commit()
                print("[STAGE7_MODIFY] Synced frontend messages to DB")
            except Exception:
                await db.rollback()
    else:
        chat_messages = stage7.output_data.get("messages", []) if stage7.output_data else []

    # 获取最后 2 条消息（通常是 User + Assistant）
    recent_messages = chat_messages[-2:] if len(chat_messages) >= 2 else chat_messages
    
    # 构建上下文文本
    context_text = "【聊天上下文】\n"
    for msg in recent_messages:
        role = "用户" if msg.get("role") == "user" else "AI分析"
        content = msg.get("content", "")
        if content:
            context_text += f"{role}: {content}\n"

    if not context_text.strip():
        return Stage7ModifyResponse(reply="聊天区暂无内容，请先在聊天中提出你的需求。")

    # 提取具体的修改需求（优先从用户最后一条消息中提取）
    user_messages = [m["content"] for m in chat_messages if m.get("role") == "user"]
    requirements_text = user_messages[-1] if user_messages else "参考聊天记录进行修改"

    # 构建项目上下文
    stage7_context = await _build_stage7_context(db, project_id)
    existing_files = list_project_files(project_id)
    files_list = "\n".join(f"- {f}" for f in existing_files[:30]) if existing_files else "(无)"

    from app.agent.code_agent import run_code_agent

    # 检测文件路径格式：新版用 generated/ 前缀，旧版用根目录
    has_generated_dir = (project_dir / "generated" / "package.json").exists()
    path_prefix = "generated/" if has_generated_dir else ""
    pages_dir = f"{path_prefix}pages/" if has_generated_dir else "pages/"

    system_prompt = (
        f"你是前端代码修改专家。用户已有生成好的项目，现在通过聊天历史提出修改意见。\n\n"
        f"【重要】执行步骤（必须严格遵守）：\n"
        f"第1步：先用 list_files 查看项目结构\n"
        f"第2步：用 read_file 读取需要修改的文件内容\n"
        f"第3步：用 write_file 执行修改\n"
        f"第4步：所有修改完成后，回复修改摘要\n"
        f"⚠️ 禁止在前 3 步中直接回复文字，必须先调用工具完成实际操作。\n\n"
        f"【项目上下文】\n{stage7_context}\n\n"
        f"【现有文件】\n{files_list}\n\n"
        f"【聊天上下文】（包含用户的最新需求和 AI 的初步分析）\n{context_text}\n\n"
        f"【核心需求】\n{requirements_text}\n\n"
        f"【文件路径规则】当前项目使用 {'generated/' if has_generated_dir else '根目录'} 路径格式。\n"
        f"  修改文件时必须使用与现有文件相同的路径前缀（{'generated/' if has_generated_dir else '无前缀'}）。\n\n"
        f"【修改规则】\n"
        f"1. 使用 write_file 工具修改对应文件，不要重新生成整个项目\n"
        f"2. 如果是样式修改，优先改 {path_prefix}tailwind.config.js 或 {path_prefix}assets/css/main.css\n"
        f"3. 如果是页面内容修改，改对应的 {pages_dir}*.vue 文件\n"
        f"4. 新增页面时，确保路径前缀与现有项目一致\n"
        f"5. 修改完成后简要说明改了哪些文件\n"
        f"6. 如果需求不明确，回复说明无法修改\n\n"
        f"完成后回复修改摘要。"
    )

    provider = await _get_provider_for_user(db, current_user.id)

    try:
        agent_result = await run_code_agent(
            system_prompt=system_prompt,
            messages=[{"role": "user", "content": "请根据上述修改需求，执行代码修改。"}],
            project_id=project_id,
            max_iterations=30,
            max_tokens=16384,
            provider=provider,
        )
        reply = agent_result.get("reply", "修改完成")
    except Exception as e:
        reply = f"修改过程出错: {str(e)}"

    return Stage7ModifyResponse(reply=reply)


@router.post("/7/build", response_model=Stage7BuildResponse)
async def stage7_build(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """执行本地构建：npm install + nuxi generate"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    from app.core.builder import full_build

    # 获取 Stage 2 技术栈信息
    stage2 = await _get_or_create_stage(db, project_id, 2)
    stage2_output = dict(stage2.output_data or {})
    selected = stage2_output.get("selected_option", {})
    frontend_fw = selected.get("frontend_framework", "")
    backend_fw = selected.get("backend_framework", "")

    # 映射技术栈到 builder 的 tech_stack 标识
    tech_stack = None
    if "Next" in frontend_fw or "next" in str(selected.get("id", "")).lower():
        tech_stack = "nextjs"
    elif "Astro" in frontend_fw or "astro" in str(selected.get("id", "")).lower():
        tech_stack = "astro"
    elif "Nuxt" in frontend_fw:
        if backend_fw and backend_fw != "none":
            tech_stack = "nuxt-fullstack"
        else:
            tech_stack = "nuxt-static"

    build_result = await full_build(project_id, tech_stack=tech_stack)
    success = build_result.get("success", False)

    stage7 = await _get_or_create_stage(db, project_id, 7)
    output = dict(stage7.output_data or {})
    output["last_build"] = {
        "success": success,
        "stage": "build" if success else "build_failed",
        "stdout": build_result.get("stdout", ""),
        "stderr": build_result.get("stderr", ""),
    }
    stage7.output_data = output
    await db.commit()

    return Stage7BuildResponse(
        success=success,
        stage="build" if success else "build_failed",
        stdout=build_result.get("stdout", ""),
        stderr=build_result.get("stderr", ""),
    )


@router.post("/7/preview", response_model=Stage7PreviewResponse)
async def stage7_preview(project_id: str, db: AsyncSession = Depends(get_db)):
    """启动预览服务器"""
    from app.core.preview import start_preview

    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    try:
        preview_info = await start_preview(project_id)
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

    # 保存预览 URL 到 stage7
    stage7 = await _get_or_create_stage(db, project_id, 7)
    output = dict(stage7.output_data or {})
    output["preview_url"] = preview_info.get("url")
    stage7.output_data = output
    await db.commit()

    return Stage7PreviewResponse(**preview_info)


@router.post("/7/stop-preview", response_model=Stage7StopPreviewResponse)
async def stage7_stop_preview(project_id: str, db: AsyncSession = Depends(get_db)):
    """停止预览服务器"""
    from app.core.preview import stop_preview

    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stop_result = await stop_preview(project_id)
    return Stage7StopPreviewResponse(
        project_id=stop_result["project_id"],
        stopped=stop_result["stopped"],
        message=stop_result.get("message", ""),
    )


@router.post("/7/save", response_model=Stage7SaveResponse)
async def stage7_save(project_id: str, db: AsyncSession = Depends(get_db)):
    """保存并确认完成 Stage 7"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage7 = await _get_or_create_stage(db, project_id, 7)
    stage7.status = "completed"
    await db.commit()
    await db.refresh(stage7)

    if project.current_stage < 7:
        project.current_stage = 7
        await db.commit()

    return Stage7SaveResponse(message="部署配置已保存")


@router.post("/7/download")
async def stage7_download(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """下载项目代码 zip 包（包含源码 + README + dist，不含 node_modules）"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    import zipfile
    import io
    from fastapi.responses import StreamingResponse
    from app.core.workspace import get_project_dir

    project_dir = get_project_dir(project_id)
    if not project_dir.exists():
        raise HTTPException(status_code=404, detail="Project files not found")

    # 创建 zip 内存流
    buf = io.BytesIO()
    # 始终排除的目录
    exclude_dirs = {"node_modules", ".git", ".nuxt"}
    # 从 builder.py 导入技术栈检测
    from app.core.builder import _detect_tech_stack
    tech_stack = _detect_tech_stack(project_id)
    is_fullstack = tech_stack in ("nuxt-fullstack", "nextjs")

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in project_dir.rglob("*"):
            if not file_path.is_file():
                continue
            rel_parts = file_path.relative_to(project_dir).parts

            # 排除通用目录
            if any(p in exclude_dirs for p in rel_parts):
                continue

            # 精细控制 .output 内容
            if ".output" in rel_parts:
                # 静态网站：只保留 public
                # 全栈网站：保留 public + server
                if is_fullstack:
                    if not any(p in ("public", "server") for p in rel_parts):
                        continue
                else:
                    if "public" not in rel_parts:
                        continue

            arcname = str(file_path.relative_to(project_dir))
            zf.write(file_path, arcname)

        # 如果没有 README.md，生成一个
        readme_path = project_dir / "README.md"
        if not readme_path.exists():
            prisma_section = "```bash\nnpx prisma db push\nnpx prisma db seed\n```\n\n" if is_fullstack else ""
            readme_content = (
                f"# {project.name or 'AIWebGen Project'}\n\n"
                f"生成时间: {project.created_at.strftime('%Y-%m-%d') if hasattr(project, 'created_at') and project.created_at else 'N/A'}\n\n"
                "## 快速开始\n\n"
                "```bash\n"
                "npm install\n"
                "```\n\n"
                f"{prisma_section}"
                "```bash\n"
                "npm run dev\n"
                "```\n\n"
                "## 构建\n\n"
                "```bash\n"
                "npm run build\n"
                "```\n"
            )
            zf.writestr("README.md", readme_content)

    buf.seek(0)
    import re
    # 使用 re.ASCII 确保 \w 只匹配 [a-zA-Z0-9_]，中文字符会被替换
    safe_name = re.sub(r"[^\w\-_]", "_", (project.name or "project"), flags=re.ASCII)
    if not safe_name.strip("_"):
        safe_name = "project"
    filename = f"{safe_name}-{project_id[:8]}.zip"

    # RFC 5987: 使用 filename* 支持 UTF-8 非 ASCII 字符
    from urllib.parse import quote
    encoded_filename = quote(filename)
    content_disposition = f"attachment; filename=\"{safe_name}.zip\"; filename*=UTF-8''{encoded_filename}"

    try:
        return StreamingResponse(
            buf,
            media_type="application/zip",
            headers={"Content-Disposition": content_disposition},
        )
    except Exception as e:
        import traceback
        error_detail = f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}"
        print(f"[DOWNLOAD ERROR] {error_detail}")
        raise HTTPException(status_code=500, detail=error_detail[:500])


class PushRepositoryRequest(BaseModel):
    token: str
    remote_url: str

class PushLogItem(BaseModel):
    step: str
    status: str  # ok, error, skipped
    msg: str

class PushRepositoryResponse(BaseModel):
    success: bool
    logs: list[PushLogItem]
    final_msg: str = ""

@router.post("/7/push", response_model=PushRepositoryResponse)
async def stage7_push_repository(
    project_id: str,
    req: PushRepositoryRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """推送项目代码至云端 Git 仓库"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    from app.core.git import init_repo, set_remote, commit_all, push_to_remote

    logs = []
    # Step 1: Init
    r = await init_repo(project_id)
    logs.append(PushLogItem(**r, step="初始化代码库"))
    if r["status"] == "error":
        return PushRepositoryResponse(success=False, logs=logs, final_msg=r["msg"])

    # Step 2: Remote
    r = await set_remote(project_id, req.remote_url)
    logs.append(PushLogItem(**r, step="配置远程仓库"))
    if r["status"] == "error":
        return PushRepositoryResponse(success=False, logs=logs, final_msg=r["msg"])

    # Step 3: Commit
    r = await commit_all(project_id)
    logs.append(PushLogItem(**r, step="提交代码更改"))
    if r["status"] == "error":
        return PushRepositoryResponse(success=False, logs=logs, final_msg=r["msg"])

    # Step 4: Push
    r = await push_to_remote(project_id, req.remote_url, req.token)
    logs.append(PushLogItem(**r, step="推送至云端"))
    if r["status"] == "error":
        return PushRepositoryResponse(success=False, logs=logs, final_msg=r["msg"])

    return PushRepositoryResponse(success=True, logs=logs, final_msg="✅ 推送成功！代码已同步至云端仓库。")
