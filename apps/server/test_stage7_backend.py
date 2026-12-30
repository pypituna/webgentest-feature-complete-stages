"""
Stage 7 后端流程测试
测试 generate → build → preview 完整流程（Nuxt + Prisma + SQLite 方案）
"""

import asyncio
import json
import uuid
import time
from datetime import datetime

from app.database import AsyncSessionLocal
from app.models import Project, StageState, User
from sqlalchemy import select

# Phase 2 三种本地方案
PHASE2_OPTIONS = [
    {
        "id": "nuxt-prisma-local",
        "name": "Nuxt + Prisma + SQLite 全栈方案",
        "architecture": "ssr",
        "frontend_framework": "Nuxt 3",
        "backend_framework": "Nitro + Prisma",
        "database": "SQLite",
        "ui_library": "Tailwind CSS",
        "build_tool": "Nuxt",
        "deployment": "local",
        "reason": "全栈本地开发",
        "pros": ["全栈本地开发", "Prisma类型安全", "SQLite无需外部服务"],
        "cons": ["SQLite不适合高并发"],
        "local_preview": True,
        "external_services": [],
        "preview_note": "本地完整预览，端口5000"
    },
    {
        "id": "nuxt-static-local",
        "name": "Nuxt 纯前端静态方案",
        "architecture": "static",
        "frontend_framework": "Nuxt 3",
        "backend_framework": "none",
        "database": "none",
        "ui_library": "Tailwind CSS",
        "build_tool": "Nuxt",
        "deployment": "local",
        "reason": "纯静态部署",
        "pros": ["纯静态部署", "开发简单"],
        "cons": ["无后端功能"],
        "local_preview": True,
        "external_services": [],
        "preview_note": "本地静态预览，端口5000"
    },
    {
        "id": "astro-local",
        "name": "Astro 静态站点方案",
        "architecture": "static",
        "frontend_framework": "Astro 4",
        "backend_framework": "none",
        "database": "none",
        "ui_library": "Tailwind CSS",
        "build_tool": "Astro",
        "deployment": "local",
        "reason": "性能极佳",
        "pros": ["性能极佳", "岛屿架构"],
        "cons": ["动态功能需对接外部服务"],
        "local_preview": True,
        "external_services": [],
        "preview_note": "本地静态预览，端口5000"
    }
]

# Stage 1 输出数据
STAGE1_OUTPUT = {
    "project_type": "ecommerce",
    "pages": [
        {"id": "home", "name": "首页", "type": "landing"},
        {"id": "products", "name": "商品列表", "type": "list"},
        {"id": "product", "name": "商品详情", "type": "detail"},
        {"id": "cart", "name": "购物车", "type": "cart"},
        {"id": "about", "name": "关于我们", "type": "about"},
        {"id": "contact", "name": "联系我们", "type": "contact"}
    ],
    "features": [
        {"id": "f1", "name": "商品浏览", "priority": "high"},
        {"id": "f2", "name": "购物车", "priority": "high"},
        {"id": "f3", "name": "用户登录", "priority": "medium"}
    ],
    "style_guide": {
        "theme": "modern",
        "primary_color": "#3b82f6",
        "background_color": "#ffffff",
        "text_color": "#1f2937"
    },
    "business_info": {
        "site_name": "优质商城",
        "author_name": "开发者",
        "slogan": "精选优质商品，品质生活",
        "contact_email": "contact@example.com"
    }
}

