"""
AI 工具 - 终端命令执行
为 CodeAgent 提供工作区内的安全终端命令执行能力
"""

import asyncio
import json
import shutil
from pathlib import Path

from app.core.workspace import get_project_dir


def _validate_command(command: str) -> list[str]:
    """验证并拆分命令，返回 token 列表。只允许特定安全命令。"""
    # 简单按空格拆分（不支持 shell 特殊字符，意图如此）
    parts = command.strip().split()
    if not parts:
        raise ValueError("Command is empty")

    executable = parts[0]
    # 白名单：只允许跟前端构建/部署相关的命令
    allowed = {"npm", "npx", "nuxt", "nuxi", "node", "git", "pnpm", "yarn", "echo", "cat", "ls", "mkdir", "cp", "mv", "rm"}
    if executable not in allowed:
        raise ValueError(f"Command '{executable}' is not in allowed list: {allowed}")

    # 额外安全检查：防止 rm -rf / 等危险操作
    if executable == "rm":
        # 不允许 rm -rf /
        for p in parts[1:]:
            if p == "/" or p.startswith("/") and len(p) <= 1:
                raise ValueError("Dangerous rm command detected")

    return parts


async def run_terminal(project_id: str, command: str, timeout: int = 300) -> str:
    """
    在项目工作区内执行一个安全的终端命令。
    支持的命令包括: npm, npx, nuxi, node, git, pnpm, yarn, echo, cat, ls, mkdir, cp, mv, rm
    """
    try:
        cmd_parts = _validate_command(command)
    except ValueError as e:
        return json.dumps({"success": False, "command": command, "error": str(e)}, ensure_ascii=False)

    project_dir = get_project_dir(project_id)
    project_dir.mkdir(parents=True, exist_ok=True)

    proc = await asyncio.create_subprocess_exec(
        *cmd_parts,
        cwd=str(project_dir),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        return json.dumps({
            "success": False,
            "command": command,
            "error": f"Command timed out after {timeout}s"
        }, ensure_ascii=False)

    return json.dumps({
        "success": proc.returncode == 0,
        "command": command,
        "returncode": proc.returncode,
        "stdout": stdout.decode("utf-8", errors="replace"),
        "stderr": stderr.decode("utf-8", errors="replace"),
    }, ensure_ascii=False)
