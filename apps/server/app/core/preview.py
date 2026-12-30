"""
预览服务器管理 - 支持静态和动态网站预览
"""

import asyncio
import logging
import os
import socket
from pathlib import Path

from app.core.workspace import get_project_dir, get_build_dir

logger = logging.getLogger(__name__)

# 全局预览进程注册表: project_id -> (port, process, preview_type)
_preview_servers: dict[str, tuple[int, asyncio.subprocess.Process, str]] = {}

_PORT_START = 3100
_PORT_END = 3999


def _get_bind_host() -> str:
    """获取预览服务器绑定的 Host（监听地址）"""
    return os.environ.get("PREVIEW_BIND_HOST", "0.0.0.0")


def _get_preview_url_host() -> str:
    """获取返回给前端的预览 URL Host（浏览器可访问的地址）"""
    return os.environ.get("PREVIEW_URL_HOST", "localhost")


def _get_project_port(project_id: str) -> int:
    """将项目 ID 映射为固定预览端口（3100-3999）
    优点：每个项目永远使用同一个端口，残留进程只会占用自己的端口，不会影响其他项目
    注意：使用 hashlib.md5 确保确定性（Python 的 hash() 在不同进程中结果不同）
    """
    import hashlib
    port_range = _PORT_END - _PORT_START + 1  # 900
    # 使用 md5 确保确定性哈希
    hash_val = int(hashlib.md5(project_id.encode()).hexdigest(), 16)
    return _PORT_START + (hash_val % port_range)
def _detect_preview_type(project_id: str) -> str:
    """检测项目类型：static / dynamic"""
    build_dir = get_build_dir(project_id)

    # 检查是否有动态服务器入口
    if (build_dir / ".output" / "server" / "index.mjs").exists():
        return "dynamic"
    if (build_dir / ".next" / "standalone" / "server.js").exists():
        return "dynamic"

    # 检查静态输出
    if (build_dir / ".output" / "public").exists():
        return "static"
    if (build_dir / "dist").exists():
        return "static"

    # 默认静态
    return "static"


async def _wait_for_port(host: str, port: int, timeout: float = 5.0, interval: float = 0.2) -> bool:
    """循环检测端口是否可连接"""
    deadline = asyncio.get_event_loop().time() + timeout
    while asyncio.get_event_loop().time() < deadline:
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port), timeout=interval
            )
            writer.close()
            await writer.wait_closed()
            return True
        except Exception:
            await asyncio.sleep(interval)
    return False


