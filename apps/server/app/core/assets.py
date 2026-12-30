"""
素材库 - 预缓存图片URL和图标信息
用于 LLM prompt 注入，让 AI 自主选择素材生成更真实的预览效果
"""

# Unsplash 预缓存图片 URL（按用途分类）
# 格式：{用途: [{id, url, keywords, description}]}
IMAGE_ASSETS = {
    "hero": [
        {
            "id": "tech-startup",
            "url": "https://images.unsplash.com/photo-1551434678-e076c9db5cd8?w=800&h=400&fit=crop",
            "keywords": ["tech", "startup", "office", "modern", "team"],
            "description": "现代科技公司办公室"
        },
        {
            "id": "creative-desk",
            "url": "https://images.unsplash.com/photo-1545235617-9465d2a55698?w=800&h=400&fit=crop",
            "keywords": ["creative", "design", "desk", "workspace"],
            "description": "创意工作台"
        },
        {
            "id": "city-night",
            "url": "https://images.unsplash.com/photo-1519501023264-6597e0b13b7b?w=800&h=400&fit=crop",
            "keywords": ["city", "night", "urban", "modern"],
            "description": "城市夜景"
        },
        {
            "id": "nature-mountain",
            "url": "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?w=800&h=400&fit=crop",
            "keywords": ["nature", "mountain", "travel", "adventure"],
            "description": "山脉自然风光"
        },
    ],
    "article": [
        {
            "id": "writing-notebook",
            "url": "https://images.unsplash.com/photo-1455390582262-4a1abab75418?w=400&h=300&fit=crop",
            "keywords": ["blog", "writing", "notebook", "content"],
            "description": "笔记本写作"
        },
        {
            "id": "code-screen",
            "url": "https://images.unsplash.com/photo-1461744025682-386e853d852b?w=400&h=300&fit=crop",
            "keywords": ["code", "programming", "developer", "tech"],
            "description": "代码屏幕"
        },
        {
            "id": "coffee-work",
            "url": "https://images.unsplash.com/photo-1507925921958-8a4e1b5de593?w=400&h=300&fit=crop",
            "keywords": ["coffee", "work", "lifestyle", "casual"],
            "description": "咖啡工作场景"
        },
    ],
    "product": [
        {
            "id": "product-white",
            "url": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&h=400&fit=crop",
            "keywords": ["product", "clean", "minimal", "white"],
            "description": "简约白色产品"
        },
        {
            "id": "product-tech",
            "url": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&h=400&fit=crop",
            "keywords": ["product", "tech", "gadget", "headphone"],
            "description": "科技产品耳机"
        },
        {
            "id": "product-fashion",
            "url": "https://images.unsplash.com/photo-1560343090-0bdc7e5c8f5e?w=400&h=400&fit=crop",
            "keywords": ["fashion", "clothing", "style"],
            "description": "时尚服装"
        },
    ],
    "avatar": [
        {
            "id": "avatar-man",
            "url": "https://images.unsplash.com/photo-1472099625455-3ad3a0f0f399?w=100&h=100&fit=crop",
            "keywords": ["avatar", "man", "profile", "professional"],
            "description": "职业男士头像"
        },
        {
            "id": "avatar-woman",
            "url": "https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=100&h=100&fit=crop",
            "keywords": ["avatar", "woman", "profile", "professional"],
            "description": "职业女士头像"
        },
    ],
    "banner": [
        {
            "id": "banner-gradient",
            "url": "https://images.unsplash.com/photo-1557683316-973673baf926?w=1200&h=200&fit=crop",
            "keywords": ["banner", "gradient", "abstract", "colorful"],
            "description": "渐变色背景"
        },
    ],
}

# Lucide 图标（免费开源，CDN加载）
# 使用方式：<script src="https://unpkg.com/lucide@latest"></script> + <i data-lucide="图标名"></i>
ICON_ASSETS = {
    "navigation": ["menu", "arrow-left", "arrow-right", "chevron-down", "chevron-up"],
    "action": ["search", "plus", "minus", "edit", "trash", "save", "download", "upload"],
    "social": ["github", "twitter", "linkedin", "mail", "share", "heart"],
    "user": ["user", "users", "user-plus", "log-in", "log-out", "settings"],
    "content": ["file", "folder", "image", "video", "link", "bookmark", "tag"],
    "commerce": ["cart", "credit-card", "package", "truck", "dollar-sign"],
    "ui": ["home", "layout", "grid", "list", "star", "check", "x", "info", "alert"],
    "media": ["play", "pause", "volume", "mic", "camera", "music"],
}

