"""
异步任务化的 Stage generate 接口
用于覆盖 stages.py 中原有的同步 generate 接口，解决 AI 调用超时问题。
"""

import json
import os
import re
import time
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.stages import (
    _get_or_create_stage,
    _extract_json_from_reply,
    _aggregate_stage_data,
    _build_stage7_context,
    Project,
)
from app.core.tasks import task_manager
from app.core.workspace import get_project_dir
from app.database import AsyncSessionLocal, get_db
from app.dependencies import get_current_user_required
from app.models import User

router = APIRouter()


def _repair_json(reply: str) -> str:
    """递归修复截断的 JSON：逐步截断尾部直到 JSON 合法。
    
    修复策略：
    1. 先尝试简单的尾部补全（补括号、去掉未完键值对）
    2. 若仍然失败，从尾部逐字符截断尝试（步进 1，确保不跳过正确切分点）
    3. 所有修复都失败时返回空对象 "{}"，避免下游拿到非法 JSON 崩溃
    """
    import json

    # 快速路径：如果已经是合法 JSON，直接返回
    try:
        json.loads(reply)
        return reply
    except json.JSONDecodeError:
        pass

    # 第一轮：简单修复（去掉未完的字符串、补括号、去掉末尾逗号）
    fixed = reply
    fixed = re.sub(r':\s*"[^"]*$', ': null', fixed)
    fixed = re.sub(r'(?<![\\\\])"([^"]*)$', '', fixed)
    fixed = re.sub(r',\s*"[^"]*":\s*$', '', fixed)
    if fixed.startswith("[") and not fixed.endswith("]"):
        fixed = fixed + "]"
    elif fixed.startswith("{") and not fixed.endswith("}"):
        fixed = fixed + "}"
    fixed = re.sub(r',\s*([\]}])', r'\1', fixed)

    try:
        json.loads(fixed)
        return fixed
    except json.JSONDecodeError:
        pass

    # 第二轮：从尾部逐字符截断尝试（步进 1，精确寻找最长合法前缀）
    # 从短到长尝试，保证找到的是最长可解析前缀
    for cut_length in range(1, min(500, len(fixed))):
        truncated = fixed[:-cut_length]
        truncated = re.sub(r':\s*"[^"]*$', ': null', truncated)
        truncated = re.sub(r'(?<![\\\\])"([^"]*)$', '', truncated)
        truncated = re.sub(r',\s*"[^"]*":\s*$', '', truncated)
        if truncated.startswith("[") and not truncated.endswith("]"):
            truncated = truncated + "]"
        elif truncated.startswith("{") and not truncated.endswith("}"):
            truncated = truncated + "}"
        truncated = re.sub(r',\s*([\]}])', r'\1', truncated)
        try:
            json.loads(truncated)
            return truncated
        except json.JSONDecodeError:
            continue

    # 所有修复都失败：返回空对象，避免下游拿到非法 JSON
    return "{}"


class AsyncGenerateResponse(BaseModel):
    task_id: str


