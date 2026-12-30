# TDD 测试报告 - Stage 1-7 全流程验证

**测试日期**: 2026-04-16
**测试项目**: AIWebGen 端到端生成流程
**测试模型**: Kimi-K2.5 (aiping provider)
**测试结果**: ✓ 通过

---

## 测试概述

本次测试覆盖 AIWebGen 的完整 7 阶段流程：
1. Stage 1: 需求分析
2. Stage 2: 技术栈推荐
3. Stage 3: 页面结构规划
4. Stage 4: 组件布局方案
5. Stage 5: 样式配色
6. Stage 6: 交互逻辑
7. Stage 7: 代码生成

---

## 测试项目详情

### 项目 A: `5fe21e9a-fd14-45d2-bf09-0f363042fc3e`

| Stage | 状态 | 耗时 | 备注 |
|-------|------|------|------|
| 1 | completed | ~90s | 需求分析成功 |
| 2 | completed | 立即 | 推荐+确认 |
| 3 | completed | 112s | 页面结构生成 |
| 4 | completed | **47s** | 批量生成优化 |
| 5 | completed | 6s | 样式方案 |
| 6 | completed | 5s | 交互逻辑 |
| 7 | completed | 347s | 代码生成+合并 |

### 项目 B: `ad91ff6b-e742-4cd8-a460-aff29e795c4b`

Stage 4 因逐组件生成超时（14组件×30s=420s），未完成。触发优化。

---

## 关键修复记录

### 修复 1: Stage 4 批量生成

**问题**: 原逻辑逐个组件调用 LLM，14 个组件耗时超 400s，超出 300s 超时阈值。

**解决方案**: 改为单次 LLM 调用生成所有组件的 JSON 配置。

**效果**: 耗时从 420s+ 降低到 **47s**。

**代码变更**: `stages_generate_async.py` 第 246-328 行

```python
# 原：for comp_name in components_list: 逐个生成
# 新：batch_prompt 一次生成所有组件
```

### 修复 2: Stage 7 index.html 合成

**问题**: LLM merge 超时，且 `component_htmls` 提取逻辑可能遗漏参数名变体。

**解决方案**: 
1. 改为 Python 直接合成（不调用 LLM）
2. 从磁盘读取已写入的组件文件（而非依赖 tool_calls 提取）
3. 支持多种参数名：`content`, `file_content`, `text`, `data`

**效果**: 合成耗时从 60s+ 降低到 <1s。

**代码变更**: `stages_generate_async.py` 第 754-820 行

```python
# 新增：read_component_html() 从磁盘读取
# 新增：start = time.time() 在写入前重新初始化计时
```

### 修复 3: Stage 1 analyze 请求体

**问题**: `POST /stages/1/analyze` 返回 422，缺少请求体。

**解决方案**: 客户端传入空 JSON `{}`。

---

## 生成的 HTML 验证

### index.html 检查结果

| 检查项 | 状态 |
|--------|------|
| Unsplash 图片 | ✓ 存在 (5+ URLs) |
| Lucide 图标 | ✓ 存在 (20+ icons) |
| Tailwind CDN | ✓ 正确引入 |
| Lucide CDN | ✓ unpkg.com/lucide@latest |
| Lucide 初始化 | ✓ lucide.createIcons() |
| Header 内容 | ✓ 完整 |
| Hero 内容 | ✓ 完整 |
| Footer 内容 | ✓ 完整 |

**文件大小**: ~26KB

### 示例组件 URL 验证

```
Header.html:
- https://images.unsplash.com/photo-1472099625455-3ad3a0f0f399?w=100&h=100&fit=crop
- <i data-lucide="folder">, <i data-lucide="search">

Hero.html:
- https://images.unsplash.com/photo-1551434678-e076c9db5cd8?w=800&h=400&fit=crop
- <i data-lucide="layers">

ArticleList.html:
- https://images.unsplash.com/photo-1455390582262-4a1abab75418?w=400&h=300&fit=crop
- <i data-lucide="search">, <i data-lucide="folder">
```

---

## 测试脚本

```python
import requests
import json
import time
import sqlite3

BASE_URL = "http://127.0.0.1:8000/api/v1"
PROJECT_ID = "<your-project-id>"

# 认证
login_resp = requests.post(f"{BASE_URL}/auth/login", 
    json={"username": "test", "password": "123456"})
token = login_resp.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# Stage 1-7 流程
for stage in range(1, 8):
    gen_resp = requests.post(
        f"{BASE_URL}/projects/{PROJECT_ID}/stages/{stage}/generate",
        headers=headers, json={})
    # ... poll_task, select/save ...
```

---

## Pipeline 依赖规则

| Stage | 前置条件 | 选择/保存方式 |
|-------|----------|---------------|
| 1 | 无 | 无 |
| 2 | Stage 1 completed | `/confirm` + `option_id` |
| 3 | Stage 2 confirmed | `/select` + `option_id` |
| 4 | Stage 3 selected | `/select` + `option_id` (批量) |
| 5 | Stage 4 selected | `/save` + `selected_option_id` |
| 6 | Stage 5 saved | `/save` + `selected_option_id` |
| 7 | Stage 6 saved | 无 |

**关键**: `selected_option_id` 必须在 DB 中非空，否则后续 Stage 返回 400。

---

## 遗留问题

### 已解决

1. ✓ Stage 4 超时 → 批量生成
2. ✓ Stage 7 merge 超时 → Python 直接合成
3. ✓ tool_calls 参数提取 → 支持多参数名 + 磁盘读取
4. ✓ `start` 变量未初始化 → 在 Step 3 前重新初始化

### 待验证

- 多项目并行生成稳定性
- 前端预览 iframe 显示正确性
- 部署流程集成

---

## 后续测试计划

1. 创建 3 个测试项目并行验证
2. 检查前端 `/editor` 页面预览功能
3. 验证 Stage 7 生成的 HTML 在 iframe 中正确渲染

---

**测试执行**: Hermes Agent (荷鲁斯)
**文档版本**: v1.0