"""
CodeAgent - 轻量版 AI 代码生成 Agent

负责调度 LLM 以工具调用方式完成代码生成和构建。
支持的工具：write_file, read_file, run_terminal
"""

import json
import asyncio
from typing import Optional

from app.ai_provider import get_provider
from app.tools.file_tool import write_file, read_file, list_files
from app.tools.terminal_tool import run_terminal


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "将内容写入项目工作区的指定文件路径。会自动创建所需目录。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "相对于项目根目录的文件路径，如 pages/index.vue"},
                    "content": {"type": "string", "description": "文件完整内容"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取项目工作区内指定文件的内容。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "相对于项目根目录的文件路径"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "列出项目工作区下的所有文件列表。",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_terminal",
            "description": "在项目工作区内执行一个安全的终端命令。支持 npm, npx, nuxi, node, git, pnpm, yarn, ls, mkdir, cp, mv, rm, echo, cat 等。",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "要执行的完整命令字符串，如 'npm install' 或 'npx nuxi generate'"},
                    "timeout": {"type": "integer", "description": "超时时间（秒），默认300", "default": 300},
                },
                "required": ["command"],
            },
        },
    },
]


async def _dispatch_tool(project_id: str, name: str, arguments: dict) -> str:
    """分发工具调用 - 异步版本"""
    if name == "write_file":
        path = arguments.get("path") or arguments.get("file_path") or arguments.get("filename")
        content = arguments.get("content")
        if not path:
            return json.dumps({"success": False, "error": "write_file 缺少 path 参数"}, ensure_ascii=False)
        if not content:
            return json.dumps({"success": False, "error": "write_file 缺少 content 参数"}, ensure_ascii=False)
        return write_file(project_id, path, content)
    elif name == "read_file":
        path = arguments.get("path") or arguments.get("file_path")
        if not path:
            return json.dumps({"success": False, "error": "read_file 缺少 path 参数"}, ensure_ascii=False)
        return read_file(project_id, path)
    elif name == "list_files":
        return list_files(project_id)
    elif name == "run_terminal":
        command = arguments.get("command")
        if not command:
            return json.dumps({"success": False, "error": "run_terminal 缺少 command 参数"}, ensure_ascii=False)
        return await run_terminal(project_id, command, arguments.get("timeout", 300))
    else:
        return json.dumps({"success": False, "error": f"Unknown tool: {name}"}, ensure_ascii=False)


async def run_code_agent(
    system_prompt: str,
    messages: list[dict],
    project_id: str,
    max_iterations: int = 15,
    max_tokens: Optional[int] = 16384,
    temperature: float = 0.3,
    provider = None,  # 允许外部传入自定义 provider
) -> dict:
    """
    运行轻量 CodeAgent 循环。

    返回：
    {
        "reply": str,           # AI 最终的文字回复
        "tool_calls": list,     # 工具调用日志
        "messages": list,       # 完整的对话历史（可持久化）
    }
    """
    if provider is None:
        provider = get_provider(temperature=temperature)
    conversation = [{"role": "system", "content": system_prompt}]
    conversation.extend(messages)

    tool_calls_log = []

    for iteration in range(max_iterations):
        print(f"[DEBUG] CodeAgent iteration {iteration + 1}/{max_iterations}")
        response = await provider.client.chat.completions.create(
            model=provider.model,
            messages=conversation,
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
            temperature=provider.temperature,
            max_tokens=max_tokens,
        )

        message = response.choices[0].message

        # 如果没有工具调用，直接返回
        if not message.tool_calls:
            conversation.append({"role": "assistant", "content": message.content or ""})
            return {
                "reply": message.content or "",
                "tool_calls": tool_calls_log,
                "messages": conversation[1:],  # 去掉 system prompt
            }

        # 先加入 assistant 的 tool_calls 消息
        conversation.append({
            "role": "assistant",
            "content": message.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in message.tool_calls
            ],
        })

        # 执行每个工具 - 使用异步调用
        for tc in message.tool_calls:
            func_name = tc.function.name
            try:
                args = json.loads(tc.function.arguments)
            except json.JSONDecodeError:
                args = {}

            # 异步调用工具
            result = await _dispatch_tool(project_id, func_name, args)
            tool_calls_log.append({
                "name": func_name,
                "arguments": args,
                "result": result,
            })

            conversation.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": result,
            })

    # 超出迭代次数
    return {
        "reply": "Agent 达到最大迭代次数，任务未完成。",
        "tool_calls": tool_calls_log,
        "messages": conversation[1:],
    }