# Stage 3 输出数据（简化版页面结构）
STAGE3_OUTPUT = {
    "options": [{
        "id": "opt-ecommerce",
        "name": "电商全栈方案",
        "pages": [
            {
                "id": "home",
                "name": "首页",
                "route": "/",
                "layout": "default",
                "sections": [
                    {"id": "hero", "name": "Hero区域", "type": "hero", "order": 1, "layout_template": "full-width"},
                    {"id": "featured", "name": "推荐商品", "type": "product-grid", "order": 2}
                ]
            },
            {
                "id": "products",
                "name": "商品列表",
                "route": "/products",
                "layout": "default",
                "sections": [
                    {"id": "filters", "name": "筛选区", "type": "filters", "order": 1},
                    {"id": "grid", "name": "商品网格", "type": "product-grid", "order": 2}
                ]
            },
            {
                "id": "product",
                "name": "商品详情",
                "route": "/products/[id]",
                "layout": "default",
                "sections": [
                    {"id": "detail", "name": "商品详情", "type": "product-detail", "order": 1}
                ]
            },
            {
                "id": "cart",
                "name": "购物车",
                "route": "/cart",
                "layout": "default",
                "sections": [
                    {"id": "items", "name": "购物车商品", "type": "cart-items", "order": 1}
                ]
            },
            {
                "id": "about",
                "name": "关于我们",
                "route": "/about",
                "layout": "default",
                "sections": [
                    {"id": "content", "name": "内容区", "type": "text", "order": 1}
                ]
            },
            {
                "id": "contact",
                "name": "联系我们",
                "route": "/contact",
                "layout": "default",
                "sections": [
                    {"id": "form", "name": "联系表单", "type": "contact-form", "order": 1}
                ]
            }
        ]
    }],
    "selected_option_id": "opt-ecommerce"
}

# Stage 4 输出数据（组件选择）
STAGE4_OUTPUT = {
    "options": [{
        "id": "opt-components",
        "pages": STAGE3_OUTPUT["options"][0]["pages"]
    }],
    "selected_option_id": "opt-components"
}

# Stage 5 输出数据（样式）
STAGE5_OUTPUT = {
    "options": [{
        "id": "opt-style",
        "global_styles": {
            "primary_color": "#3b82f6",
            "background_color": "#ffffff",
            "text_color": "#1f2937",
            "font_family": "Inter, sans-serif"
        }
    }],
    "selected_option_id": "opt-style"
}

# Stage 6 输出数据（交互）
STAGE6_OUTPUT = {
    "options": [{
        "id": "opt-interaction",
        "pages": []
    }],
    "selected_option_id": "opt-interaction"
}


