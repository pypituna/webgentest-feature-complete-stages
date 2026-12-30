"""
项目管理 API - 所有操作需登录，写操作需 owner 权限
"""

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user_required
from app.models import Project, StageState, User
from app.schemas import ProjectCreate, ProjectOut, ProjectUpdate

router = APIRouter()


def _check_owner(project: Project, user: User) -> None:
    """检查用户是否为项目 owner"""
    if project.owner_id and project.owner_id != user.id:
        raise HTTPException(status_code=403, detail="无权操作此项目")


@router.get("/", response_model=List[ProjectOut])
async def list_projects(
    current_user: User = Depends(get_current_user_required),
    db: AsyncSession = Depends(get_db),
):
    """获取当前用户的项目列表"""
    result = await db.execute(
        select(Project)
        .where(Project.owner_id == current_user.id)
        .order_by(Project.created_at.desc())
    )
    return result.scalars().all()


@router.post("/", response_model=ProjectOut)
async def create_project(
    project: ProjectCreate,
    current_user: User = Depends(get_current_user_required),
    db: AsyncSession = Depends(get_db),
):
    """创建项目"""
    db_project = Project(
        id=str(uuid.uuid4()),
        name=project.name,
        description=project.description or "",
        status="draft",
        current_stage=0,
        owner_id=current_user.id,
    )
    db.add(db_project)
    await db.commit()
    await db.refresh(db_project)
    return db_project


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(
    project_id: str,
    current_user: User = Depends(get_current_user_required),
    db: AsyncSession = Depends(get_db),
):
    """获取项目详情"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    _check_owner(project, current_user)
    return project


@router.put("/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: str,
    project: ProjectUpdate,
    current_user: User = Depends(get_current_user_required),
    db: AsyncSession = Depends(get_db),
):
    """更新项目 - 仅 owner"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    db_project = result.scalar_one_or_none()
    if not db_project:
        raise HTTPException(status_code=404, detail="Project not found")
    _check_owner(db_project, current_user)

    update_data = project.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_project, key, value)

    await db.commit()
    await db.refresh(db_project)
    return db_project


@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    current_user: User = Depends(get_current_user_required),
    db: AsyncSession = Depends(get_db),
):
    """删除项目 - 仅 owner，同时删除工作区和所有关联数据"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    _check_owner(project, current_user)

    # 删除关联的 stage_states
    from sqlalchemy import delete as sql_delete
    await db.execute(sql_delete(StageState).where(StageState.project_id == project_id))

    # 删除工作区目录
    from pathlib import Path
    workspace_dir = Path.home() / "projects" / "webgentest" / "workspace" / f"project-{project_id}"
    if workspace_dir.exists():
        import shutil
        shutil.rmtree(workspace_dir, ignore_errors=True)

    # 删除项目记录
    await db.delete(project)
    await db.commit()
    return {"message": "Project deleted successfully"}