@router.post("/3/generate", response_model=AsyncGenerateResponse)
async def stage3_generate_async(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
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

    async def _do_generate():
        async with AsyncSessionLocal() as task_db:
            stage1 = await _get_or_create_stage(task_db, project_id, 1)
            stage2 = await _get_or_create_stage(task_db, project_id, 2)

            selected_option_id = stage2.output_data["selected_option_id"]
            selected_option = next(
                (opt for opt in stage2.output_data.get("options", [])
                 if opt.get("id") == selected_option_id),
                None,
            )

            requirement_json = json.dumps(stage1.output_data, ensure_ascii=False, indent=2)
            tech_stack_json = json.dumps(selected_option, ensure_ascii=False, indent=2) if selected_option else "{}"

            from app.core.workspace import safe_write, ensure_project_dir
            ensure_project_dir(project_id)

            # 获取用户的 AI 配置
            from app.api.v1.endpoints.stages import _get_provider_for_user
            provider = await _get_provider_for_user(task_db, current_user.id)

            from app.agent.stage_agent import run_stage_agent
            tech_name = selected_option.get('name', '该技术栈') if selected_option else '该技术栈'
            
            # 分段构建 prompt，避免 f-string 嵌套问题
            prompt_parts = [
                "请根据以下需求和技术栈，生成 3 种页面结构方案：\n",
                f"## 需求分析结果\n{requirement_json}\n\n",
                f"## 选定的技术栈\n{tech_stack_json}\n\n",
                "要求：\n",
                "1. 每个方案包含：方案ID（如 opt-1）、方案名称、描述、页面列表\n",
                "2. 每个页面需包含：name（页面名称）、route（路由路径）、components（组件列表）\n",
                f"3. 页面结构要简洁清晰，适合 {tech_name} 的特性\n",
                "4. 生成 3 个 HTML 预览文件，文件名分别为 artifacts/preview-stage3-opt-1.html, artifacts/preview-stage3-opt-2.html, artifacts/preview-stage3-opt-3.html，使用 Tailwind CDN\n",
                f"5. **使用 write_file 工具将完整 JSON 方案写入 artifacts/stage3_page_structure.json 文件**\n\n",
                "JSON 格式示例：{\"options\": [{\"id\": \"opt-1\", \"name\": \"方案名称\", \"description\": \"描述\", \"pages\": [{\"name\": \"首页\", \"route\": \"/\", \"components\": []}]}]}\n\n",
                "请确保 JSON 完整且格式正确，避免截断。必须先调用 write_file 写入 JSON 文件再回复。",
            ]
            user_message = "".join(prompt_parts)

            result = await run_stage_agent(
                stage=3,
                project_id=project_id,
                user_message=user_message,
                provider=provider,
            )

            # 调试：检查 result 类型
            print(f"[DEBUG] result type: {type(result)}")
            print(f"[DEBUG] result: {result}")

            reply = result.get("reply", "") if isinstance(result, dict) else ""
            tool_calls = result.get("tool_calls", []) if isinstance(result, dict) else []

            # 调试：检查 tool_calls 内容
            for i, tc in enumerate(tool_calls):
                print(f"[DEBUG] tool_call {i}: type={type(tc)}, name={tc.get('name') if isinstance(tc, dict) else 'N/A'}")

            # 从 tool_calls 中提取 write_file 的 JSON 文件内容
            options_json = None
            for tc in tool_calls:
                if tc.get("name") == "write_file":
                    path = tc.get("arguments", {}).get("path", "")
                    # 从 arguments.content 获取写入的内容（这才是 JSON 数据）
                    content = tc.get("arguments", {}).get("content", "")
                    if "stage3_page_structure.json" in path and content and "{" in content:
                        try:
                            options_json = json.loads(content)
                            print(f"[DEBUG] 成功从 write_file arguments 解析 JSON: {len(options_json.get('options', []))} 个方案")
                            break
                        except json.JSONDecodeError:
                            repaired = _repair_json(content)
                            try:
                                options_json = json.loads(repaired)
                                print(f"[DEBUG] 成功从修复后的 JSON 解析: {len(options_json.get('options', []))} 个方案")
                                break
                            except json.JSONDecodeError:
                                print(f"[DEBUG] JSON 解析失败，尝试 repair")

            if not options_json:
                extracted = _extract_json_from_reply(reply)
                if extracted:
                    try:
                        options_json = json.loads(extracted)
                    except json.JSONDecodeError:
                        repaired = _repair_json(extracted)
                        try:
                            options_json = json.loads(repaired)
                        except json.JSONDecodeError:
                            pass

            if not options_json:
                options_json = {"options": []}

            # 写入 stage 状态（默认选中第一个方案）
            options = options_json.get("options", [])
            selected = options[0] if options else None
            stage3 = await _get_or_create_stage(task_db, project_id, 3)
            stage3.output_data = {
                "options": options,
                "selected_option_id": selected.get("id") if selected else None,
                "pages": selected.get("pages", []) if selected else [],
                "layouts": selected.get("layouts", []) if selected else [],
            }
            stage3.status = "completed"
            await task_db.commit()

            return {
                "reply": reply,
                "options": options,
            }

    task_id = await task_manager.create_task(_do_generate)
    return AsyncGenerateResponse(task_id=task_id)


@router.post("/4/generate", response_model=AsyncGenerateResponse)
async def stage4_generate_async(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """Stage 4 分步生成：逐个组件生成样式选项"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage3 = await _get_or_create_stage(db, project_id, 3)
    if not stage3.output_data.get("selected_option_id"):
        raise HTTPException(status_code=400, detail="Stage 3 页面结构方案尚未确认")

    async def _do_generate():
        async with AsyncSessionLocal() as task_db:
            from app.core.workspace import ensure_project_dir
            ensure_project_dir(project_id)
            
            from app.api.v1.endpoints.stages import _get_provider_for_user
            provider = await _get_provider_for_user(task_db, current_user.id)
            
            # Step 1: 从 Stage 3 提取组件清单
            stage3 = await _get_or_create_stage(task_db, project_id, 3)
            selected_option_id = stage3.output_data.get("selected_option_id")
            selected_option = next(
                (opt for opt in stage3.output_data.get("options", [])
                 if opt.get("id") == selected_option_id),
                None,
            )
            
            if not selected_option:
                return {"reply": "Stage 3 未找到选定方案", "components": []}
            
            # 提取所有页面的组件（去重）
            all_components = set()
            for page in selected_option.get("pages", []):
                for comp in page.get("components", []):
                    all_components.add(comp)
            
            components_list = sorted(list(all_components))
            print(f"[DEBUG] Stage4: 提取到 {len(components_list)} 个组件: {components_list}")
            
            # 读取项目业务信息
            stage1 = await _get_or_create_stage(task_db, project_id, 1)
            business_info = stage1.output_data.get("business_info", {}) if stage1.output_data else {}
            site_name = business_info.get("site_name", "网站")
            slogan = business_info.get("slogan", "欢迎访问")
            project_type = stage1.output_data.get("project_type", "网站") if stage1.output_data else "网站"
            
            # Step 2: 批量生成组件样式选项 + 预览 HTML
            from app.agent.code_agent import run_code_agent
            
            import time
            start = time.time()
            
            # 构建批量生成 prompt
            components_json_template = json.dumps(components_list, ensure_ascii=False)
            total_previews = len(components_list) * 2
            
            batch_prompt = f"""你是前端组件设计专家。
任务：批量生成所有组件的样式选项，包括 JSON 数据和预览 HTML。

组件列表：{components_json_template}

项目信息：
- 网站名称：{site_name}
- Slogan：{slogan}
- 项目类型：{project_type}

输出要求：
1. 先使用 write_file 工具写入汇总 JSON 文件：artifacts/components/_all_components.json
2. JSON 格式：
{{
  "components": [
    {{
      "name": "组件名",
      "options": [
        {{"id": "opt-1", "name": "样式名称", "description": "功能描述", "preview_file": "artifacts/preview-组件名-opt-1.html"}},
        {{"id": "opt-2", "name": "样式名称", "description": "功能描述", "preview_file": "artifacts/preview-组件名-opt-2.html"}}
      ]
    }}
  ]
}}
3. 每个组件生成 2 个样式选项
4. 为每个组件每个样式生成预览 HTML 文件：
   - 文件路径：artifacts/preview-组件名-opt-1.html 和 artifacts/preview-组件名-opt-2.html
   - 使用 Tailwind CSS CDN
   - 内容基于项目信息填充真实文案（网站名称、Slogan等）
   - 预览要体现组件的差异化样式特点，简洁精炼
5. 为了提高效率，请在每次 tool_call 中同时写入多个 HTML 文件（一次写3-5个），不要一次只写一个
6. 完成后回复"已完成"

重要：必须调用 write_file 写入 JSON 文件和所有预览 HTML 文件（共 {total_previews} 个 HTML）。
"""
            
            result = await run_code_agent(
                system_prompt=batch_prompt,
                messages=[{"role": "user", "content": "请批量生成所有组件的样式选项和预览HTML"}],
                project_id=project_id,
                max_iterations=60,
                max_tokens=16384,
                provider=provider,
            )
            
            elapsed = time.time() - start
            total_time = elapsed
            print(f"[DEBUG] Stage4: 批量生成完成，耗时 {elapsed:.1f}s")
            
            # 解析批量结果
            component_options = {}
            all_components_data = None
            
            for tc in result.get("tool_calls", []):
                if tc.get("name") == "write_file":
                    args = tc.get("arguments", {})
                    if isinstance(args, dict):
                        content = args.get("content", "")
                        if content and "{" in content:
                            try:
                                all_components_data = json.loads(content)
                                break
                            except json.JSONDecodeError:
                                repaired = _repair_json(content)
                                try:
                                    all_components_data = json.loads(repaired)
                                    break
                                except json.JSONDecodeError:
                                    pass
            
            # 从批量结果提取各组件选项
            if all_components_data and "components" in all_components_data:
                for comp_data in all_components_data.get("components", []):
                    comp_name = comp_data.get("name")
                    if comp_name:
                        component_options[comp_name] = comp_data.get("options", [
                            {"id": "opt-1", "name": "默认样式", "description": f"{comp_name} 的标准实现"}
                        ])
            
            # 补充缺失组件
            for comp_name in components_list:
                if comp_name not in component_options:
                    component_options[comp_name] = [
                        {"id": "opt-1", "name": "默认样式", "description": f"{comp_name} 的标准实现"},
                    ]
            
            # Step 3: 汇总并保存
            output_data = {
                "components": [
                    {
                        "name": comp_name,
                        "options": opts,
                        "selected_option_id": None,
                    }
                    for comp_name, opts in component_options.items()
                ],
            }
            
            stage4 = await _get_or_create_stage(task_db, project_id, 4)
            stage4.output_data = output_data
            stage4.status = "completed"
            await task_db.commit()
            
            reply = f"已完成 {len(components_list)} 个组件的样式生成，总耗时 {total_time:.1f}s"
            
            return {
                "reply": reply,
                "components": output_data["components"],
            }

    task_id = await task_manager.create_task(_do_generate)
    return AsyncGenerateResponse(task_id=task_id)


@router.post("/5/generate", response_model=AsyncGenerateResponse)
async def stage5_generate_async(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """Stage 5: 样式配色 - 轻量生成"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage4 = await _get_or_create_stage(db, project_id, 4)
    # Stage 4 的数据结构是 {"components": [...]}，顶层没有 selected_option_id
    # 弱化验证：只检查 Stage 4 是否完成且有 components 数据
    if not stage4.output_data or not stage4.output_data.get("components"):
        raise HTTPException(status_code=400, detail="Stage 4 组件样式尚未生成")

    async def _do_generate():
        async with AsyncSessionLocal() as task_db:
            from app.core.workspace import ensure_project_dir
            ensure_project_dir(project_id)
            
            # 获取项目信息和 Stage 4 组件数据
            stage1 = await _get_or_create_stage(task_db, project_id, 1)
            stage4 = await _get_or_create_stage(task_db, project_id, 4)
            
            business_info = stage1.output_data.get("business_info", {}) if stage1.output_data else {}
            site_name = business_info.get("site_name", "网站")
            project_type = stage1.output_data.get("project_type", "网站") if stage1.output_data else "网站"
            
            components = stage4.output_data.get("components", []) if stage4.output_data else []
            components_json = json.dumps(components, ensure_ascii=False, indent=2)
            
            # 3个高质量预设方案（保底，永远可用）
            PRESET_STYLES = [
                {
                    "id": "opt-dark",
                    "name": "深色科技",
                    "description": "适合科技感、SaaS、开发者工具类项目，深逐专业",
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
                    }
                },
                {
                    "id": "opt-light",
                    "name": "简约明亮",
                    "description": "通用型配色，清晰易读，适合大多数商业和展示类项目",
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
                    }
                },
                {
                    "id": "opt-warm",
                    "name": "自然森林",
                    "description": "适合电商、生活、教育类项目，亲和有温度",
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
                    }
                }
            ]
            
            from app.api.v1.endpoints.stages import _get_provider_for_user
            provider = await _get_provider_for_user(task_db, current_user.id)
            
            from app.agent.code_agent import run_code_agent
            
            # Stage 5: AI 只生成1个推荐配色方案（轻量任务，几乎不会失败）
            system_prompt = f"""你是前端配色专家。
任务：为{project_type}项目「{site_name}」分析并生成1个AI推荐配色方案。

项目组件结构：
{components_json}

要求：
1. 分析项目类型和目标用户，给出配色理由（2-3句话）
2. 输出1个 global_styles 配置对象
3. 使用 write_file 工具写入 artifacts/stage5_ai_style.json
4. JSON格式：
{{
  "global_styles": {{
    "primary_color": "主色HEX",
    "secondary_color": "辅助色HEX",
    "background_color": "背景色HEX",
    "text_color": "文字色HEX",
    "heading_color": "标题色HEX",
    "font_family": "字体",
    "heading_font_family": "标题字体",
    "base_font_size": "16px",
    "border_radius": "8px",
    "section_padding_y": "80px"
  }},
  "reasoning": "推荐理由，为什么这个配色适合该项目"
}}
5. 配色要有项目特色，避免与常见蓝/橙/黑严重雷同
"""
            
            print(f"[DEBUG] Stage5: 开始AI配色分析...")
            import time
            start = time.time()
            
            result = await run_code_agent(
                system_prompt=system_prompt,
                messages=[{"role": "user", "content": f"请为{project_type}项目「{site_name}」生成1个AI推荐配色方案"}],
                project_id=project_id,
                max_iterations=15,
                max_tokens=4096,
                provider=provider,
            )
            
            elapsed = time.time() - start
            print(f"[DEBUG] Stage5: AI分析完成，耗时 {elapsed:.1f}s")
            
            # 解析AI结果
            ai_style = None
            ai_reasoning = ""
            for tc in result.get("tool_calls", []):
                if tc.get("name") == "write_file":
                    content = tc.get("arguments", {}).get("content", "")
                    if content and "{" in content:
                        try:
                            parsed = json.loads(content)
                            ai_style = parsed.get("global_styles")
                            ai_reasoning = parsed.get("reasoning", "")
                            print(f"[DEBUG] Stage5: AI推荐配色解析成功")
                            break
                        except json.JSONDecodeError:
                            repaired = _repair_json(content)
                            try:
                                parsed = json.loads(repaired)
                                ai_style = parsed.get("global_styles")
                                ai_reasoning = parsed.get("reasoning", "")
                                print(f"[DEBUG] Stage5: AI推荐配色修复后解析成功")
                                break
                            except json.JSONDecodeError:
                                pass
            
            # 合并：3个预设 + 1个AI推荐
            all_options = [dict(p) for p in PRESET_STYLES]  # 深拷贝
            for opt in all_options:
                if not opt.get("summary") and opt.get("description"):
                    desc = opt["description"]
                    opt["summary"] = desc[:50] + "..." if len(desc) > 50 else desc
            if ai_style:
                ai_desc = ai_reasoning or "基于项目分析的智能推荐配色"
                ai_summary = ai_desc[:50] + "..." if len(ai_desc) > 50 else ai_desc
                all_options.append({
                    "id": "opt-ai",
                    "name": "AI 推荐",
                    "summary": ai_summary,
                    "description": ai_desc,
                    "global_styles": ai_style,
                })
                print(f"[DEBUG] Stage5: 共 {len(all_options)} 个方案（3预设+1AI）")
            else:
                print(f"[DEBUG] Stage5: AI解析失败，返回3个预设方案")
            
            stage5 = await _get_or_create_stage(task_db, project_id, 5)
            existing_output = dict(stage5.output_data or {})
            messages = existing_output.get("messages", [])
            
            # 添加 assistant 消息到聊天记录
            assistant_msg = f"系统预设了 3 种配色主题，包括深色科技、简约明亮、自然森林。{('AI 还基于项目分析生成了 1 个智能推荐方案。' if ai_style else '')}选择后可以使用取色器调整颜色，也可以直接编辑 CSS 属性。"
            if ai_reasoning:
                assistant_msg += f"\n\nAI推荐理由：{ai_reasoning}"
            messages.append({"role": "assistant", "content": assistant_msg})
            
            # 合并保存，不覆盖已有字段
            new_output = dict(existing_output)
            new_output["options"] = all_options
            new_output["messages"] = messages
            stage5.output_data = new_output
            stage5.status = "completed"
            task_db.add(stage5)  # 确保对象在会话中
            await task_db.commit()
            await task_db.refresh(stage5)
            print(f"[DEBUG] Stage5: 数据已保存，options={len(all_options)}个方案")
            # 记录调试信息到文件
            debug_info = {
                "timestamp": time.time(),
                "project_id": project_id,
                "options_count": len(all_options),
                "option_ids": [opt.get("id") for opt in all_options],
                "saved_output_keys": list(new_output.keys()),
            }
            import os
            debug_path = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "stage5_debug.json")
            with open(debug_path, "w", encoding="utf-8") as f:
                json.dump(debug_info, f, ensure_ascii=False, indent=2)
            print(f"[DEBUG] Stage5: 数据已保存，options={len(all_options)}个方案，调试信息已写入 {debug_path}")
            
            reply = f"系统预设了 3 种配色主题（深色科技、简约明亮、自然森林）{(' + AI 智能推荐' if ai_style else '')}，耗时 {elapsed:.1f}s"
            
            return {
                "reply": reply,
                "options": all_options,
            }

    task_id = await task_manager.create_task(_do_generate)
    return AsyncGenerateResponse(task_id=task_id)