async def create_test_project():
    """创建测试项目并填充 Stage 1-6 数据"""
    async with AsyncSessionLocal() as db:
        # 查找或创建测试用户
        result = await db.execute(select(User).where(User.username == "glmtest"))
        user = result.scalar_one_or_none()
        if not user:
            user = User(
                id=str(uuid.uuid4()),
                username="glmtest",
                hashed_password="test",
                is_active=True
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
        
        user_id = user.id
        
        # 创建项目
        project = Project(
            id=str(uuid.uuid4()),
            owner_id=user_id,
            name="Nuxt Prisma 全栈测试",
            description="测试 Nuxt + Prisma + SQLite 方案的完整流程",
            status="draft",
            current_stage=6
        )
        db.add(project)
        await db.commit()
        await db.refresh(project)
        
        project_id = project.id
        print(f"项目 ID: {project_id}")
        
        # 创建 Stage 1
        stage1 = StageState(
            id=str(uuid.uuid4()),
            project_id=project_id,
            stage_number=1,
            status="completed",
            input_data={},
            output_data=STAGE1_OUTPUT
        )
        db.add(stage1)
        
        # 创建 Stage 2（选择 nuxt-prisma-local）
        stage2 = StageState(
            id=str(uuid.uuid4()),
            project_id=project_id,
            stage_number=2,
            status="completed",
            input_data={},
            output_data={
                "options": PHASE2_OPTIONS,
                "selected_option_id": "nuxt-prisma-local"
            }
        )
        db.add(stage2)
        
        # 创建 Stage 3
        stage3 = StageState(
            id=str(uuid.uuid4()),
            project_id=project_id,
            stage_number=3,
            status="completed",
            input_data={},
            output_data=STAGE3_OUTPUT
        )
        db.add(stage3)
        
        # 创建 Stage 4
        stage4 = StageState(
            id=str(uuid.uuid4()),
            project_id=project_id,
            stage_number=4,
            status="completed",
            input_data={},
            output_data=STAGE4_OUTPUT
        )
        db.add(stage4)
        
        # 创建 Stage 5
        stage5 = StageState(
            id=str(uuid.uuid4()),
            project_id=project_id,
            stage_number=5,
            status="completed",
            input_data={},
            output_data=STAGE5_OUTPUT
        )
        db.add(stage5)
        
        # 创建 Stage 6
        stage6 = StageState(
            id=str(uuid.uuid4()),
            project_id=project_id,
            stage_number=6,
            status="completed",
            input_data={},
            output_data=STAGE6_OUTPUT
        )
        db.add(stage6)
        
        await db.commit()
        
        return project_id


async def test_stage7_backend():
    """测试 Stage 7 后端流程"""
    print("=" * 60)
    print("Stage 7 后端流程测试")
    print("Nuxt + Prisma + SQLite 方案")
    print("=" * 60)
    
    # 1. 创建测试项目
    print("\n[Step 1] 创建测试项目...")
    project_id = await create_test_project()
    print(f"项目 ID: {project_id}")
    
    # 2. 测试 generate（通过 API）
    print("\n[Step 2] 测试 Stage 7 generate...")
    
    # 需要通过 HTTP API 调用，因为 generate 使用了 CodeAgent
    import httpx
    
    async with httpx.AsyncClient(timeout=300.0) as client:
        # 先登录获取 token
        login_resp = await client.post(
            "http://localhost:8000/api/v1/auth/login",
            json={"username": "glmtest", "password": "glmtest123"}
        )
        if login_resp.status_code != 200:
            # 注册用户
            register_resp = await client.post(
                "http://localhost:8000/api/v1/auth/register",
                json={"username": "glmtest", "password": "glmtest123"}
            )
            token = register_resp.json().get("access_token")
        else:
            token = login_resp.json().get("access_token")
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # 调用 Stage 7 generate
        print(f"调用 /api/v1/projects/{project_id}/stages/7/generate...")
        start = time.time()
        
        gen_resp = await client.post(
            f"http://localhost:8000/api/v1/projects/{project_id}/stages/7/generate",
            headers=headers
        )
        
        elapsed = time.time() - start
        print(f"响应状态: {gen_resp.status_code}")
        print(f"耗时: {elapsed:.2f}s")
        
        if gen_resp.status_code == 200:
            gen_data = gen_resp.json()
            print(f"任务 ID: {gen_data.get('task_id')}")
            
            # 轮询任务结果
            task_id = gen_data.get("task_id")
            if task_id:
                for i in range(60):  # 最多等待 60 次
                    await asyncio.sleep(3)
                    task_resp = await client.get(
                        f"http://localhost:8000/api/v1/tasks/{task_id}",
                        headers=headers
                    )
                    task_data = task_resp.json()
                    status = task_data.get("status")
                    print(f"  任务状态: {status}")
                    
                    if status == "completed":
                        print(f"  ✅ 生成完成")
                        result = task_data.get("result", {})
                        print(f"  生成文件: {result.get('generated_files', [])[:5]}...")
                        break
                    elif status == "failed":
                        print(f"  ❌ 生成失败: {task_data.get('error')}")
                        return False
        else:
            print(f"❌ 生成失败: {gen_resp.text}")
            return False
        
        # 3. 测试 build
        print("\n[Step 3] 测试 Stage 7 build...")
        build_resp = await client.post(
            f"http://localhost:8000/api/v1/projects/{project_id}/stages/7/build",
            headers=headers
        )
        print(f"响应状态: {build_resp.status_code}")
        if build_resp.status_code == 200:
            print(f"✅ 构建成功: {build_resp.json()}")
        else:
            print(f"❌ 构建失败: {build_resp.text}")
        
        # 4. 测试 preview
        print("\n[Step 4] 测试 Stage 7 preview...")
        preview_resp = await client.post(
            f"http://localhost:8000/api/v1/projects/{project_id}/stages/7/preview",
            headers=headers
        )
        print(f"响应状态: {preview_resp.status_code}")
        if preview_resp.status_code == 200:
            preview_data = preview_resp.json()
            print(f"✅ 预览启动成功")
            print(f"预览 URL: {preview_data.get('url')}")
        else:
            print(f"❌ 预览失败: {preview_resp.text}")
        
        return True


if __name__ == "__main__":
    asyncio.run(test_stage7_backend())