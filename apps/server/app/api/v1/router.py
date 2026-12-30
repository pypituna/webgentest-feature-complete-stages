"""
API V1 路由汇总
"""

from fastapi import APIRouter

from app.api.v1.endpoints import projects, ai, stages, sse_chat, auth, ai_config, tasks

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(projects.router, prefix="/projects", tags=["projects"])
api_router.include_router(ai.router, prefix="/ai", tags=["ai"])
api_router.include_router(stages.router, prefix="/projects/{project_id}/stages", tags=["stages"])
api_router.include_router(sse_chat.router, prefix="/sse", tags=["sse-chat"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(ai_config.router, prefix="/settings/ai-config", tags=["ai-config"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])

# ---------------------------------------------------------------------------
# 异步任务模式 generate 接口（覆盖 stages 中的同步版本，解决超时问题）
# ---------------------------------------------------------------------------
from app.api.v1.endpoints.stages_generate_async import router as async_generate_router

# 注意：路径已经包含在 async_generate_router 中（/3/generate 等）
# 所以这里 prefix 只需要到 stages 层级
api_router.include_router(
    async_generate_router,
    prefix="/projects/{project_id}/stages",
    tags=["stages-async"],
)
