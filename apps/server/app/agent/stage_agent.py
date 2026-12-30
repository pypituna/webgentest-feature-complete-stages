"""
Stage Agent — 通用 Stage 调度器

加载 Agent 身份文档、工具链、设计记忆，运行轻量 Agent 循环。
取代各 Stage 的硬编码 Prompt + 脚本渲染。
"""

import json
import os
from pathlib import Path
from typing import Optional

from app.agent.code_agent import run_code_agent
from app.core.workspace import get_project_dir, safe_write, safe_read


# Agent 身份文档映射
AGENT_DOCS = {
    3: "docs/agents/stage3-page-architect.md",
    4: "docs/agents/stage4-component-architect.md",
    5: "docs/agents/stage5-style-architect.md",
    6: "docs/agents/stage6-interaction-architect.md",
    7: "docs/agents/stage7-code-architect.md",
}


def _load_agent_doc(stage: int) -> str:
    """加载 Stage 对应的 Agent 身份文档"""
    doc_path = AGENT_DOCS.get(stage)
    if not doc_path:
        return f"你是 Stage {stage} 的前端专家。"

    # 尝试从项目根目录加载
    project_root = Path(__file__).resolve().parents[4]
    full_path = project_root / doc_path

    if full_path.exists():
        return full_path.read_text(encoding="utf-8")

    return f"你是 Stage {stage} 的前端专家。"


def _load_design_context(project_id: str) -> str:
    """加载或初始化 design-context.md"""
    try:
        content = safe_read(project_id, "design-context.md")
        if content:
            return content
    except Exception:
        pass

    # 初始化记忆文件
    default = """# 项目设计记忆

> AI 自动维护，记录每个 Stage 的设计决策和用户反馈

## 项目信息
（等待 Stage 1 需求分析结果）

## 技术栈选型
（等待 Stage 2 确认）

## Stage 3: 页面结构
（待设计）

## Stage 4: 组件布局
（待设计）

## Stage 5: 样式配色
（待设计）

## Stage 6: 交互逻辑
（待设计）

## Stage 7: 代码生成
（待生成）

## 用户反馈
（等待用户反馈）
"""
    safe_write(project_id, "design-context.md", default)
    return default


def _sanitize_reply(reply: str) -> str:
    """清洗 LLM 回复中的特殊标记和冗余内容"""
    import re
    
    # 移除 Kimi 等模型的特殊标记
    special_markers = [
        r'<\|tool_calls_section_begin\|>',
        r'<\|tool_calls_section_end\|>',
        r'<\|tool_call_begin\|>',
        r'<\|tool_call_end\|>',
        r'<\|tool_call_argument_begin\|>',
        r'<\|tool_call_argument_end\|>',
        r'<\|[^|]+\|>',  # 通用匹配其他 <|xxx|> 标记
    ]
    
    for marker in special_markers:
        reply = re.sub(marker, '', reply)
    
    # 移除过长的 HTML/JSON 内容（超过 500 字符的代码块）
    reply = re.sub(r'```[a-z]*\n.{500,}?\n```', '[代码已省略]', reply, flags=re.DOTALL)
    
    # 移除嵌套的 JSON 参数（模型可能输出的 tool_call 内容）
    reply = re.sub(r'\{"content":\s*"[^"]{200,}.*?\}', '[内容已省略]', reply)
    
    # 清理多余空白
    reply = re.sub(r'\n{3,}', '\n\n', reply)
    reply = reply.strip()
    
    # 如果清洗后内容过长（> 2000 字符），截断
    if len(reply) > 2000:
        reply = reply[:2000] + '\n... [内容已截断]'
    
    return reply


