"""Git 操作封装：初始化、提交、推送至云端仓库。"""

import asyncio
import logging
import os
from pathlib import Path
from typing import Optional

from app.core.workspace import get_project_dir

logger = logging.getLogger(__name__)


async def _run_git(project_id: str, *args: str) -> tuple[str, str, int]:
    """执行 git 命令，返回 (stdout, stderr, returncode)。"""
    project_dir = get_project_dir(project_id)
    cmd = ["git", *args]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=project_dir,
    )
    stdout, stderr = await proc.communicate()
    return (
        stdout.decode("utf-8", errors="replace").strip(),
        stderr.decode("utf-8", errors="replace").strip(),
        proc.returncode or 0,
    )


async def init_repo(project_id: str) -> dict:
    """初始化 Git 仓库（若已存在则跳过）。"""
    project_dir = get_project_dir(project_id)
    git_dir = project_dir / ".git"
    if git_dir.exists():
        return {"status": "skipped", "msg": "代码库已初始化，跳过"}
    
    stdout, stderr, code = await _run_git(project_id, "init", "-b", "main")
    if code == 0:
        # 配置默认用户（避免 git commit 报错）
        await _run_git(project_id, "config", "user.name", "AIWebGen")
        await _run_git(project_id, "config", "user.email", "aiwebgen@local")
        return {"status": "ok", "msg": "代码库初始化成功"}
    return {"status": "error", "msg": f"初始化失败: {stderr}"}


async def set_remote(project_id: str, remote_url: str) -> dict:
    """设置或更新远程仓库地址。"""
    # 检查 remote origin 是否存在
    stdout, _, code = await _run_git(project_id, "remote", "get-url", "origin")
    if code == 0 and stdout:
        # 已存在，更新地址
        _, stderr, code = await _run_git(project_id, "remote", "set-url", "origin", remote_url)
    else:
        # 不存在，添加
        _, stderr, code = await _run_git(project_id, "remote", "add", "origin", remote_url)
    
    if code == 0:
        return {"status": "ok", "msg": f"远程仓库地址已配置"}
    return {"status": "error", "msg": f"配置远程仓库失败: {stderr}"}


async def commit_all(project_id: str) -> dict:
    """暂存所有更改并提交。"""
    # 检查是否有变更
    status_out, _, _ = await _run_git(project_id, "status", "--porcelain")
    if not status_out:
        return {"status": "skipped", "msg": "没有需要提交的更改"}
    
    # 创建 .gitignore 排除大文件
    project_dir = get_project_dir(project_id)
    gitignore = project_dir / ".gitignore"
    ignore_content = """
node_modules/
.nuxt/
.output/
dist/
.git/
.env
.DS_Store
*.log
"""
    if not gitignore.exists():
        gitignore.write_text(ignore_content)

    await _run_git(project_id, "add", "-A")
    stdout, stderr, code = await _run_git(
        project_id, "commit", "-m", "AIWebGen: Auto-generated project update"
    )
    if code == 0:
        return {"status": "ok", "msg": "代码已提交"}
    return {"status": "error", "msg": f"提交失败: {stderr}"}


async def push_to_remote(project_id: str, remote_url: str, token: str) -> dict:
    """推送到远程仓库。使用 Token 认证。"""
    # 构造带 Token 的 URL (https://oauth2:TOKEN@host/path)
    # 注意：不要记录到日志
    import re
    if token:
        # 替换 URL 中的 https:// 为 https://oauth2:TOKEN@
        if "://" in remote_url:
            parts = remote_url.split("://", 1)
            auth_url = f"{parts[0]}://oauth2:{token}@{parts[1]}"
        else:
            auth_url = f"https://oauth2:{token}@{remote_url}"
    else:
        auth_url = remote_url

    # 将 origin 远程地址设置为认证地址（关键修复：否则 Git 在非交互模式下无法获取凭证）
    _, stderr, rc = await _run_git(project_id, "remote", "set-url", "origin", auth_url)
    if rc != 0:
        return {"status": "error", "msg": f"配置认证 URL 失败: {stderr}"}

    # 检查是否已关联 upstream
    _, _, code = await _run_git(project_id, "config", "--get", "branch.main.remote")
    if code != 0:
        # 首次推送，设置 upstream
        push_args = ["push", "-u", "origin", "main"]
    else:
        push_args = ["push"]

    stdout, stderr, code = await _run_git(project_id, *push_args)
    # 替换 stderr 中的 token 防止泄露
    if token:
        stderr = stderr.replace(token, "****")
        stdout = stdout.replace(token, "****")

    if code == 0:
        return {"status": "ok", "msg": "推送成功！代码已同步至云端仓库。"}
    return {"status": "error", "msg": f"推送失败: {stderr}"}
