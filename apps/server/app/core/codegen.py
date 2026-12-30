"""
代码生成器 - 将 Stage 1-6 数据转换为 Nuxt 3 项目代码
"""

import html
import json
from typing import Any

from app.core.workspace import safe_write


DEFAULT_PACKAGE_JSON = """{
  "name": "aiwebgen-output",
  "private": true,
  "scripts": {
    "build": "nuxt build",
    "dev": "nuxt dev",
    "generate": "nuxt generate",
    "preview": "nuxt preview",
    "postinstall": "nuxt prepare"
  },
  "devDependencies": {
    "nuxt": "^3.11.0",
    "vue": "^3.4.0",
    "vue-router": "^4.3.0"
  },
  "dependencies": {
    "@element-plus/nuxt": "^1.0.8",
    "element-plus": "^2.6.0",
    "tailwindcss": "^3.4.0"
  }
}
"""

DEFAULT_NUXT_CONFIG = """export default defineNuxtConfig({
  css: ['~/assets/css/main.css'],
  modules: ['@element-plus/nuxt'],
  postcss: {
    plugins: {
      tailwindcss: {},
      autoprefixer: {},
    },
  },
})
"""

DEFAULT_TAILWIND_CONFIG = """/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./components/**/*.{js,vue,ts}",
    "./layouts/**/*.vue",
    "./pages/**/*.vue",
    "./plugins/**/*.{js,ts}",
    "./app.vue",
  ],
  theme: {
    extend: {},
  },
  plugins: [],
}
"""


def _build_global_css(global_styles: dict) -> str:
    """根据 global_styles 生成 CSS"""
    gs = global_styles or {}
    primary = gs.get("primary_color", "#3b82f6")
    bg = gs.get("background_color", "#ffffff")
    text = gs.get("text_color", "#1f2937")
    heading = gs.get("heading_color", "#111827")
    font = gs.get("font_family", "Inter, system-ui, sans-serif")
    base_size = gs.get("base_font_size", "16px")
    radius = gs.get("border_radius", "8px")

    return f"""@tailwind base;
@tailwind components;
@tailwind utilities;

:root {{
  --primary-color: {primary};
  --bg-color: {bg};
  --text-color: {text};
  --heading-color: {heading};
  --font-family: {font};
  --base-size: {base_size};
  --radius: {radius};
}}

body {{
  font-family: var(--font-family);
  font-size: var(--base-size);
  background-color: var(--bg-color);
  color: var(--text-color);
}}

h1, h2, h3, h4, h5, h6 {{
  color: var(--heading-color);
}}
"""


def _build_interaction_attrs(interactions: list[dict]) -> str:
    """根据 interactions 生成事件/动画属性（简化版）"""
    if not interactions:
        return ""
    attrs = []
    for it in interactions:
        itype = it.get("type", "")
        config = it.get("config", {})
        if itype == "click_navigate":
            target = config.get("target", "#")
            attrs.append('@click="navigateTo(\'' + target + '\')"')
        elif itype == "click_external":
            url = config.get("url", "#")
            tab = "_blank" if config.get("new_tab", True) else "_self"
            attrs.append(':href="' + url + '" target="' + tab + '"')
        elif itype == "click_scroll_to":
            target = config.get("target_section_id", "")
            scroll_js = "document.getElementById('" + target + "')?.scrollIntoView({behavior:'smooth'})"
            attrs.append('@click="' + scroll_js + '"')
        elif itype == "hover_scale":
            scale = config.get("scale", 1.05)
            dur = config.get("duration", 300)
            attrs.append(f'style="transition: transform {dur}ms"')
            attrs.append(f'@mouseenter="$event.target.style.transform = \'scale({scale})\'"')
            attrs.append(f'@mouseleave="$event.target.style.transform = \'scale(1)\'"')
        elif itype == "hover_color":
            color = config.get("color", "#3b82f6")
            attrs.append('style="transition: color 300ms"')
            attrs.append(f'@mouseenter="$event.target.style.color = \'{color}\'"')
            attrs.append('@mouseleave="$event.target.style.color = \'\'"')
    return " ".join(attrs)