def _update_design_context(project_id: str, stage: int, decision: str):
    """更新设计记忆（追加 Stage 决策）"""
    try:
        current = safe_read(project_id, "design-context.md")
    except Exception:
        current = ""
    
    # 清洗决策内容，防止特殊标记污染
    decision = _sanitize_reply(decision)

    stage_names = {3: "页面结构", 4: "组件布局", 5: "样式配色", 6: "交互逻辑", 7: "代码生成"}
    stage_name = stage_names.get(stage, f"Stage {stage}")

    update = f"\n\n## {stage_name} 更新\n{decision}"

    # 如果当前内容中没有对应 Stage 章节，追加
    if f"## {stage_name}" not in current:
        update = f"\n\n## {stage_name}\n{decision}"
    else:
        # 替换对应章节（简化处理：追加更新）
        update = f"\n\n### 更新\n{decision}"

    safe_write(project_id, "design-context.md", current + update)


def build_system_prompt(stage: int, design_context: str, extra_context: dict = None) -> str:
    """构建完整的 System Prompt"""
    agent_doc = _load_agent_doc(stage)

    prompt_parts = [
        agent_doc,
        "\n\n---\n\n",
        "## 当前项目上下文\n",
        design_context,
    ]

    if extra_context:
        prompt_parts.append("\n\n## 补充信息\n")
        for key, value in extra_context.items():
            prompt_parts.append(f"\n### {key}\n{value}\n")

    prompt_parts.append(
        f"\n\n## 重要规则\n"
        f"1. 你必须为每个方案生成一个 HTML 预览文件，文件名严格为：\n"
    )
    
    # 预定义方案 ID，让 AI 写入确切文件名
    stage_names = {3: "页面结构", 4: "组件布局", 5: "样式配色", 6: "交互逻辑"}
    stage_file_names = {3: "stage3_page_structure", 4: "stage4_components", 5: "stage5_styles", 6: "stage6_interactions"}
    stage_label = stage_names.get(stage, f"Stage {stage}")
    stage_file = stage_file_names.get(stage, f"stage{stage}_output")
    
    for i in range(3):
        prompt_parts.append(f"   - preview-stage{stage}-opt-{i+1}.html\n")
    
    prompt_parts.append(
        f"\n2. 在返回 JSON 之前，必须先调用 write_file 写入所有 HTML 文件\n"
        f"3. **关键：你必须把完整的 JSON 方案数据写入文件 `{stage_file}.json`**\n"
        f"   - 使用 write_file 工具，path 为 `{stage_file}.json`\n"
        f"   - content 为完整的、合法的 JSON 字符串\n"
        f"   - 这是你返回给用户的主要数据，必须完整、无截断\n"
        f"4. 更新 design-context.md 记录设计决策\n"
        f"5. 使用 Tailwind CDN: <script src=\"https://cdn.tailwindcss.com\"></script>\n"
        f"6. JSON 中的方案 ID 必须对应为：opt-1, opt-2, opt-3\n"
        f"7. HTML 要简洁：每个文件控制在 150 行以内，使用 Tailwind 类简化样式\n"
        f"8. 如果 AI 没有写 JSON 文件就直接返回，视为失败\n"
    )

    return "".join(prompt_parts)


async def run_stage_agent(
    stage: int,
    project_id: str,
    user_message: str,
    extra_context: dict = None,
    max_iterations: int = 15,
    max_tokens: int = 4096,
    temperature: float = 0.3,
    provider = None,  # 允许外部传入自定义 provider
) -> dict:
    """
    运行 Stage Agent。

    返回：
    {
        "reply": str,           # AI 回复
        "tool_calls": list,     # 工具调用日志
        "messages": list,       # 对话历史
    }
    """
    # 加载设计记忆
    design_context = _load_design_context(project_id)

    # 构建 prompt
    system_prompt = build_system_prompt(stage, design_context, extra_context)

    # 运行 Agent
    result = await run_code_agent(
        system_prompt=system_prompt,
        messages=[{"role": "user", "content": user_message}],
        project_id=project_id,
        max_iterations=max_iterations,
        max_tokens=max_tokens,
        temperature=temperature,
        provider=provider,
    )

    # 更新设计记忆
    if result.get("reply"):
        _update_design_context(project_id, stage, result["reply"])

    return result
