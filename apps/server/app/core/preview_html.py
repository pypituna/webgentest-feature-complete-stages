"""
轻量级 HTML 预览生成器

为 Stage 3-6 的方案生成纯 HTML + Tailwind CDN 的预览文件。
用户无需构建即可在 iframe 中看到效果。
"""


def _tailwind_cdn() -> str:
    return '<script src="https://cdn.tailwindcss.com"></script>'


def gen_stage3_skeleton(option_data: dict) -> str:
    """
    Stage 3 页面骨架预览。
    根据页面布局类型（full-width / two-column / default）生成不同结构的占位预览。
    """
    pages = option_data.get("pages", [])
    if not pages:
        return "<p class='p-8 text-gray-500'>无页面数据</p>"

    page = pages[0]
    sections = page.get("sections", [])
    page_layout = page.get("layout", "default")

    html_parts = [
        f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
{_tailwind_cdn()}
<style>
  body {{ font-family: system-ui, sans-serif; background: #f9fafb; }}
  .section-box {{ border: 2px dashed #d1d5db; border-radius: 8px; display: flex; align-items: center; justify-content: center; background: white; }}
  .section-label {{ color: #9ca3af; font-size: 14px; font-weight: 500; }}
  .layout-label {{ color: #6b7280; font-size: 13px; font-weight: 600; margin-bottom: 6px; }}
</style></head><body>""",
        '<div class="max-w-4xl mx-auto p-6">',
    ]

    # 顶部导航占位
    html_parts.append(
        '<div class="h-14 bg-white rounded-lg border border-gray-200 flex items-center px-4 mb-4">'
        '<span class="text-gray-400 text-sm font-medium">导航栏 · Logo + 菜单</span></div>'
    )

    if not sections:
        html_parts.append('<p class="text-gray-400 text-center py-8">暂无 Section</p>')
    elif page_layout == "two-column":
        # 双栏布局：第一个 section 全宽（Hero），其余分主内容区 + 侧边栏
        hero = sections[0]
        sidebar_sections = sections[1:]

        # Hero 全宽
        html_parts.append(
            f'<div class="layout-label">全宽区域</div>'
            f'<div class="h-48 bg-white section-box mb-6">'
            f'<span class="section-label">{hero.get("name", "Hero")}</span></div>'
        )

        if sidebar_sections:
            # 主内容区取前 2 个，其余放侧边栏
            main_sections = sidebar_sections[:2]
            side_sections = sidebar_sections[2:]

            html_parts.append('<div class="layout-label">双栏内容区</div>')
            html_parts.append('<div class="grid gap-4" style="grid-template-columns: 2fr 1fr;">')

            # 主内容区 (2/3 宽度)
            html_parts.append('<div class="space-y-4">')
            for sec in main_sections:
                h = sec.get("layout_template", "default")
                height = {"full-width": "h-48", "two-column": "h-56", "three-column": "h-64"}.get(h, "h-40")
                html_parts.append(
                    f'<div class="{height} bg-white section-box">'
                    f'<span class="section-label">{sec.get("name", "Section")}</span></div>'
                )
            html_parts.append('</div>')

            # 侧边栏 (1/3 宽度)
            html_parts.append('<div class="space-y-4">')
            for sec in side_sections:
                html_parts.append(
                    f'<div class="h-32 bg-white section-box">'
                    f'<span class="section-label">{sec.get("name", "Section")}</span></div>'
                )
            # 如果侧边栏为空，放占位提示
            if not side_sections:
                html_parts.append(
                    '<div class="h-32 bg-gray-50 border border-dashed border-gray-300 rounded-lg flex items-center justify-center">'
                    '<span class="text-gray-400 text-xs">侧边栏区域</span></div>'
                )
            html_parts.append('</div>')
            html_parts.append('</div>')

    elif page_layout == "full-width":
        # 全宽布局：所有 section 全宽展示，间距更大
        html_parts.append('<div class="layout-label">全宽多区块布局</div>')
        for sec in sections:
            h = sec.get("layout_template", "default")
            height = {"full-width": "h-48", "two-column": "h-56", "three-column": "h-64"}.get(h, "h-40")
            html_parts.append(
                f'<div class="{height} bg-white section-box mb-4">'
                f'<span class="section-label">{sec.get("name", "Section")}</span></div>'
            )

    else:
        # 默认布局：垂直堆叠
        for sec in sections:
            h = sec.get("layout_template", "default")
            height = {"full-width": "h-48", "two-column": "h-56", "three-column": "h-64"}.get(h, "h-40")
            html_parts.append(
                f'<div class="{height} bg-white section-box mb-4">'
                f'<span class="section-label">{sec.get("name", "Section")}</span></div>'
            )

    # 底部页脚占位
    html_parts.append(
        '<div class="h-10 bg-gray-100 rounded flex items-center px-4 mt-4">'
        '<span class="text-gray-400 text-xs">页脚 · 版权信息</span></div>'
    )

    html_parts.append("</div></body></html>")
    return "".join(html_parts)


def _section_to_html(section: dict, global_styles: dict = None) -> str:
    """将单个 Section 配置转换为 HTML 元素。"""
    gs = global_styles or {}
    primary = gs.get("primary_color", "#3b82f6")
    bg = gs.get("background_color", "#ffffff")
    text = gs.get("text_color", "#1f2937")
    heading = gs.get("heading_color", "#111827")
    font = gs.get("font_family", "system-ui, sans-serif")
    radius = gs.get("border_radius", "8px")

    components = section.get("components", [])
    layout = section.get("layout_template", "default")

    # 布局样式
    if layout == "full-width":
        wrapper = f"py-16 px-8"
    elif layout == "two-column":
        wrapper = f"py-12 px-8 grid grid-cols-2 gap-6"
    elif layout == "three-column":
        wrapper = f"py-12 px-8 grid grid-cols-3 gap-6"
    elif layout == "centered":
        wrapper = f"py-12 px-8 text-center"
    else:
        wrapper = f"py-10 px-8"

    inner_parts = []
    for comp in components:
        ctype = comp.get("type", "text")
        name = comp.get("name", "")
        props = comp.get("props", {})
        align = props.get("align", "left")

        if ctype == "heading":
            level = props.get("level", 2)
            tag = f"h{level}"
            size = {1: "text-4xl", 2: "text-3xl", 3: "text-2xl", 4: "text-xl"}.get(level, "text-2xl")
            inner_parts.append(
                f'<{tag} class="{size} font-bold mb-4" style="color:{heading}; text-align:{align}">{name or "标题占位"}</{tag}>'
            )
        elif ctype == "text":
            inner_parts.append(
                f'<p class="text-base mb-4 leading-relaxed" style="color:{text}; text-align:{align}">{name or "正文描述文字占位"}</p>'
            )
        elif ctype == "button":
            variant = props.get("variant", "primary")
            if variant == "primary":
                btn_style = f"background-color:{primary}; color:white; border-radius:{radius};"
            else:
                btn_style = f"border:2px solid {primary}; color:{primary}; border-radius:{radius};"
            inner_parts.append(
                f'<button class="px-6 py-2 font-medium" style="{btn_style}">{name or "按钮"}</button>'
            )
        elif ctype == "image":
            inner_parts.append(
                f'<div class="rounded-lg overflow-hidden mb-4 bg-gray-100 h-48 flex items-center justify-center">'
                f'<span class="text-gray-400">图片占位</span></div>'
            )
        elif ctype == "card":
            inner_parts.append(
                f'<div class="border rounded-lg p-6 shadow-sm" style="border-radius:{radius}; background:{bg};">'
                f'<h4 class="font-bold mb-2" style="color:{heading}">{name or "卡片标题"}</h4>'
                f'<p class="text-sm" style="color:{text}">卡片描述文字占位</p></div>'
            )
        elif ctype == "grid":
            inner_parts.append(
                f'<div class="grid grid-cols-3 gap-4">'
                f'<div class="h-24 bg-gray-100 rounded flex items-center justify-center"><span class="text-gray-400 text-xs">网格 1</span></div>'
                f'<div class="h-24 bg-gray-100 rounded flex items-center justify-center"><span class="text-gray-400 text-xs">网格 2</span></div>'
                f'<div class="h-24 bg-gray-100 rounded flex items-center justify-center"><span class="text-gray-400 text-xs">网格 3</span></div>'
                f'</div>'
            )
        elif ctype == "hero":
            inner_parts.append(
                f'<div class="text-center py-8">'
                f'<h1 class="text-4xl font-bold mb-4" style="color:{heading}">{name or "Hero 主标题"}</h1>'
                f'<p class="text-lg mb-6" style="color:{text}">Hero 副标题描述文字</p>'
                f'<button class="px-8 py-3 text-white font-medium rounded-lg" style="background-color:{primary}; border-radius:{radius}">行动按钮</button>'
                f'</div>'
            )
        elif ctype == "features":
            inner_parts.append(
                f'<div class="grid grid-cols-3 gap-6">'
                f'<div class="text-center p-4"><div class="text-3xl mb-2">🚀</div><h4 class="font-bold mb-1" style="color:{heading}">特性 1</h4><p class="text-sm text-gray-500">描述文字</p></div>'
                f'<div class="text-center p-4"><div class="text-3xl mb-2">💡</div><h4 class="font-bold mb-1" style="color:{heading}">特性 2</h4><p class="text-sm text-gray-500">描述文字</p></div>'
                f'<div class="text-center p-4"><div class="text-3xl mb-2">🎯</div><h4 class="font-bold mb-1" style="color:{heading}">特性 3</h4><p class="text-sm text-gray-500">描述文字</p></div>'
                f'</div>'
            )
        elif ctype == "testimonials":
            inner_parts.append(
                f'<div class="bg-gray-50 rounded-lg p-6">'
                f'<p class="italic mb-4" style="color:{text}">"客户评价内容占位"</p>'
                f'<div class="flex items-center gap-3"><div class="w-10 h-10 rounded-full bg-gray-300"></div><div><div class="font-bold" style="color:{heading}">客户名</div><div class="text-sm text-gray-500">职位</div></div></div></div>'
            )
        elif ctype == "pricing":
            inner_parts.append(
                f'<div class="border rounded-lg p-6 text-center shadow-sm" style="border-radius:{radius};">'
                f'<h4 class="font-bold text-lg mb-2" style="color:{heading}">标准版</h4>'
                f'<div class="text-3xl font-bold mb-4" style="color:{primary}">¥99/月</div>'
                f'<ul class="text-sm text-gray-500 space-y-1 mb-4"><li>功能 A</li><li>功能 B</li><li>功能 C</li></ul>'
                f'<button class="px-6 py-2 text-white rounded-lg" style="background-color:{primary}; border-radius:{radius}">订阅</button></div>'
            )
        elif ctype == "cta":
            inner_parts.append(
                f'<div class="text-center py-6" style="background:{primary}; border-radius:{radius};">'
                f'<h3 class="text-xl font-bold text-white mb-2">行动号召标题</h3>'
                f'<p class="text-white opacity-90 mb-4">号召描述文字</p>'
                f'<button class="px-6 py-2 bg-white font-medium rounded-lg" style="color:{primary}">立即行动</button></div>'
            )
        elif ctype == "faq":
            inner_parts.append(
                f'<div class="space-y-3">'
                f'<div class="border rounded p-4"><h4 class="font-bold mb-1" style="color:{heading}">常见问题 1？</h4><p class="text-sm text-gray-500">答案内容占位</p></div>'
                f'<div class="border rounded p-4"><h4 class="font-bold mb-1" style="color:{heading}">常见问题 2？</h4><p class="text-sm text-gray-500">答案内容占位</p></div></div>'
            )
        elif ctype == "contact":
            inner_parts.append(
                f'<div class="grid grid-cols-2 gap-4">'
                f'<div class="space-y-2"><div class="text-sm font-medium" style="color:{heading}">邮箱</div><div class="text-sm text-gray-500">hello@example.com</div></div>'
                f'<div class="space-y-2"><div class="text-sm font-medium" style="color:{heading}">电话</div><div class="text-sm text-gray-500">+86 138 0000 0000</div></div></div>'
            )
        elif ctype == "social-links":
            inner_parts.append(
                f'<div class="flex gap-4 justify-center">'
                f'<span class="w-10 h-10 rounded-full bg-gray-200 flex items-center justify-center text-gray-500">微</span>'
                f'<span class="w-10 h-10 rounded-full bg-gray-200 flex items-center justify-center text-gray-500">博</span>'
                f'<span class="w-10 h-10 rounded-full bg-gray-200 flex items-center justify-center text-gray-500">B</span></div>'
            )
        elif ctype == "copyright":
            inner_parts.append(
                f'<p class="text-center text-sm text-gray-400 py-4">© 2026 {name or "公司名"}. All rights reserved.</p>'
            )
        elif ctype == "form":
            inner_parts.append(
                f'<form class="space-y-4">'
                f'<input type="text" placeholder="姓名" class="w-full border rounded px-3 py-2 text-sm" style="border-radius:{radius}"/>'
                f'<input type="email" placeholder="邮箱" class="w-full border rounded px-3 py-2 text-sm" style="border-radius:{radius}"/>'
                f'<textarea placeholder="留言" rows="3" class="w-full border rounded px-3 py-2 text-sm" style="border-radius:{radius}"></textarea>'
                f'<button type="button" class="px-6 py-2 text-white rounded-lg" style="background-color:{primary}; border-radius:{radius}">提交</button></form>'
            )
        elif ctype == "divider":
            inner_parts.append(f'<hr class="my-4 border-gray-200" />')
        elif ctype == "list":
            inner_parts.append(
                f'<ul class="space-y-2" style="color:{text}">'
                f'<li class="flex items-center gap-2"><span class="text-green-500">✓</span>列表项 1</li>'
                f'<li class="flex items-center gap-2"><span class="text-green-500">✓</span>列表项 2</li>'
                f'<li class="flex items-center gap-2"><span class="text-green-500">✓</span>列表项 3</li></ul>'
            )
        elif ctype == "badge":
            inner_parts.append(
                f'<span class="inline-block px-3 py-1 text-xs font-medium rounded-full" style="background:{primary}22; color:{primary};">{name or "标签"}</span>'
            )
        elif ctype == "icon":
            inner_parts.append(
                f'<div class="text-4xl mb-2" style="color:{primary}">★</div>'
            )
        else:
            inner_parts.append(
                f'<div class="p-4 bg-gray-50 rounded text-center text-gray-400 text-sm">{name or ctype}</div>'
            )

    inner_html = "\n".join(inner_parts)

    if layout in ("two-column", "three-column"):
        return f'<section class="{wrapper}">{inner_html}</section>'
    else:
        return f'<section class="{wrapper}">{inner_html}</section>'


def gen_stage4_components(option_data: dict, global_styles: dict = None) -> str:
    """
    Stage 4 组件预览。
    生成带真实组件的页面 HTML，展示按钮、卡片、图片等元素。
    """
    pages = option_data.get("pages", [])
    if not pages:
        return "<p class='p-8 text-gray-500'>无页面数据</p>"

    page = pages[0]
    sections = page.get("sections", [])

    html_parts = [
        f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
{_tailwind_cdn()}
<style>
  body {{ font-family: system-ui, sans-serif; background: #f9fafb; margin: 0; }}
</style></head><body>""",
        '<nav class="h-14 bg-white border-b border-gray-200 flex items-center px-8">',
        f'<span class="font-bold text-lg" style="color:#{global_styles.get("heading_color", "111827") if global_styles else "111827"}">{page.get("name", "站点")}</span>',
        '<div class="ml-auto space-x-4 text-sm text-gray-500">',
    ]
    for p in pages:
        html_parts.append(f'<span class="cursor-pointer">{p.get("name", "")}</span>')
    html_parts.append('</div></nav><main>')

    for sec in sections:
        html_parts.append(_section_to_html(sec, global_styles))

    html_parts.append(
        '<footer class="h-10 bg-gray-100 flex items-center justify-center text-xs text-gray-400">页脚</footer>'
    )
    html_parts.append("</main></body></html>")
    return "".join(html_parts)


def gen_stage5_styled(option_data: dict) -> str:
    """
    Stage 5 样式预览。
    基于方案的全局样式和页面结构，生成完整配色的页面。
    """
    gs = option_data.get("global_styles", {})
    pages = option_data.get("pages", [])
    if not pages:
        return "<p class='p-8 text-gray-500'>无页面数据</p>"

    primary = gs.get("primary_color", "#3b82f6")
    bg = gs.get("background_color", "#ffffff")
    text = gs.get("text_color", "#1f2937")
    heading = gs.get("heading_color", "#111827")
    font = gs.get("font_family", "system-ui, sans-serif")
    radius = gs.get("border_radius", "8px")

    # Google Fonts 加载
    font_name = font.split(",")[0].strip()
    google_font_url = f"https://fonts.googleapis.com/css2?family={font_name.replace(' ', '+')}:wght@300;400;500;600;700&display=swap"

    html_parts = [
        f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
{_tailwind_cdn()}
<link href="{google_font_url}" rel="stylesheet">
<style>
  :root {{
    --primary: {primary};
    --bg: {bg};
    --text: {text};
    --heading: {heading};
    --radius: {radius};
  }}
  body {{ font-family: '{font_name}', system-ui, sans-serif; background: var(--bg); color: var(--text); margin: 0; }}
  section {{ margin-bottom: 0; }}
</style></head><body>""",
    ]

    page = pages[0]
    sections = page.get("sections", [])

    # 导航
    html_parts.append(
        f'<nav class="h-14 flex items-center px-8" style="background:{bg}; border-bottom:1px solid #e5e7eb;">'
        f'<span class="font-bold text-lg" style="color:{heading}">{page.get("id", "站点")}</span></nav><main>'
    )

    for sec in sections:
        html_parts.append(_section_to_html(sec, gs))

    html_parts.append(
        f'<footer class="h-10 flex items-center justify-center text-xs" style="background:#f3f4f6; color:#9ca3af;">页脚</footer>'
    )
    html_parts.append("</main></body></html>")
    return "".join(html_parts)


def gen_stage6_interactive(option_data: dict, global_styles: dict = None) -> str:
    """
    Stage 6 交互预览。
    在 Stage 5 的基础上注入 CSS 动画和基础交互效果。
    """
    gs = global_styles or option_data.get("global_styles", {})
    pages = option_data.get("pages", [])
    if not pages:
        return "<p class='p-8 text-gray-500'>无页面数据</p>"

    primary = gs.get("primary_color", "#3b82f6")
    heading = gs.get("heading_color", "#111827")
    font = gs.get("font_family", "system-ui, sans-serif")

    # 交互 CSS 和 JS
    interaction_css = """
<style>
  /* Scroll Reveal Animation */
  @keyframes fadeInUp {
    from { opacity: 0; transform: translateY(30px); }
    to { opacity: 1; transform: translateY(0); }
  }
  .reveal { opacity: 0; }
  .reveal.visible { animation: fadeInUp 0.6s ease-out forwards; }

  /* Hover Scale */
  .hover-scale { transition: transform 0.3s ease; cursor: pointer; }
  .hover-scale:hover { transform: scale(1.05); }

  /* Hover Color */
  .hover-color { transition: color 0.3s ease, background-color 0.3s ease; cursor: pointer; }

  /* Smooth Scroll */
  html { scroll-behavior: smooth; }
</style>
"""

    interaction_js = """
<script>
document.addEventListener('DOMContentLoaded', () => {
  // Scroll Reveal
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
      }
    });
  }, { threshold: 0.1 });

  document.querySelectorAll('.reveal').forEach(el => observer.observe(el));

  // Click Scroll To
  document.querySelectorAll('[data-scroll-to]').forEach(el => {
    el.addEventListener('click', (e) => {
      e.preventDefault();
      const target = document.querySelector(el.dataset.scrollTo);
      if (target) target.scrollIntoView({ behavior: 'smooth' });
    });
  });

  // External Link
  document.querySelectorAll('[data-external]').forEach(el => {
    el.addEventListener('click', () => {
      window.open(el.dataset.external, '_blank');
    });
  });
});
</script>
"""

    # 先获取 Stage 5 HTML
    stage5_html = gen_stage5_styled(option_data)

    # 注入交互 CSS 和 JS
    stage5_html = stage5_html.replace("</head>", interaction_css + "</head>")
    stage5_html = stage5_html.replace("</body>", interaction_js + "</body>")

    # 添加交互 class 到元素（根据 option_data 中的交互配置）
    # 这里简化处理：给所有 section 加 reveal class，给按钮加 hover 效果
    stage5_html = stage5_html.replace("<section ", '<section class="reveal" ')
    stage5_html = stage5_html.replace('<button', '<button class="hover-scale"')

    return stage5_html