async def start_preview(project_id: str) -> dict:
    """启动项目的预览服务器（固定端口）"""
    build_dir = get_build_dir(project_id)
    port = _get_project_port(project_id)
    bind_host = _get_bind_host()
    url_host = _get_preview_url_host()

    # 如果已存在同项目的预览，先停止
    if project_id in _preview_servers:
        await stop_preview(project_id)

    # 检测固定端口是否被孤儿进程占用，如果是则强制清理
    port_occupied = False
    for host in ("0.0.0.0", "127.0.0.1"):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((host, port))
                s.close()
            except OSError:
                port_occupied = True
                break

    if port_occupied:
        logger.warning(f"[预览] 项目 {project_id} 的固定端口 {port} 被占用，尝试强制清理...")
        try:
            proc = await asyncio.create_subprocess_shell(
                f"fuser -k {port}/tcp 2>/dev/null || true",
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await asyncio.wait_for(proc.wait(), timeout=3)
            await asyncio.sleep(0.5)  # 等待端口释放
        except Exception:
            pass

    preview_type = _detect_preview_type(project_id)

    if preview_type == "dynamic":
        # 动态网站：启动生产服务器
        # 先读取项目的 .env 文件环境变量
        env_vars = dict(os.environ)
        dotenv_path = build_dir / ".env"
        if dotenv_path.exists():
            with open(dotenv_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if "=" in line:
                        key, value = line.split("=", 1)
                        val = value.strip().strip('"').strip("'")
                        # 将 DATABASE_URL 的相对路径转为绝对路径，避免 Prisma 在 .output 中运行时路径解析错误
                        if key.strip() == "DATABASE_URL" and val.startswith("file:./"):
                            rel_path = val[7:]  # 去掉 file:./
                            # Prisma 的 file: 路径通常相对于 schema.prisma 所在目录（通常是 prisma/）
                            # 先尝试 build_dir/prisma/rel_path，再尝试 build_dir/rel_path
                            prisma_db = (build_dir / "prisma" / rel_path).resolve()
                            root_db = (build_dir / rel_path).resolve()
                            if prisma_db.exists() and prisma_db.stat().st_size > 0:
                                abs_db = prisma_db
                            elif root_db.exists() and root_db.stat().st_size > 0:
                                abs_db = root_db
                            else:
                                # 默认使用 prisma 目录下的路径
                                abs_db = prisma_db
                            val = f"file:{abs_db}"
                        env_vars[key.strip()] = val

        if (build_dir / ".output" / "server" / "index.mjs").exists():
            # Nuxt 全栈
            cmd = ["node", ".output/server/index.mjs"]
            cwd = build_dir
            env = {
                **env_vars,
                "NITRO_PORT": str(port),
                "HOST": bind_host,
            }
        elif (build_dir / ".next" / "standalone" / "server.js").exists():
            # Next.js standalone
            cmd = ["node", ".next/standalone/server.js"]
            cwd = build_dir
            env = {
                **env_vars,
                "PORT": str(port),
                "HOST": bind_host,
            }
        else:
            raise RuntimeError("Dynamic server entry not found")

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=str(cwd),
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    else:
        # 静态网站：python http.server
        public_dir = build_dir / ".output" / "public"
        serve_dir = public_dir if public_dir.exists() else build_dir / "dist"
        if not serve_dir.exists():
            raise RuntimeError(
                "No build output found (.output/public or dist/). Please build first."
            )

        proc = await asyncio.create_subprocess_exec(
            "python", "-m", "http.server", str(port),
            cwd=str(serve_dir),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

    # 循环检测端口是否就绪（连接 127.0.0.1 检测，因为 0.0.0.0 在某些系统上无法用作 open_connection 的目标地址）
    if not await _wait_for_port("127.0.0.1", port, timeout=5.0):
        # 启动失败，清理
        try:
            proc.kill()
            await asyncio.wait_for(proc.wait(), timeout=3)
        except Exception:
            pass
        raise RuntimeError("Preview server failed to start within 5 seconds")

    if proc.returncode is not None and proc.returncode != 0:
        raise RuntimeError("Preview server exited immediately")

    _preview_servers[project_id] = (port, proc, preview_type)

    return {
        "project_id": project_id,
        "port": port,
        "url": f"http://{url_host}:{port}",
        "type": preview_type,
    }


async def stop_preview(project_id: str) -> dict:
    """停止项目的预览服务器（包含子进程清理）"""
    if project_id not in _preview_servers:
        return {"project_id": project_id, "stopped": False, "message": "No running preview"}

    port, proc, preview_type = _preview_servers.pop(project_id)
    pid = proc.pid

    # 检查进程是否还在运行
    if proc.returncode is not None:
        # 进程已经退出，无需清理
        return {"project_id": project_id, "stopped": True, "port": port, "type": preview_type, "message": "Process already exited"}

    # 1. 先 kill 父进程（SIGKILL，不可捕获）
    try:
        proc.kill()
        await asyncio.wait_for(proc.wait(), timeout=3)
    except (asyncio.TimeoutError, ProcessLookupError):
        pass

    # 2. 再清理可能的子进程（只在父进程存活时执行）
    try:
        # 验证 pid 是否仍然存在
        os.kill(pid, 0)
        await asyncio.create_subprocess_shell(
            f"pkill -P {pid}",
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
    except (ProcessLookupError, OSError):
        # 进程已经不存在，无需清理
        pass
    except Exception:
        pass

    return {"project_id": project_id, "stopped": True, "port": port, "type": preview_type}


async def restart_preview(project_id: str) -> dict:
    """重启预览服务器"""
    await stop_preview(project_id)
    return await start_preview(project_id)


def get_preview_info(project_id: str) -> dict | None:
    """获取正在运行的预览服务器信息"""
    if project_id not in _preview_servers:
        return None
    port, proc, preview_type = _preview_servers[project_id]
    if proc.returncode is not None:
        _preview_servers.pop(project_id, None)
        return None
    url_host = _get_preview_url_host()
    return {
        "project_id": project_id,
        "port": port,
        "url": f"http://{url_host}:{port}",
        "type": preview_type,
    }
