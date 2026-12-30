"""
工作区管理 - 项目代码生成目录

目录结构:
  project-{id}/
  ├── artifacts/      ← Stage 1-6 中间产物（Stage 7 不清理）
  ├── generated/      ← Stage 7 生成代码（Stage 7 只清理这个目录）
  └── .build_output/  ← 构建产物（可选）
"""

import os
from pathlib import Path

from app.config import get_settings


_settings = get_settings()
_PROJECT_ROOT = Path(__file__).resolve().parents[4]
WORKSPACE_ROOT = _PROJECT_ROOT / _settings.WORKSPACE_DIR

# 子目录常量
ARTIFACTS_DIR = "artifacts"
GENERATED_DIR = "generated"


def get_project_dir(project_id: str) -> Path:
    """获取项目工作目录"""
    return WORKSPACE_ROOT / f"project-{project_id}"


def ensure_project_dir(project_id: str) -> Path:
    """确保项目工作目录及其子目录存在"""
    project_dir = get_project_dir(project_id)
    project_dir.mkdir(parents=True, exist_ok=True)
    (project_dir / ARTIFACTS_DIR).mkdir(exist_ok=True)
    (project_dir / GENERATED_DIR).mkdir(exist_ok=True)
    return project_dir


def get_artifacts_dir(project_id: str) -> Path:
    """获取 Stage 1-6 产物目录"""
    project_dir = get_project_dir(project_id)
    artifacts = project_dir / ARTIFACTS_DIR
    artifacts.mkdir(exist_ok=True)
    return artifacts


def get_generated_dir(project_id: str) -> Path:
    """获取 Stage 7 生成代码目录"""
    project_dir = get_project_dir(project_id)
    generated = project_dir / GENERATED_DIR
    generated.mkdir(exist_ok=True)
    return generated


def get_build_dir(project_id: str) -> Path:
    """获取实际包含 package.json 的构建目录
    优先 generated/ 子目录（新项目），回退到项目根目录（老项目兼容）
    """
    project_dir = get_project_dir(project_id)
    gen_dir = project_dir / GENERATED_DIR
    if (gen_dir / "package.json").exists():
        return gen_dir
    return project_dir


def safe_write(project_id: str, relative_path: str, content: str) -> Path:
    """安全写入文件到项目工作区"""
    project_dir = ensure_project_dir(project_id)
    file_path = (project_dir / relative_path).resolve()
    # 防止目录穿越
    if not str(file_path).startswith(str(project_dir)):
        raise ValueError(f"Invalid relative path: {relative_path}")
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8")
    return file_path


def safe_read(project_id: str, relative_path: str) -> str:
    """安全读取项目工作区文件"""
    project_dir = get_project_dir(project_id)
    file_path = (project_dir / relative_path).resolve()
    if not str(file_path).startswith(str(project_dir)):
        raise ValueError(f"Invalid relative path: {relative_path}")
    if not file_path.exists():
        return ""
    return file_path.read_text(encoding="utf-8")


_EXCLUDE_DIRS = frozenset({"node_modules", ".nuxt", ".output", ".next", ".git", "dist", "__pycache__"})

def list_project_files(project_id: str) -> list[str]:
    """列出项目工作区下的所有文件（相对路径，排除 node_modules 等）"""
    project_dir = get_project_dir(project_id)
    if not project_dir.exists():
        return []
    files = []
    for p in project_dir.rglob("*"):
        if p.is_file() and not any(part in _EXCLUDE_DIRS for part in p.parts):
            files.append(str(p.relative_to(project_dir)))
    return sorted(files)
