"""
测试 Stage 2 真实 LLM 调用（GLM-5-Turbo）
验证 Phase 2 本地方案能否正常生成
"""

import asyncio
import json
import time
from app.ai_provider import get_provider
from app.config import get_settings

async def test_stage2_recommend():
    """测试 Stage 2 recommend 端点的核心逻辑"""
    settings = get_settings()
    print(f"当前模型: {settings.AI_MODEL}")
    print(f"端点: {settings.AI_BASE_URL}")
    
    provider = get_provider()
    
    # Phase 2 Prompt（已更新）
    TECH_STACK_RECOMMEND_PROMPT = """你是一位资深全栈架构师。请根据以下 Stage 1 的需求分析结果，为用户生成 **恰好 3 个本地预览方案**。

**【重要】必须严格输出以下三种方案，不要自行发挥**：

方案1（全栈本地）：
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
  "reason": "全栈本地开发，Prisma ORM简化数据库操作",
  "pros": ["全栈本地开发", "Prisma类型安全", "SQLite无需外部服务"],
  "cons": ["SQLite不适合高并发"],
  "local_preview": true,
  "external_services": [],
  "preview_note": "本地完整预览，端口5000"
}

方案2（纯前端静态）：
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
  "reason": "纯静态部署，适合展示型网站",
  "pros": ["纯静态部署", "开发简单", "加载速度快"],
  "cons": ["无后端功能", "需要对接外部API"],
  "local_preview": true,
  "external_services": [],
  "preview_note": "本地静态预览，端口5000"
}

方案3（Astro静态）：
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
  "reason": "性能极佳，适合内容型网站",
  "pros": ["性能极佳", "岛屿架构优化", "适合内容型网站"],
  "cons": ["动态功能需对接外部服务"],
  "local_preview": true,
  "external_services": [],
  "preview_note": "本地静态预览，端口5000"
}

**输出要求**：
- 必须输出**纯JSON数组**，包含以上三个方案对象
- 不要包含 markdown 代码块或其他说明文字
- 字段内容可以微调（如根据 project_type 调整 reason），但 id、name、架构组合必须保持不变
- 每个方案必须包含 local_preview、external_services、preview_note 字段

请只输出 JSON 数组。
"""
    
    # 模拟 Stage 1 输出
    stage1_output = {
        "project_type": "blog",
        "pages": [
            {"id": "home", "name": "首页", "type": "landing"},
            {"id": "articles", "name": "文章列表", "type": "list"},
            {"id": "article", "name": "文章详情", "type": "detail"},
            {"id": "about", "name": "关于我", "type": "about"}
        ],
        "features": [
            {"id": "f1", "name": "文章发布", "priority": "high"},
            {"id": "f2", "name": "评论功能", "priority": "medium"}
        ],
        "style_guide": {
            "theme": "minimalist",
            "primary_color": "#3b82f6"
        },
        "business_info": {
            "site_name": "程序员日记",
            "author_name": "开发者",
            "slogan": "记录技术成长"
        }
    }
    
    requirement_json = json.dumps(stage1_output, ensure_ascii=False, indent=2)
    
    messages = [
        {"role": "system", "content": TECH_STACK_RECOMMEND_PROMPT},
        {"role": "user", "content": f"请根据以下需求分析结果推荐技术栈方案：\n\n{requirement_json}"},
    ]
    
    print("\n调用 LLM...")
    start = time.time()
    
    try:
        raw_output = await provider.chat(messages=messages, stream=False)
        elapsed = time.time() - start
        print(f"耗时: {elapsed:.2f}s")
        
        # 清理 markdown 代码块
        cleaned = raw_output.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        
        options = json.loads(cleaned)
        
        print(f"\n✅ 成功解析 JSON")
        print(f"方案数量: {len(options)}")
        
        for i, opt in enumerate(options):
            print(f"\n方案 {i+1}: {opt.get('name')}")
            print(f"  ID: {opt.get('id')}")
            print(f"  架构: {opt.get('architecture')}")
            print(f"  前端: {opt.get('frontend_framework')}")
            print(f"  后端: {opt.get('backend_framework')}")
            print(f"  数据库: {opt.get('database')}")
            print(f"  local_preview: {opt.get('local_preview')}")
            
        # 验证 ID 顺序
        expected_ids = ["nuxt-prisma-local", "nuxt-static-local", "astro-local"]
        actual_ids = [opt.get("id") for opt in options]
        if actual_ids == expected_ids:
            print(f"\n✅ ID 顺序正确: {actual_ids}")
        else:
            print(f"\n⚠️ ID 顺序不匹配: 期望 {expected_ids}, 实际 {actual_ids}")
            
        return options
        
    except json.JSONDecodeError as e:
        print(f"\n❌ JSON 解析失败: {e}")
        print(f"原始输出: {raw_output[:500]}")
        return None
    except Exception as e:
        print(f"\n❌ 调用失败: {e}")
        return None


if __name__ == "__main__":
    result = asyncio.run(test_stage2_recommend())
    if result:
        print("\n" + "="*50)
        print("Stage 2 LLM 调用测试通过 ✅")
        print("="*50)