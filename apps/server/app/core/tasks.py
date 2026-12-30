"""
简易异步任务管理器

用于将长时间运行的 AI generate 操作转为异步任务，
规避 FastAPI 请求超时。
"""

import asyncio
import time
import uuid
from typing import Any, Callable, Dict, Optional


class TaskManager:
    def __init__(self, ttl: int = 3600):
        self._tasks: Dict[str, Dict[str, Any]] = {}
        self._lock = asyncio.Lock()
        self._ttl = ttl  # 秒

    async def create_task(
        self,
        func: Callable,
        *args,
        **kwargs,
    ) -> str:
        """创建异步任务，返回 task_id"""
        task_id = f"task-{uuid.uuid4().hex[:12]}"
        now = time.time()
        async with self._lock:
            self._tasks[task_id] = {
                "id": task_id,
                "status": "pending",
                "result": None,
                "error": None,
                "created_at": now,
                "updated_at": now,
            }

        # 启动后台协程执行
        asyncio.create_task(self._run_wrapper(task_id, func, *args, **kwargs))
        return task_id

    async def _run_wrapper(
        self,
        task_id: str,
        func: Callable,
        *args,
        **kwargs,
    ):
        now = time.time()
        async with self._lock:
            if task_id in self._tasks:
                self._tasks[task_id]["status"] = "running"
                self._tasks[task_id]["updated_at"] = now

        try:
            result = await func(*args, **kwargs)
            async with self._lock:
                self._tasks[task_id]["status"] = "completed"
                self._tasks[task_id]["result"] = result
                self._tasks[task_id]["updated_at"] = time.time()
        except Exception as e:
            import traceback
            error_detail = f"{str(e)}\n{traceback.format_exc()}"
            async with self._lock:
                self._tasks[task_id]["status"] = "failed"
                self._tasks[task_id]["error"] = error_detail
                self._tasks[task_id]["updated_at"] = time.time()

    async def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取任务状态"""
        await self._cleanup()
        async with self._lock:
            return self._tasks.get(task_id)

    async def _cleanup(self):
        """清理过期任务"""
        now = time.time()
        cutoff = now - self._ttl
        async with self._lock:
            expired = [tid for tid, t in self._tasks.items() if t["updated_at"] < cutoff]
            for tid in expired:
                del self._tasks[tid]


# 全局实例
task_manager = TaskManager()
