"""
FastAPI 应用入口
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.api.v1.router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    print(f"[START] {get_settings().APP_NAME} v{get_settings().APP_VERSION} 启动中...")
    
    # 初始化数据库
    await init_db()
    print("[START] 数据库初始化完成")

    # 启动时清理上次运行残留的预览进程
    await _cleanup_stale_previews()
    
    yield
    
    print("[STOP] 应用关闭，清理资源...")
    # 关闭时清理所有运行中的预览服务器
    await _cleanup_all_previews()


async def _cleanup_stale_previews():
    """启动时清理残留的预览进程（可能是上次运行未正常退出留下的）"""
    import asyncio
    import socket

    # 检查 3100-3999 范围内是否有端口被占用（同时检测 127.0.0.1 和 0.0.0.0）
    occupied_ports = []
    for port in range(3100, 4000):
        for host in ("127.0.0.1", "0.0.0.0"):
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(0.05)
                    result = s.connect_ex((host, port))
                    if result == 0:
                        occupied_ports.append(port)
                        break
            except Exception:
                pass

    if not occupied_ports:
        print("[START] 未检测到残留预览端口 (3100-3999)，跳过清理")
        return

    print(f"[START] 检测到残留预览端口: {occupied_ports}，执行清理...")
    # 使用 fuser 根据端口 kill 进程（更精确）
    for port in occupied_ports:
        try:
            proc = await asyncio.create_subprocess_shell(
                f"fuser -k {port}/tcp 2>/dev/null || true",
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await asyncio.wait_for(proc.wait(), timeout=3)
        except Exception:
            pass

    # 再用 pkill 补刀（模式覆盖更全）
    for pattern in [
        "node .output/server",
        "node .output/server/index.mjs",
        "python -m http.server",
    ]:
        try:
            proc = await asyncio.create_subprocess_shell(
                f"pkill -f '{pattern}'",
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await asyncio.wait_for(proc.wait(), timeout=2)
        except Exception:
            pass

    print("[START] 残留预览进程清理完成")


async def _cleanup_all_previews():
    """关闭时清理所有注册的预览服务器"""
    try:
        from app.core.preview import _preview_servers, stop_preview
        project_ids = list(_preview_servers.keys())
        for pid in project_ids:
            try:
                await stop_preview(pid)
            except Exception:
                pass
    except Exception:
        pass


def create_app() -> FastAPI:
    """创建FastAPI应用实例"""
    settings = get_settings()
    
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="AI驱动的网站生成器后端API",
        lifespan=lifespan,
        debug=settings.DEBUG
    )
    
    # 配置CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS_LIST,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # 注册路由
    @app.get("/")
    async def root():
        return {
            "name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "status": "running"
        }
    
    @app.get("/health")
    async def health_check():
        """健康检查接口"""
        return {"status": "healthy"}
    
    # 注册API路由
    app.include_router(api_router)
    
    return app


# 创建应用实例
app = create_app()


if __name__ == "__main__":
    import uvicorn
    
    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=False
    )