@router.post("/6/generate", response_model=AsyncGenerateResponse)
async def stage6_generate_async(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """Stage 6: 交互逻辑 - 轻量生成"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage5 = await _get_or_create_stage(db, project_id, 5)
    if not stage5.output_data.get("selected_option_id"):
        raise HTTPException(status_code=400, detail="Stage 5 样式配色方案尚未确认")

    async def _do_generate():
        async with AsyncSessionLocal() as task_db:
            from app.core.workspace import ensure_project_dir
            ensure_project_dir(project_id)
            
            # 获取项目信息和 Stage 5 样式数据
            stage1 = await _get_or_create_stage(task_db, project_id, 1)
            stage5 = await _get_or_create_stage(task_db, project_id, 5)
            
            business_info = stage1.output_data.get("business_info", {}) if stage1.output_data else {}
            site_name = business_info.get("site_name", "网站")
            project_type = stage1.output_data.get("project_type", "网站") if stage1.output_data else "网站"
            
            selected_option_id = stage5.output_data.get("selected_option_id") if stage5.output_data else None
            selected_option = None
            for opt in stage5.output_data.get("options", []) if stage5.output_data else []:
                if opt.get("id") == selected_option_id:
                    selected_option = opt
                    break
            
            from app.api.v1.endpoints.stages import _get_provider_for_user
            provider = await _get_provider_for_user(task_db, current_user.id)
            
            from app.agent.code_agent import run_code_agent
            
            # Stage 6: 2个保底方案 + 1个AI推荐
            # 保底方案1：轻量效果（适合静态/简单网站）
            PRESET_EFFECT = {
                "id": "opt-effect",
                "name": "轻量效果",
                "summary": "纯前端交互效果，无状态管理，适合静态展示页面",
                "description": "基础交互效果，无状态管理，适合静态网站和简单展示页面。包含滚动导航高亮、平滑滚动、响应式布局、图片懒加载、返回顶部、Hover动画等效果。",
                "type": "effect",
                "features": ["滚动导航高亮", "平滑滚动", "响应式布局", "图片懒加载", "返回顶部", "Hover动画"],
                "modules": [],
                "data_flow": "纯前端效果，无数据持久化",
            }
            
            # 保底方案2：标准架构（适合大多数动态网站）
            PRESET_ARCHITECTURE = {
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
                "data_flow": "Pinia统一管理状态 → composables处理业务逻辑 → API与后端通信 → middleware控制路由权限",
            }
            
            # AI 生成1个推荐方案（轻量任务，几乎不会失败）
            system_prompt = f"""你是前端交互架构专家。
任务：为{project_type}项目「{site_name}」分析并生成1个AI推荐的交互架构方案。

已选样式：{selected_option.get('name', '未选择') if selected_option else '未选择'}

要求：
1. 分析项目类型，判断需要哪些交互功能（如购物车、用户认证、搜索筛选、表单验证等）
2. 给出架构设计理由（2-3句话）
3. 输出JSON格式：
{{
  "name": "方案名称（如：电商标准架构）",
  "summary": "一句话精简描述（50字以内）",
  "description": "详细方案描述",
  "type": "architecture",
  "features": ["功能1", "功能2", "功能3"],
  "modules": [
    "stores/xxx.js - 说明",
    "composables/xxx.js - 说明"
  ],
  "data_flow": "数据流描述"
}}
4. 使用 write_file 工具写入 artifacts/stage6_ai_architecture.json
5. modules 要具体，不要泛泛而谈
"""
            
            print(f"[DEBUG] Stage6: 开始AI交互架构分析...")
            import time
            start = time.time()
            
            result = await run_code_agent(
                system_prompt=system_prompt,
                messages=[{"role": "user", "content": f"请为{project_type}项目「{site_name}」生成AI推荐交互架构方案"}],
                project_id=project_id,
                max_iterations=15,
                max_tokens=4096,
                provider=provider,
            )
            
            elapsed = time.time() - start
            print(f"[DEBUG] Stage6: AI分析完成，耗时 {elapsed:.1f}s")
            
            # 解析AI结果
            ai_option = None
            for tc in result.get("tool_calls", []):
                if tc.get("name") == "write_file":
                    content = tc.get("arguments", {}).get("content", "")
                    if content and "{" in content:
                        try:
                            ai_option = json.loads(content)
                            print(f"[DEBUG] Stage6: AI架构方案解析成功")
                            break
                        except json.JSONDecodeError:
                            repaired = _repair_json(content)
                            try:
                                ai_option = json.loads(repaired)
                                print(f"[DEBUG] Stage6: AI架构方案修复后解析成功")
                                break
                            except json.JSONDecodeError:
                                pass
            
            # 合并：2个保底 + 1个AI推荐
            all_options = [dict(PRESET_EFFECT), dict(PRESET_ARCHITECTURE)]
            if ai_option and ai_option.get("name"):
                ai_option["id"] = "opt-ai"
                # 如果AI没有生成summary，从description截取拖底
                if not ai_option.get("summary") and ai_option.get("description"):
                    desc = ai_option["description"]
                    ai_option["summary"] = desc[:50] + "..." if len(desc) > 50 else desc
                all_options.append(ai_option)
                print(f"[DEBUG] Stage6: 共 {len(all_options)} 个方案（2保底+1AI）")
            else:
                print(f"[DEBUG] Stage6: AI解析失败，返回2个保底方案")
            
            stage6 = await _get_or_create_stage(task_db, project_id, 6)
            existing_output = dict(stage6.output_data or {})
            messages = existing_output.get("messages", [])
            
            # 添加 assistant 消息到聊天记录
            assistant_msg = f"已生成 {len(all_options)} 个交互方案："
            for opt in all_options:
                type_label = "效果" if opt.get("type") == "effect" else "架构"
                assistant_msg += f"\n- {opt.get('name', '方案')} ({type_label})"
            messages.append({"role": "assistant", "content": assistant_msg})
            
            # 合并保存，不覆盖已有字段
            new_output = dict(existing_output)
            new_output["options"] = all_options
            new_output["messages"] = messages
            stage6.output_data = new_output
            stage6.status = "completed"
            task_db.add(stage6)  # 确保对象在会话中
            await task_db.commit()
            await task_db.refresh(stage6)
            print(f"[DEBUG] Stage6: 数据已保存，options={len(all_options)}个方案")
            
            reply = f"已生成 {len(all_options)} 个交互方案（轻量效果 + 标准架构 + AI推荐），耗时 {elapsed:.1f}s"
            
            return {
                "reply": reply,
                "options": all_options,
            }

    task_id = await task_manager.create_task(_do_generate)
    return AsyncGenerateResponse(task_id=task_id)


@router.post("/7/generate", response_model=AsyncGenerateResponse)
async def stage7_generate_async(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage6 = await _get_or_create_stage(db, project_id, 6)
    if not stage6.output_data.get("selected_option_id"):
        raise HTTPException(status_code=400, detail="Stage 6 交互逻辑方案尚未确认")

    async def _do_generate():
        async with AsyncSessionLocal() as task_db:
            # 关闭旧预览（如果有）
            from app.core.preview import stop_preview
            try:
                await stop_preview(project_id)
            except Exception as e:
                import logging
                logging.warning(f"Failed to stop preview for {project_id}: {e}")

            # ========== 清理旧代码：只清理 generated/ 目录，保留 artifacts/ 中的 Stage 1-6 产物 ==========
            import shutil
            from app.core.workspace import get_generated_dir
            generated_dir = get_generated_dir(project_id)
            if generated_dir.exists():
                for item in generated_dir.iterdir():
                    if item.name == "node_modules":
                        continue
                    if item.is_dir():
                        shutil.rmtree(item)
                    else:
                        item.unlink()
            
            # ========== Phase 2 重构：使用 CodeAgent 工具调用替代硬编码模板 ==========
            
            # 收集结构化上下文（替代粗暴的 json.dumps）
            stage7_context = await _build_stage7_context(task_db, project_id)
            
            # 获取 Stage 2 技术栈
            stage2 = await _get_or_create_stage(task_db, project_id, 2)
            tech_stack = stage2.output_data.get("selected_option_id") if stage2.output_data else None
            
            # 获取工作区已有文件列表（用于增量修改场景）
            from app.core.workspace import list_project_files
            existing_files = list_project_files(project_id)
            files_section = "尚未生成任何文件，需要完整创建。" if not existing_files else "\n".join(f"- {f}" for f in existing_files[:20])
            
            user_prompt = (
                f"请开始生成项目代码。\n\n"
                f"技术栈选型 ID: {tech_stack}\n\n"
                f"【项目上下文】\n{stage7_context}\n\n"
                f"【已生成文件】\n{files_section}\n"
            )
            
            # ========== 根据技术栈动态生成 System Prompt ==========
            
            # 获取完整的 Stage 2 选项数据
            stage2_options = stage2.output_data.get("options", [])
            selected_option = next(
                (opt for opt in stage2_options if opt.get("id") == tech_stack),
                None
            )
            
            tech_name = selected_option.get("name", "Nuxt 3") if selected_option else "Nuxt 3"
            frontend_framework = selected_option.get("frontend_framework", "Nuxt 3") if selected_option else "Nuxt 3"
            backend_framework = selected_option.get("backend_framework", "") if selected_option else ""
            database = selected_option.get("database", "") if selected_option else ""
            
            # 根据技术栈选择生成不同的 prompt
            if "Next.js" in frontend_framework or (tech_stack and "next" in tech_stack.lower()):
                # Next.js + Prisma 方案（带自有后端）
                system_prompt = """你是一位资深的全栈开发专家。请严格按以下步骤执行：

【强制工作流 - Next.js + Prisma 全栈项目】

⚠️ 【路径规则】所有文件必须写入 generated/ 子目录下。例如：
  - package.json → generated/package.json
  - app/page.tsx → generated/app/page.tsx
  - prisma/schema.prisma → generated/prisma/schema.prisma

步骤 1: 调用 list_files 查看工作区现有文件

步骤 2: 【批量写入配置文件】使用 write_file 一次性写入以下文件（可在一次回复中写入多个）：
  - generated/package.json (Next.js 14 + React + Tailwind CSS + Prisma 依赖，scripts.dev="next dev -p 5000")
  - generated/tsconfig.json (TypeScript 配置)
  - generated/next.config.js (基本配置)
  - generated/tailwind.config.js (颜色配置)
  - generated/postcss.config.js (PostCSS 配置)
  - generated/.env.local (环境变量：DATABASE_URL="file:./dev.db"，端口配置已内置于 package.json)

步骤 3: 【优先写入页面文件】根据设计数据的 pages 数组，使用 write_file 写入所有页面：
  - generated/app/layout.tsx (根布局，包含导航和页脚)
  - generated/app/globals.css (Tailwind 引入)
  - generated/app/page.tsx (首页，根据 pages 中 home 类型)
  - generated/app/products/page.tsx (商品列表页)
  - generated/app/products/[id]/page.tsx (商品详情页)
  - generated/app/cart/page.tsx (购物车页)
  - generated/app/about/page.tsx (关于我们)
  - generated/app/contact/page.tsx (联系我们)
  注意：每个页面必须有完整的内容，禁止占位符

步骤 4: 使用 write_file 写入数据层文件：
  - generated/prisma/schema.prisma (数据模型：User, Product, Cart, CartItem，使用 String 替代 enum)
  - generated/lib/prisma.ts (Prisma 客户端初始化)

步骤 5: 使用 write_file 写入 API 路由：
  - generated/app/api/products/route.ts (商品 CRUD API)
  - generated/app/api/cart/route.ts (购物车 API)

步骤 6: 使用 list_files 确认所有文件已写入

步骤 7: 进入 generated/ 目录后执行 "npx prisma migrate dev --name init && npm install"

【内容要求】
- 所有标题、描述、文字必须基于项目上下文中的名称和描述，禁止虚构任何名称
- 样式配色必须使用项目上下文中的颜色值
- 页面结构必须符合项目上下文中的页面列表
- 使用 Tailwind CSS 进行样式编写

每完成一个步骤，继续执行下一个步骤。全部完成后回复"代码生成完成"。"""

            elif "Nuxt" in frontend_framework and "Prisma" in (backend_framework or ""):
                # Nuxt + Prisma + SQLite 方案（Phase 2 全栈本地）
                system_prompt = """你是一位资深的全栈开发专家。请严格按以下步骤执行：

【强制工作流 - Nuxt 3 + Prisma + SQLite 全栈项目】

⚠️ 【路径规则】所有文件必须写入 generated/ 子目录下。例如：
  - package.json → generated/package.json
  - pages/index.vue → generated/pages/index.vue
  - prisma/schema.prisma → generated/prisma/schema.prisma

步骤 1: 调用 list_files 查看工作区现有文件

步骤 2: 【批量写入配置文件】使用 write_file 一次性写入以下文件：
  - generated/package.json (Nuxt 3 + Vue 3 + Tailwind CSS + Prisma + Nitro 依赖)
  - generated/nuxt.config.ts (Nitro server 配置，devServer.port=5000)
  - generated/tailwind.config.js (颜色配置)
  - generated/assets/css/main.css (Tailwind 引入)
  - generated/.env (DATABASE_URL="file:./dev.db")

步骤 3: 【优先写入页面文件】根据设计数据的 pages 数组，使用 write_file 写入所有页面：
  - generated/layouts/default.vue (根布局，包含导航和页脚)
  - generated/pages/index.vue (首页)
  - generated/pages/products/index.vue (商品列表页)
  - generated/pages/products/[id].vue (商品详情页)
  - generated/pages/cart.vue (购物车页)
  - generated/pages/about.vue (关于我们)
  - generated/pages/contact.vue (联系我们)
  注意：每个页面必须有完整的内容，禁止占位符

步骤 4: 使用 write_file 写入数据层文件：
  - generated/prisma/schema.prisma (数据模型：User, Product, Cart, CartItem，使用 String 替代 enum)
  - generated/lib/prisma.ts (Prisma 客户端初始化，用于 Nitro server)

步骤 5: 使用 write_file 写入 API 路由（Nitro server/api）：
  - generated/server/api/products/index.ts (商品列表 GET/POST)
  - generated/server/api/products/[id].ts (商品详情 GET/PUT/DELETE)
  - generated/server/api/cart/index.ts (购物车 GET/POST/DELETE)

步骤 6: 使用 list_files 确认所有文件已写入

步骤 7: 进入 generated/ 目录后执行 "npm install && npx prisma generate"

【内容要求】
- 所有标题、描述、文字必须基于项目上下文中的名称和描述，禁止虚构任何名称
- 样式配色必须使用项目上下文中的颜色值
- 页面结构必须符合项目上下文中的页面列表
- Prisma schema 的 enum 字段必须用 String 类型替代（SQLite 兼容）
- Nitro API 必须实现基本的 CRUD 操作
- 使用 Tailwind CSS 进行样式编写

全部完成后回复"代码生成完成"。"""

            elif "Supabase" in backend_framework or "supabase" in tech_stack.lower():
                # Nuxt + Supabase 方案（BaaS）
                system_prompt = """你是一位资深的前端开发专家。请严格按以下步骤执行，每个步骤必须调用对应工具：

【强制工作流 - Nuxt 3 + Supabase 项目】

⚠️ 【路径规则】所有文件必须写入 generated/ 子目录下。

步骤 1: 调用 list_files 查看工作区现有文件

步骤 2-6: 按顺序使用 write_file 写入核心文件：
  - generated/package.json (Nuxt 3 + Vue 3 + Tailwind CSS + Supabase 依赖)
  - generated/nuxt.config.ts (Supabase 配置，devServer.port=5000)
  - generated/tailwind.config.js (颜色配置)
  - generated/assets/css/main.css (Tailwind 引入)
  - generated/layouts/default.vue (通用布局)
  - generated/.env (Supabase 环境变量模板)

步骤 7: 使用 write_file 写入 Supabase 集成文件：
  - generated/composables/useSupabase.ts (Supabase 客户端)
  - generated/types/database.ts (数据库类型定义)

步骤 8: 根据设计数据的 pages 数组，使用 write_file 为每个页面写入 generated/pages/*.vue 文件

步骤 9: 使用 list_files 确认所有文件已写入

步骤 10: 进入 generated/ 目录后执行 "npm install" 安装依赖

【内容要求】
- 所有标题、描述、文字必须基于项目上下文中的名称和描述，禁止虚构任何名称
- 样式配色必须使用项目上下文中的颜色值
- 页面结构必须符合项目上下文中的页面列表
- Supabase 类型定义需包含用户、商品、订单等表
- 使用 Tailwind CSS 进行样式编写

全部完成后回复"代码生成完成"。"""
            
            else:
                # 默认 Nuxt 3 方案
                system_prompt = """你是一位资深的前端开发专家。请严格按以下步骤执行，每个步骤必须调用对应工具：

【强制工作流 - Nuxt 3 项目】

⚠️ 【路径规则】所有文件必须写入 generated/ 子目录下。

步骤 1: 调用 list_files 查看工作区现有文件

步骤 2-6: 按顺序使用 write_file 写入核心文件：
  - generated/package.json (Nuxt 3 + Vue 3 + Tailwind CSS 依赖)
  - generated/nuxt.config.ts (基本配置，devServer.port=5000)
  - generated/tailwind.config.js (颜色配置)
  - generated/assets/css/main.css (Tailwind 引入)
  - generated/layouts/default.vue (通用布局)

步骤 7: 根据设计数据的 pages 数组，使用 write_file 为每个页面写入 generated/pages/*.vue 文件

步骤 8: 使用 list_files 确认所有文件已写入

步骤 9: 进入 generated/ 目录后执行 "npm install" 安装依赖

【内容要求】
- 所有标题、描述、文字必须基于项目上下文中的名称和描述，禁止虚构任何名称
- 样式配色必须使用项目上下文中的颜色值
- 页面结构必须符合项目上下文中的页面列表
- 使用 Tailwind CSS 进行样式编写

全部完成后回复"代码生成完成"。"""
            
            # 调用 CodeAgent
            from app.agent.code_agent import run_code_agent
            from app.api.v1.endpoints.stages import _get_provider_for_user
            provider = await _get_provider_for_user(task_db, current_user.id)
            
            start_time = time.time()
            agent_result = await run_code_agent(
                system_prompt=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
                project_id=project_id,
                max_iterations=25,
                max_tokens=8192,
                temperature=0.1,
                provider=provider,
            )
            elapsed = time.time() - start_time
            
            # 获取生成的文件列表
            from app.core.workspace import list_project_files
            all_files = list_project_files(project_id)
            generated_files = [f for f in all_files if not f.startswith(("node_modules/", ".nuxt/", ".output/"))]

            reply = f"已完成代码生成，耗时 {elapsed:.1f}s，生成 {len(generated_files)} 个文件"

            stage7 = await _get_or_create_stage(task_db, project_id, 7)
            existing_output = dict(stage7.output_data or {})
            messages = existing_output.get("messages", [])
            assistant_msg = f"已完成代码生成，生成的文件：\n" + "\n".join([f"- {f}" for f in generated_files[:20]])
            if len(generated_files) > 20:
                assistant_msg += f"\n... 共 {len(generated_files)} 个文件"
            messages.append({"role": "assistant", "content": assistant_msg})

            stage7.output_data = {
                **existing_output,
                "generated_files": generated_files,
                "build_status": None,
                "deploy_status": None,
                "total_time": elapsed,
                "messages": messages,
                "agent_reply": agent_result.get("reply", ""),
                "tool_calls": agent_result.get("tool_calls", []),
                "generated": True,
            }
            stage7.status = "processing"
            await task_db.commit()

            return {
                "reply": reply,
                "generated_files": generated_files,
                "agent_reply": agent_result.get("reply", ""),
            }
    task_id = await task_manager.create_task(_do_generate)
    return AsyncGenerateResponse(task_id=task_id)


# ========== Stage 7 分批生成架构 ==========

# 子任务定义
STAGE7_SUBTASKS = [
    {
        "id": "7.1",
        "name": "页面骨架",
        "description": "配置文件 + 页面骨架结构",
        "max_iterations": 20,
        "priority": 1,
    },
    {
        "id": "7.2",
        "name": "数据层",
        "description": "Prisma schema + client",
        "max_iterations": 12,
        "priority": 2,
    },
    {
        "id": "7.3",
        "name": "API 路由",
        "description": "CRUD API 接口",
        "max_iterations": 15,
        "priority": 3,
    },
    {
        "id": "7.4",
        "name": "安装验证",
        "description": "npm install + prisma migrate",
        "max_iterations": 6,
        "priority": 4,
    },
]


async def _run_stage7_subtask(
    task_db: AsyncSession,
    project_id: str,
    subtask_id: str,
    stage7_context: str,
    tech_stack_info: dict,
    provider: str,
) -> dict:
    """执行单个子任务"""
    subtask = next((s for s in STAGE7_SUBTASKS if s["id"] == subtask_id), None)
    if not subtask:
        return {"success": False, "error": "Invalid subtask_id"}

    from app.agent.code_agent import run_code_agent
    from app.core.workspace import list_project_files

    tech_name = tech_stack_info.get("name", "Next.js")
    frontend_framework = tech_stack_info.get("frontend_framework", "Next.js")
    backend_framework = tech_stack_info.get("backend_framework", "")
    database = tech_stack_info.get("database", "")
    is_next = "Next.js" in frontend_framework or "next" in tech_name.lower()
    is_nuxt = "Nuxt" in frontend_framework
    has_prisma = "Prisma" in backend_framework

    # 根据子任务生成不同的 prompt
    if subtask_id == "7.1":
        role = "Next.js 页面架构师" if is_next else "Nuxt 3 页面架构师"
        config_files = [
            "generated/package.json",
            "generated/tsconfig.json",
            "generated/tailwind.config.js",
            "generated/postcss.config.js",
        ]
        if is_next:
            config_files += [
                "generated/next.config.js",
                "generated/.env.local",
            ]
        else:
            config_files += [
                "generated/nuxt.config.ts",
                "generated/.env",
            ]

        page_files = []
        if is_next:
            page_files = [
                "generated/app/layout.tsx (根布局)",
                "generated/app/globals.css",
                "generated/app/page.tsx (首页骨架)",
                "generated/app/products/page.tsx",
                "generated/app/products/[id]/page.tsx",
                "generated/app/cart/page.tsx",
                "generated/app/about/page.tsx",
                "generated/app/contact/page.tsx",
            ]
        elif is_nuxt:
            page_files = [
                "generated/layouts/default.vue (根布局)",
                "generated/pages/index.vue (首页)",
                "generated/pages/products/index.vue",
                "generated/pages/products/[id].vue",
                "generated/pages/cart.vue",
                "generated/pages/about.vue",
                "generated/pages/contact.vue",
            ]

        system_prompt = f"""你是 {role}。
任务：生成项目配置文件和页面骨架。

⚠️ 【路径规则】所有文件必须写入 generated/ 子目录下。

技术栈：{tech_name}
项目上下文：
{stage7_context}

要求：
1. 使用 write_file 写入配置文件：
{chr(10).join(f'   - {f}' for f in config_files)}

2. 使用 write_file 写入页面骨架（空白结构）：
{chr(10).join(f'   - {f}' for f in page_files)}

每个页面只需基本结构，不需要完整内容。完成后回复 "页面骨架生成完成"。
"""
    elif subtask_id == "7.2":
        if not has_prisma:
            return {"success": True, "subtask_id": subtask_id, "elapsed": 0, "files": [], "reply": "跳过非 Prisma 数据层任务"}
        
        system_prompt = f"""你是 Prisma 数据模型专家。
任务：根据需求生成 Prisma schema 和 client。

⚠️ 【路径规则】所有文件必须写入 generated/ 子目录下。

项目上下文：
{stage7_context}

要求：
1. 使用 write_file 写入 generated/prisma/schema.prisma
   - 数据模型：User, Product, Cart, CartItem
   - SQLite 兼容：enum 用 String 替代
   - 添加 @default 值

2. 使用 write_file 写入 generated/lib/prisma.ts
   - Prisma 客户端初始化

完成后回复 "数据层生成完成"。
"""
    elif subtask_id == "7.3":
        if not has_prisma:
            return {"success": True, "subtask_id": subtask_id, "elapsed": 0, "files": [], "reply": "跳过非 Prisma API 任务"}

        role = "Next.js API 开发专家" if is_next else "Nuxt/Nitro API 开发专家"
        api_files = []
        if is_next:
            api_files = [
                "generated/app/api/products/route.ts (GET, POST)",
                "generated/app/api/products/[id]/route.ts (GET, PUT, DELETE)",
                "generated/app/api/cart/route.ts (GET, POST, DELETE)",
            ]
        elif is_nuxt:
            api_files = [
                "generated/server/api/products/index.ts (GET, POST)",
                "generated/server/api/products/[id].ts (GET, PUT, DELETE)",
                "generated/server/api/cart/index.ts (GET, POST, DELETE)",
            ]

        system_prompt = f"""你是 {role}。
任务：基于 Prisma schema 生成 API 路由。

⚠️ 【路径规则】所有文件必须写入 generated/ 子目录下。

项目上下文：
{stage7_context}

要求：
1. 使用 write_file 写入 API 路由：
{chr(10).join(f'   - {f}' for f in api_files)}

每个 API 需要实现基本 CRUD 操作，使用 Prisma client。

完成后回复 "API 路由生成完成"。
"""
    elif subtask_id == "7.4":
        if not has_prisma:
            return {"success": True, "subtask_id": subtask_id, "elapsed": 0, "files": [], "reply": "跳过非 Prisma 安装任务"}
        
        system_prompt = """你是项目安装专家。
任务：安装依赖并初始化数据库。

要求：
1. 进入 generated/ 目录后执行 "npm install"
2. 执行 "npx prisma generate"
3. 执行 "npx prisma migrate dev --name init"

完成后回复 "安装验证完成"。
"""

    start_time = time.time()
    result = await run_code_agent(
        system_prompt=system_prompt,
        messages=[{"role": "user", "content": f"执行 {subtask['name']} 任务"}],
        project_id=project_id,
        max_iterations=subtask["max_iterations"],
        max_tokens=4096,
        provider=provider,
    )
    elapsed = time.time() - start_time

    # 获取生成的文件列表
    all_files = list_project_files(project_id)
    new_files = [f for f in all_files if not f.startswith(("node_modules/", ".nuxt/", ".output/"))]

    return {
        "success": True,
        "subtask_id": subtask_id,
        "elapsed": elapsed,
        "files": new_files,
        "reply": result.get("reply", ""),
    }


@router.post("/7/generate-batch", response_model=AsyncGenerateResponse)
async def stage7_generate_batch_async(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """Stage 7 分批生成：拆分为多个子任务串行执行"""

    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    stage6 = await _get_or_create_stage(db, project_id, 6)
    if not stage6.output_data.get("selected_option_id"):
        raise HTTPException(status_code=400, detail="Stage 6 交互逻辑方案尚未确认")

    async def _do_batch_generate():
        async with AsyncSessionLocal() as task_db:
            # 初始化子任务状态
            stage7 = await _get_or_create_stage(task_db, project_id, 7)
            subtasks_status = [
                {"id": s["id"], "name": s["name"], "status": "pending", "files": [], "elapsed": 0}
                for s in STAGE7_SUBTASKS
            ]
            stage7.output_data = {
                "subtasks": subtasks_status,
                "current_subtask": None,
                "progress": 0,
                "generated_files": [],
                "generated": False,
            }
            stage7.status = "processing"
            await task_db.commit()

            # 收集上下文数据（结构化摘要）
            stage7_context = await _build_stage7_context(task_db, project_id)
            stage2 = await _get_or_create_stage(task_db, project_id, 2)
            tech_stack_id = stage2.output_data.get("selected_option_id") if stage2.output_data else None
            stage2_options = stage2.output_data.get("options", [])
            tech_stack_info = next(
                (opt for opt in stage2_options if opt.get("id") == tech_stack_id),
                {"name": "Next.js + Prisma"},
            )

            from app.api.v1.endpoints.stages import _get_provider_for_user
            provider = await _get_provider_for_user(task_db, current_user.id)

            total_elapsed = 0
            all_files = []

            # 串行执行子任务
            for i, subtask in enumerate(STAGE7_SUBTASKS):
                # 更新当前子任务状态
                subtasks_status[i]["status"] = "in_progress"
                stage7.output_data["current_subtask"] = subtask["id"]
                stage7.output_data["progress"] = int((i / len(STAGE7_SUBTASKS)) * 100)
                await task_db.commit()

                # 执行子任务
                result = await _run_stage7_subtask(
                    task_db, project_id, subtask["id"], stage7_context, tech_stack_info, provider
                )

                if result.get("success"):
                    subtasks_status[i]["status"] = "completed"
                    subtasks_status[i]["files"] = result.get("files", [])
                    subtasks_status[i]["elapsed"] = result.get("elapsed", 0)
                    total_elapsed += result.get("elapsed", 0)
                    all_files.extend(result.get("files", []))
                else:
                    subtasks_status[i]["status"] = "failed"
                    subtasks_status[i]["error"] = result.get("error", "Unknown error")

                # 更新状态
                stage7.output_data["subtasks"] = subtasks_status
                stage7.output_data["progress"] = int(((i + 1) / len(STAGE7_SUBTASKS)) * 100)
                await task_db.commit()

            # 完成
            unique_files = list(set(all_files))
            stage7.output_data["generated_files"] = unique_files
            stage7.output_data["generated"] = True
            stage7.output_data["total_time"] = total_elapsed
            stage7.status = "completed"
            await task_db.commit()

            return {
                "reply": f"分批生成完成，耗时 {total_elapsed:.1f}s，生成 {len(unique_files)} 个文件",
                "generated_files": unique_files,
                "subtasks": subtasks_status,
            }

    task_id = await task_manager.create_task(_do_batch_generate)
    return AsyncGenerateResponse(task_id=task_id)


@router.get("/7/progress")
async def stage7_progress(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """查询 Stage 7 分批生成进度"""

    stage7 = await _get_or_create_stage(db, project_id, 7)
    if not stage7:
        raise HTTPException(status_code=404, detail="Stage 7 not found")

    output = dict(stage7.output_data or {})
    subtasks = output.get("subtasks", [])
    current = output.get("current_subtask")
    progress = output.get("progress", 0)
    files_generated = len(output.get("generated_files", []))

    # 计算完成的子任务数
    completed_count = sum(1 for s in subtasks if s.get("status") == "completed")

    return {
        "status": stage7.status,
        "current_subtask": current,
        "progress": progress,
        "completed_subtasks": completed_count,
        "total_subtasks": len(STAGE7_SUBTASKS),
        "files_generated": files_generated,
        "subtasks": subtasks,
    }