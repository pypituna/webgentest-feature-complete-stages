"""
AI 工具 - 文件操作
为 CodeAgent 提供工作区文件的读写和列表能力
"""

import json
from typing import Any

from app.core.workspace import safe_read, safe_write, list_project_files


def write_file(project_id: str, path: str, content: str) -> str:
    """
    将内容写入项目工作区的指定文件。
    如果文件夹不存在会自动创建。
    支持覆盖已有文件。
    """
    try:
        safe_write(project_id, path, content)
        return json.dumps({"success": True, "path": path, "message": f"文件已写入: {path}"}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"success": False, "path": path, "error": str(e)}, ensure_ascii=False)


def read_file(project_id: str, path: str) -> str:
    """
    读取项目工作区内指定文件的内容。
    如果文件不存在，返回空字符串。
    """
    try:
        content = safe_read(project_id, path)
        return json.dumps({"success": True, "path": path, "content": content}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"success": False, "path": path, "error": str(e)}, ensure_ascii=False)


def list_files(project_id: str) -> str:
    """
    列出项目工作区下的所有文件（不含 node_modules 和 .git）。
    """
    try:
        files = list_project_files(project_id)
        filtered = [
            f for f in files
            if not f.startswith("node_modules/")
            and not f.startswith(".git/")
            and not f.startswith("dist/")
            and not f.startswith("artifacts/")
            and not f.startswith("generated/")
            and not f.startswith(".build_output/")
        ]
        return json.dumps({"success": True, "files": filtered}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False)
