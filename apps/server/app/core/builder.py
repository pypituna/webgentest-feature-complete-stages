"""
本地构建器 - 支持多技术栈的 npm install 和构建
"""

import asyncio
import json
import logging
import subprocess
from pathlib import Path

from app.core.workspace import get_project_dir, GENERATED_DIR, get_build_dir

logger = logging.getLogger(__name__)


async def run_command(
    cmd: list[str],
    cwd: Path,
    timeout: int = 300,
) -> dict:
    """安全执行系统命令（带白名单校验）"""
    if not cmd:
        raise ValueError("Command is empty")

    executable = cmd[0]
    allowed = {"npm", "npx", "nuxt", "nuxi", "node", "pnpm", "yarn", "next", "astro"}
    if executable not in allowed:
        raise ValueError(f"Command '{executable}' is not in allowed list")

    # npx 后跟的子命令也需要检查
    if executable == "npx" and len(cmd) > 1:
        allowed_npx = {"nuxi", "next", "astro", "prisma"}
        if cmd[1] not in allowed_npx:
            raise ValueError(f"npx subcommand '{cmd[1]}' is not allowed")

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=str(cwd),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        raise RuntimeError(f"Command timed out after {timeout}s: {' '.join(cmd)}")

    return {
        "returncode": proc.returncode,
        "stdout": stdout.decode("utf-8", errors="replace"),
        "stderr": stderr.decode("utf-8", errors="replace"),
    }


async def install_dependencies(project_id: str) -> dict:
    """在项目目录执行 npm install（安装前清理可能损坏的 node_modules）"""
    project_dir = get_build_dir(project_id)
    if not (project_dir / "package.json").exists():
        raise FileNotFoundError("package.json not found, run codegen first")

    # 清理上一次可能中断的残留，避免 npm ENOTEMPTY 错误
    for name in ("node_modules", "package-lock.json"):
        path = project_dir / name
        if path.exists():
            if path.is_dir():
                import shutil
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)

    return await run_command(["npm", "install"], cwd=project_dir, timeout=300)


def _detect_tech_stack(project_id: str) -> str:
    """通过读取 package.json 推断技术栈"""
    project_dir = get_build_dir(project_id)
    pkg_path = project_dir / "package.json"
    if not pkg_path.exists():
        return "nuxt-static"  # 统一默认

    try:
        pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
        deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}

        if "next" in deps:
            return "nextjs"
        if "astro" in deps:
            return "astro"
        if "nuxt" in deps or "@nuxt/kit" in deps:
            # 区分静态 vs 全栈：检查是否有 Prisma 或后端框架
            if "prisma" in deps or "@prisma/client" in deps:
                return "nuxt-fullstack"
            return "nuxt-static"
    except Exception:
        pass

    return "nuxt-static"


async def build_project(project_id: str, tech_stack: str | None = None) -> dict:
    """根据技术栈执行构建"""
    project_dir = get_build_dir(project_id)

    if tech_stack is None:
        tech_stack = _detect_tech_stack(project_id)

    commands = {
        "nuxt-static": ["npx", "nuxi", "generate"],
        "nuxt-fullstack": ["npx", "nuxi", "build"],
        "nextjs": ["npx", "next", "build"],
        "astro": ["npx", "astro", "build"],
    }

    cmd = commands.get(tech_stack)
    if cmd is None:
        raise ValueError(f"Unknown tech_stack: {tech_stack}")

    result = await run_command(cmd, cwd=project_dir, timeout=300)

    # 记录使用的技术栈
    result["tech_stack"] = tech_stack
    return result


async def full_build(project_id: str, tech_stack: str | None = None) -> dict:
    """完整构建流程：install + [prisma init] + build"""
    project_dir = get_project_dir(project_id)

    # 1. npm install
    install_result = await install_dependencies(project_id)
    if install_result["returncode"] != 0:
        return {
            "success": False,
            "stage": "install",
            "stdout": install_result.get("stdout", ""),
            "stderr": install_result.get("stderr", ""),
            "install": install_result,
        }

    # 2. 检测并初始化 Prisma（如果存在 schema.prisma）
    prisma_schema = project_dir / "prisma" / "schema.prisma"
    if prisma_schema.exists():
        # 生成 Prisma Client
        prisma_generate = await run_command(
            ["npx", "prisma", "generate"],
            cwd=project_dir,
            timeout=120
        )
        # 推送数据库迁移（SQLite 用 db push 比 migrate 更快且不需要交互）
        prisma_push = await run_command(
            ["npx", "prisma", "db", "push", "--accept-data-loss"],
            cwd=project_dir,
            timeout=120
        )
        # 执行种子数据（如果有 seed.js 或 seed.ts）
        seed_js = project_dir / "prisma" / "seed.js"
        seed_ts = project_dir / "prisma" / "seed.ts"
        if seed_js.exists() or seed_ts.exists():
            await run_command(
                ["npx", "prisma", "db", "seed"],
                cwd=project_dir,
                timeout=60
            )

    # 3. 构建
    build_result = await build_project(project_id, tech_stack=tech_stack)
    success = build_result["returncode"] == 0

    # 4. Prisma 项目：构建完成后同步数据库到 .output
    # Nuxt build 会将 prisma/dev.db 打包进 .output，但可能是旧版本或空文件
    # 确保 .output 中的副本与项目根目录保持一致
    if prisma_schema.exists() and success:
        source_db = project_dir / "prisma" / "dev.db"
        # Nuxt 3 的 Prisma Client 通常被打包到 .output/server/node_modules/.prisma/client/
        output_db_paths = [
            project_dir / ".output" / "server" / "node_modules" / ".prisma" / "client" / "dev.db",
            project_dir / ".output" / "server" / "node_modules" / ".prisma" / "client" / "*.db",
        ]
        for output_db in output_db_paths:
            if output_db.is_dir():
                continue
            if "*" in str(output_db):
                import glob
                for matched in glob.glob(str(output_db)):
                    matched_path = Path(matched)
                    if source_db.exists() and matched_path.exists():
                        try:
                            import shutil
                            shutil.copy2(str(source_db), str(matched_path))
                            logger.info(f"[builder] 已同步数据库到 {matched_path}")
                        except Exception as e:
                            logger.warning(f"[builder] 数据库同步失败 {matched_path}: {e}")
            else:
                if source_db.exists() and output_db.parent.exists():
                    try:
                        import shutil
                        shutil.copy2(str(source_db), str(output_db))
                        logger.info(f"[builder] 已同步数据库到 {output_db}")
                    except Exception as e:
                        logger.warning(f"[builder] 数据库同步失败 {output_db}: {e}")

    return {
        "success": success,
        "stage": "build" if success else "build_failed",
        "stdout": build_result.get("stdout", ""),
        "stderr": build_result.get("stderr", ""),
        "install": install_result,
        "build": build_result,
    }
