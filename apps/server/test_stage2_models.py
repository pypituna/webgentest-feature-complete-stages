"""
Stage 2 多模型指令遵循测试
测试 5 个模型对 Phase 2 本地方案 Prompt 的遵循情况
"""

import asyncio
import json
import time
from app.ai_provider import get_provider

# 测试模型列表（aiping.cn 端点）
TEST_MODELS = [
    "Kimi-K2.5",        # kimi-coding
    "GLM-5-Turbo",      # 智谱
    "MiniMax-M2.7",     # MiniMax
    "Qwen3.5-Plus",     # 阿里云 Qwen
    "Doubao-Seed-2.0-Code",  # 字节豆包
]

# 新的 Phase 2 Prompt
PHASE2_PROMPT = """你是一位资深全栈架构师。请根据以下 Stage 1 的需求分析结果，为用户生成 **恰好 3 个本地预览方案**。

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

# 模拟 Stage 1 输出（电商博客需求）
STAGE1_OUTPUT = {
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


def validate_output(output: str) -> dict:
    """验证输出是否符合预期格式"""
    result = {
        "raw_output": output[:500] if len(output) > 500 else output,
        "output_length": len(output),
        "is_valid_json": False,
        "has_three_options": False,
        "option_ids_match": False,
        "has_required_fields": False,
        "errors": []
    }
    
    # 清理可能的 markdown 代码块
    cleaned = output.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    if cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    cleaned = cleaned.strip()
    
    # 尝试解析 JSON
    try:
        options = json.loads(cleaned)
        result["is_valid_json"] = True
        result["parsed_options"] = options
        
        # 检查是否是数组且有 3 个元素
        if isinstance(options, list) and len(options) == 3:
            result["has_three_options"] = True
            
            # 检查 id 是否匹配
            expected_ids = ["nuxt-prisma-local", "nuxt-static-local", "astro-local"]
            actual_ids = [opt.get("id") for opt in options]
            if actual_ids == expected_ids:
                result["option_ids_match"] = True
            else:
                result["errors"].append(f"ID不匹配: 期望 {expected_ids}, 实际 {actual_ids}")
            
            # 检查必需字段
            required_fields = ["id", "name", "architecture", "frontend_framework", 
                           "local_preview", "external_services", "preview_note"]
            all_have_fields = True
            for opt in options:
                missing = [f for f in required_fields if f not in opt]
                if missing:
                    all_have_fields = False
                    result["errors"].append(f"方案 {opt.get('id')} 缺少字段: {missing}")
            result["has_required_fields"] = all_have_fields
            
        else:
            result["errors"].append(f"不是3个方案的数组: 类型={type(options).__name__}, 数量={len(options) if isinstance(options, list) else 'N/A'}")
            
    except json.JSONDecodeError as e:
        result["errors"].append(f"JSON解析失败: {str(e)[:100]}")
    
    # 计算总分
    score = 0
    if result["is_valid_json"]:
        score += 25
    if result["has_three_options"]:
        score += 25
    if result["option_ids_match"]:
        score += 25
    if result["has_required_fields"]:
        score += 25
    result["score"] = score
    
    return result


async def test_model(model_name: str) -> dict:
    """测试单个模型"""
    print(f"\n{'='*60}")
    print(f"测试模型: {model_name}")
    print(f"{'='*60}")
    
    provider = get_provider(model=model_name)
    
    messages = [
        {"role": "system", "content": PHASE2_PROMPT},
        {"role": "user", "content": f"请根据以下需求分析结果推荐技术栈方案：\n\n{json.dumps(STAGE1_OUTPUT, ensure_ascii=False, indent=2)}"}
    ]
    
    start_time = time.time()
    try:
        output = await provider.chat(messages=messages, stream=False)
        elapsed = time.time() - start_time
        
        result = validate_output(output)
        result["model"] = model_name
        result["elapsed_seconds"] = round(elapsed, 2)
        result["status"] = "success"
        
        print(f"\n耗时: {result['elapsed_seconds']}s")
        print(f"得分: {result['score']}/100")
        print(f"有效JSON: {result['is_valid_json']}")
        print(f"三个方案: {result['has_three_options']}")
        print(f"ID匹配: {result['option_ids_match']}")
        print(f"必需字段: {result['has_required_fields']}")
        if result["errors"]:
            print(f"错误: {result['errors']}")
        
        return result
        
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"\n❌ 测试失败: {str(e)[:200]}")
        return {
            "model": model_name,
            "elapsed_seconds": round(elapsed, 2),
            "status": "error",
            "error": str(e)[:200],
            "score": 0
        }


async def main():
    """运行所有模型测试"""
    print("=" * 60)
    print("Stage 2 多模型指令遵循测试")
    print("测试 Phase 2 本地方案 Prompt 遵循情况")
    print("=" * 60)
    
    results = []
    for model in TEST_MODELS:
        result = await test_model(model)
        results.append(result)
        # 间隔 2 秒避免请求过快
        await asyncio.sleep(2)
    
    # 打印汇总报告
    print("\n" + "=" * 60)
    print("测试汇总报告")
    print("=" * 60)
    
    for r in results:
        status_icon = "✅" if r.get("score", 0) >= 75 else "⚠️" if r.get("score", 0) >= 50 else "❌"
        print(f"\n{status_icon} {r['model']}: {r.get('score', 0)}/100 ({r['elapsed_seconds']}s)")
        if r.get("errors"):
            for err in r["errors"]:
                print(f"   - {err}")
    
    # 推荐最佳模型
    best = max(results, key=lambda x: x.get("score", 0))
    print(f"\n推荐模型: {best['model']} (得分: {best.get('score', 0)}/100)")
    
    # 保存详细结果到文件
    with open("test_results_stage2_models.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n详细结果已保存到: test_results_stage2_models.json")


if __name__ == "__main__":
    asyncio.run(main())