def _render_component(comp: dict) -> str:
    """渲染单个组件"""
    ctype = comp.get("type", "text")
    props = comp.get("props", {})
    classes = comp.get("classes", "")
    styles = comp.get("styles", {})
    interactions = comp.get("interactions", [])

    style_str = "; ".join(f"{k}: {v}" for k, v in styles.items()) if styles else ""
    interaction_attrs = _build_interaction_attrs(interactions)
    common_attrs = f'class="{classes}"'
    if style_str:
        common_attrs += f' style="{style_str}"'
    if interaction_attrs:
        common_attrs += f" {interaction_attrs}"

    if ctype == "heading":
        level = props.get("level", 2)
        text = html.escape(props.get("text", comp.get("name", "Heading")))
        return f"<h{level} {common_attrs}>{text}</h{level}>"
    elif ctype == "text":
        text = html.escape(props.get("text", comp.get("name", "Text content")))
        return f"<p {common_attrs}>{text}</p>"
    elif ctype == "button":
        text = html.escape(props.get("text", "Button"))
        return f"<button {common_attrs}>{text}</button>"
    elif ctype == "image":
        src = props.get("src", "https://via.placeholder.com/400")
        alt = html.escape(props.get("alt", "image"))
        return f'<img {common_attrs} src="{src}" alt="{alt}" />'
    elif ctype == "link":
        text = html.escape(props.get("text", "Link"))
        href = props.get("href", "#")
        return f'<a {common_attrs} href="{href}">{text}</a>'
    elif ctype == "input":
        placeholder = html.escape(props.get("placeholder", ""))
        ptype = props.get("type", "text")
        return f'<input {common_attrs} type="{ptype}" placeholder="{placeholder}" />'
    elif ctype == "textarea":
        placeholder = html.escape(props.get("placeholder", ""))
        rows = props.get("rows", 4)
        return f'<textarea {common_attrs} rows="{rows}" placeholder="{placeholder}"></textarea>'
    elif ctype == "card":
        title = html.escape(props.get("title", "Card"))
        body = html.escape(props.get("body", "Card content"))
        return f"""<div {common_attrs}>
  <h4 class="font-semibold mb-2">{title}</h4>
  <p>{body}</p>
</div>"""
    elif ctype == "list":
        items = props.get("items", ["Item 1", "Item 2", "Item 3"])
        lis = "\n".join(f'    <li>{html.escape(str(item))}</li>' for item in items)
        return f"""<ul {common_attrs}>
{lis}
</ul>"""
    elif ctype == "icon":
        name = html.escape(props.get("name", "star"))
        return f'<span {common_attrs}>[{name}]</span>'
    elif ctype == "avatar":
        src = props.get("src", "https://via.placeholder.com/100")
        # merge rounded-full into classes to avoid duplicate class attr
        avatar_classes = f"rounded-full {classes}".strip()
        common_attrs = f'class="{avatar_classes}"'
        if style_str:
            common_attrs += f' style="{style_str}"'
        if interaction_attrs:
            common_attrs += f" {interaction_attrs}"
        return f'<img {common_attrs} src="{src}" alt="avatar" />'
    elif ctype == "badge":
        text = html.escape(props.get("text", "Badge"))
        return f'<span {common_attrs}>{text}</span>'
    elif ctype == "divider":
        return f'<hr {common_attrs} />'
    elif ctype == "spacer":
        return f'<div {common_attrs}></div>'
    elif ctype == "container":
        return f'<div {common_attrs}></div>'
    elif ctype == "grid":
        cols = props.get("cols", 3)
        return f'<div {common_attrs} style="display: grid; grid-template-columns: repeat({cols}, 1fr); {style_str}"></div>'
    elif ctype == "flex":
        return f'<div {common_attrs} style="display: flex; {style_str}"></div>'
    elif ctype == "video":
        src = props.get("src", "")
        return f'<video {common_attrs} src="{src}" controls></video>'
    elif ctype == "form":
        return f'<form {common_attrs}></form>'
    elif ctype == "nav":
        return f'<nav {common_attrs}></nav>'
    elif ctype == "footer":
        return f'<footer {common_attrs}></footer>'
    elif ctype == "hero":
        title = html.escape(props.get("title", "Hero Title"))
        subtitle = html.escape(props.get("subtitle", ""))
        return f"""<div {common_attrs}>
  <h1 class="text-4xl font-bold mb-4">{title}</h1>
  {f'<p class="text-xl">{subtitle}</p>' if subtitle else ''}
</div>"""
    elif ctype == "carousel":
        return f'<div {common_attrs}>[Carousel Placeholder]</div>'
    else:
        return f'<div {common_attrs}>{html.escape(comp.get("name", ""))}</div>'


def _render_section(section: dict) -> str:
    """渲染单个 Section"""
    sec_id = section.get("id", "section")
    classes = section.get("classes", "")
    styles = section.get("styles", {})
    components = section.get("components", [])

    style_str = "; ".join(f"{k}: {v}" for k, v in styles.items()) if styles else ""
    comps_html = "\n  ".join(_render_component(c) for c in components)

    return f"""<section id="{sec_id}" class="{classes}" style="{style_str}">
  {comps_html}
</section>"""


def _render_page(page: dict) -> str:
    """渲染单个页面"""
    sections = page.get("sections", [])
    sections_html = "\n".join(_render_section(s) for s in sections)

    return f"""<template>
  <div>
{sections_html}
  </div>
</template>

<script setup lang="ts">
// Page: {page.get('id', 'index')}
</script>
"""


def _build_layout_default() -> str:
    return """<template>
  <div>
    <slot />
  </div>
</template>
"""


def generate_project(project_id: str, stage_data: dict) -> dict:
    """
    生成完整的 Nuxt 3 项目代码
    stage_data 应包含 stage3/4/5/6 的数据结构
    """
    # 基础配置
    safe_write(project_id, "package.json", DEFAULT_PACKAGE_JSON)
    safe_write(project_id, "nuxt.config.ts", DEFAULT_NUXT_CONFIG)
    safe_write(project_id, "tailwind.config.js", DEFAULT_TAILWIND_CONFIG)

    global_styles = stage_data.get("global_styles", {})
    safe_write(project_id, "assets/css/main.css", _build_global_css(global_styles))

    safe_write(project_id, "layouts/default.vue", _build_layout_default())

    pages = stage_data.get("pages", [])
    for page in pages:
        route = page.get("route", "/")
        page_id = page.get("id", "index")
        if route == "/":
            file_name = "pages/index.vue"
        else:
            # 移除首位 /
            path_part = route.lstrip("/")
            if not path_part.endswith(".vue"):
                file_name = f"pages/{path_part}/index.vue"
            else:
                file_name = f"pages/{path_part}"
        safe_write(project_id, file_name, _render_page(page))

    # 返回生成的文件列表
    from app.core.workspace import list_project_files
    return {
        "project_id": project_id,
        "generated_files": list_project_files(project_id),
    }