# 常用配色方案（供 LLM 参考）
COLOR_SCHEMES = {
    "modern-dark": {"primary": "#1a1a2e", "secondary": "#16213e", "accent": "#0f3460", "text": "#e94560"},
    "clean-light": {"primary": "#ffffff", "secondary": "#f8f9fa", "accent": "#6366f1", "text": "#1f2937"},
    "nature-green": {"primary": "#2d5a27", "secondary": "#8fb996", "accent": "#d4e157", "text": "#f5f5f5"},
    "professional-blue": {"primary": "#1e40af", "secondary": "#3b82f6", "accent": "#60a5fa", "text": "#f8fafc"},
    "warm-orange": {"primary": "#ea580c", "secondary": "#fb923c", "accent": "#fdba74", "text": "#1c1917"},
}


def get_assets_prompt_snippet() -> str:
    """生成注入 prompt 的素材信息片段（精简版）"""
    import json
    
    # 图片：按用途分组，只保留 id 和 url
    images_snippet = {}
    for category, items in IMAGE_ASSETS.items():
        images_snippet[category] = [{"id": item["id"], "url": item["url"], "keywords": item["keywords"]} for item in items[:2]]
    
    # 图标：合并为一个列表
    icons_flat = []
    for category, icons in ICON_ASSETS.items():
        icons_flat.extend(icons[:3])
    
    # 提取直接可用的 URL 示例
    hero_url = "https://images.unsplash.com/photo-1551434678-e076c9db5cd8?w=800&h=400&fit=crop"
    article_url = "https://images.unsplash.com/photo-1455390582262-4a1abab75418?w=400&h=300&fit=crop"
    avatar_url = "https://images.unsplash.com/photo-1472099625455-3ad3a0f0f399?w=100&h=100&fit=crop"
    
    return f"""
## 素材库（必须使用，禁止占位符）

### 图片 URL（img src 必须使用以下真实 URL）
- Hero 区域图片: {hero_url}
- 文章列表图片: {article_url}
- 用户头像: {avatar_url}

完整素材库（按用途分类）：
```json
{json.dumps(images_snippet, ensure_ascii=False, indent=2)}
```

### Lucide 图标（必须使用，禁止 emoji）
CDN: <script src="https://unpkg.com/lucide@latest"></script>
初始化: <script>lucide.createIcons();</script>
图标名：{', '.join(icons_flat[:15])}
用法：<i data-lucide="menu"></i> <i data-lucide="search"></i>

### 配色方案（参考）
- modern-dark: 深色科技感（#1a1a2e, #16213e）
- clean-light: 简洁明亮（#ffffff, #f8f9fa）

## 重要规则
1. 图片 src 必须使用上述 Unsplash URL，禁止使用 placeholder、via.placeholder 或灰色占位图
2. 图标必须使用 Lucide <i data-lucide="图标名">，禁止使用 emoji 或文字替代
3. 所有 HTML 必须包含 Lucide CDN 和初始化脚本
"""


# 完整版（用于 Stage 6 最终代码生成）
def get_full_assets_prompt() -> str:
    """生成完整的素材信息（用于最终代码生成）"""
    import json
    
    return f"""
## 素材库（生成网站代码时直接使用这些资源）

### 图片素材
所有图片来自 Unsplash，可直接使用 URL：
```json
{json.dumps(IMAGE_ASSETS, ensure_ascii=False, indent=2)}
```

### Lucide 图标库（免费开源）
CDN: `<script src="https://unpkg.com/lucide@latest/dist/umd/lucide.min.js"></script>`
初始化: `<script>lucide.createIcons();</script>`

可用图标：
- 导航: menu, arrow-left, arrow-right, chevron-down, chevron-up
- 操作: search, plus, edit, trash, save, download
- 社交: github, twitter, linkedin, mail, heart
- 用户: user, users, log-in, log-out, settings
- 内容: file, folder, image, link, bookmark, tag
- 商务: cart, credit-card, package, dollar-sign
- UI: home, layout, grid, list, star, check, x, info

用法: `<i data-lucide="图标名"></i>`

### 配色方案
```json
{json.dumps(COLOR_SCHEMES, ensure_ascii=False, indent=2)}
```

### Google Fonts（推荐）
- 正文: Inter, Roboto, Noto Sans SC（中文）
- 标题: Poppins, Montserrat, Playfair Display
- CDN: `<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&display=swap" rel="stylesheet">`

## 使用原则
1. 图片 src 直接使用素材库 URL，不要用占位符
2. 图标使用 Lucide，不要用 emoji 或文字替代
3. 配色参考素材库方案，保持一致性
4. 根据项目类型（个人网站/企业站/电商/作品集）选择合适素材
"""