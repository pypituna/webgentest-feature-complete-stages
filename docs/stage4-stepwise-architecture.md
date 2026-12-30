# Stage 4 分步架构设计

## 问题背景

### 原始架构问题

Stage 4 原设计一次性生成所有内容：
- 输入：需求 JSON + 技术栈 JSON + 选定的页面结构 JSON（数千字）
- 要求：生成 3 个方案 + 3 个 HTML 文件 + JSON 文件
- 结果：任务运行超过 20 分钟仍无输出，AI 卡死

### 根因分析

对比 Hermes Agent 的防护机制，发现我们缺失：

| 机制 | Hermes 实现 | 我们缺失 |
|------|------------|---------|
| 迭代预算消耗追踪 | `iteration_budget.consume()` | ❌ 只有 max_iterations |
| finish_reason 检查 | "stop" 时退出循环 | ❌ 未检查 |
| Per-call timeout | 每个 API 调用独立超时 | ❌ 一次卡死整个任务 |
| Prompt 分步注入 | Context 按需注入 | ❌ 一次性塞满 |

但最核心的问题是 **Prompt 设计**：
- Stage 4 不应该是"选择页面布局"，因为 Stage 3 已选定
- Stage 4 应该是"为每个组件生成样式选项"

---

## 正确理解 Stage 4

### 业务语义

```
Stage 3（页面结构）选定后：
  首页需要的组件：Sidebar, Hero, ArticleList, Footer

Stage 4（组件样式）应为：
  - Sidebar → 生成 2-3 种 sidebar 样式选项
  - Hero → 生成 2-3 种 hero 样式选项  
  - ArticleList → 生成 2-3 种文章列表样式选项
  - Footer → 生成 2-3 种 footer 样式选项

用户选择：
  Sidebar: opt-2（侧边导航栏）
  Hero: opt-1（极简标题）
  ArticleList: opt-3（卡片网格）
  Footer: opt-1（底部版权）

最终组合成一个完整页面样式
```

---

## 新架构设计

### 核心原则：轻量、分步、单任务

```
每个 AI 任务限制：
  - Prompt 长度 < 500 字符
  - max_iterations = 3
  - max_tokens = 1000
  - 单一输出目标
```

### Step 4.1：提取组件清单

```
输入：Stage 3 选定的页面结构（只需 components 列表）
输出：组件清单 JSON
任务：轻量，只做数据提取
预期耗时：5-10s
```

### Step 4.2：逐个生成组件样式

```
串行执行（避免并发问题）：
  for component in components:
    generate_component_options(component)
    
每个任务：
  输入：组件名称 + 功能描述 + 技术栈风格
  输出：2-3 个样式选项 JSON + 预览文件名列表
  工具：write_file → components/{name}.json
  预期耗时：5-10s per component
```

### Step 4.3：汇总保存

```
输入：所有组件的样式选项
输出：stage4_output.json（汇总）
预期耗时：5s
```

---

## API 端点设计

```python
# 新增端点

# Step 1: 提取组件清单（同步，轻量）
POST /stages/4/extract-components
  → 返回 components 列表（无需 AI）

# Step 2: 单组件样式生成（异步，轻量）
POST /stages/4/generate-component
  Body: {"component_name": "Sidebar"}
  → 返回 task_id
  
# Step 3: 汇总所有结果（同步）
POST /stages/4/aggregate
  → 返回完整的 stage4_output

# 或者简化为一个入口：
POST /stages/4/generate  # 内部分步执行，串行调用 Step 2
```

---

## 验证测试

### 轻量级测试结果

```python
测试条件：
  - Prompt 长度: 504 字符
  - max_iterations: 3
  - max_tokens: 1000
  - 单一输出: sidebar.json

结果：
  - 耗时: 9.1s ✅
  - 迭代次数: 2/3 ✅
  - Tool call: write_file ✅
  - Options: 2 个 ✅
```

### 测试代码

```python
import asyncio
from app.ai_provider import OpenAICompatibleProvider
from app.agent.code_agent import run_code_agent

async def test_lightweight_component():
    provider = OpenAICompatibleProvider(
        base_url='https://aiping.cn/api/v1',
        api_key='YOUR_API_KEY',
        model='Kimi-K2.5'
    )
    
    system_prompt = """你是前端组件设计专家。
任务：为一个"技术博客侧边栏"组件生成 2 种样式选项。

输出要求：
1. 使用 write_file 工具写入 JSON 文件
2. JSON 格式：{"component": "Sidebar", "options": [{"id": "opt-1", "name": "...", "description": "..."}, ...]}
3. 文件路径：sidebar.json
4. 完成后回复"已完成"
"""
    
    result = await run_code_agent(
        system_prompt=system_prompt,
        messages=[{"role": "user", "content": "请生成 Sidebar 组件的样式选项"}],
        project_id="test-project",
        max_iterations=3,
        max_tokens=1000,
        provider=provider,
    )
    
    return result

asyncio.run(test_lightweight_component())
```

---

## 输出数据格式

### 单组件 JSON

```json
{
  "component": "Sidebar",
  "options": [
    {
      "id": "opt-1",
      "name": "简约侧边栏",
      "description": "左侧固定，含logo+导航+作者简介",
      "preview_file": "preview-sidebar-opt-1.html"
    },
    {
      "id": "opt-2",
      "name": "扩展侧边栏",
      "description": "左侧固定，含分类标签+热门文章列表",
      "preview_file": "preview-sidebar-opt-2.html"
    }
  ]
}
```

### Stage 4 汇总 JSON

```json
{
  "components": [
    {
      "name": "Sidebar",
      "options": [...],
      "selected_option_id": null
    },
    {
      "name": "Hero",
      "options": [...],
      "selected_option_id": null
    },
    {
      "name": "ArticleList",
      "options": [...],
      "selected_option_id": null
    },
    {
      "name": "Footer",
      "options": [...],
      "selected_option_id": null
    }
  ]
}
```

---

## 关键经验总结

### 1. Prompt 轻量化

```
❌ 错误：一次性注入全部历史 context（需求 + 技术栈 + 页面结构）
✅ 正确：只注入当前任务所需的 context（组件名称 + 功能描述）
```

### 2. 任务拆分

```
❌ 错误：一个任务生成 N 个方案 + N 个文件
✅ 正确：一个任务只生成一个组件的选项
```

### 3. 迭代控制

```
❌ 错误：max_iterations=15，无限循环
✅ 正确：max_iterations=3，快速完成
```

### 4. Token 控制

```
❌ 错误：不限制 max_tokens，AI 可能输出过多
✅ 正确：max_tokens=1000，强制精简输出
```

---

## 后续优化

1. **finish_reason 检查**：在 code_agent.py 中检测 `response.choices[0].finish_reason == "stop"` 时退出循环
2. **Per-call timeout**：每次工具调用设置独立超时监控
3. **用户选择后的 HTML 生成**：用户选定组件样式后，单独调用生成预览 HTML

---

## 文档更新记录

- 2026-04-16: 初版，记录架构设计和验证测试结果