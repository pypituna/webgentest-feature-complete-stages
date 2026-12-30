# Stage 7 代码生成问题分析与解决方案

**日期**: 2026-04-18
**状态**: ✅ 已修复并验证
**影响**: 生成项目缺少页面文件，仅生成首页

---

## 问题描述

Stage 7 异步生成管线执行后，生成的 Next.js 项目仅包含：
- `app/page.tsx`（首页）
- `app/api/products/route.ts`
- `app/api/cart/route.ts`
- `lib/prisma.ts`
- `prisma/schema.prisma`

**缺失文件**：
- `app/products/page.tsx`（商品列表）
- `app/products/[id]/page.tsx`（商品详情）
- `app/cart/page.tsx`（购物车）
- `app/about/page.tsx`（关于我们）
- `app/contact/page.tsx`（联系我们）

访问 `/products`、`/about`、`/contact` 返回 404。

---

## 根因分析

### 1. Agent 迭代次数不足

**现象**：Stage 7 执行结果中显示：
```json
"agent_reply": "Agent 达到最大迭代次数，任务未完成。"
```

**原因**：CodeAgent 配置 `max_iterations=15`，实际执行了 14 次工具调用：

| 调用顺序 | 工具 | 文件 |
|---------|------|------|
| 1 | list_files | - |
| 2 | write_file | package.json |
| 3 | write_file | tsconfig.json |
| 4 | write_file | next.config.js |
| 5 | write_file | tailwind.config.js |
| 6 | write_file | postcss.config.js |
| 7 | write_file | app/globals.css |
| 8 | write_file | app/layout.tsx |
| 9 | write_file | app/page.tsx |
| 10 | write_file | prisma/schema.prisma |
| 11 | write_file | lib/prisma.ts |
| 12 | write_file | app/api/products/route.ts |
| 13 | write_file | app/api/cart/route.ts |
| 14 | write_file | .env.local |
| **15** | **强制终止** | **未生成页面文件** |

**结论**：第 15 次迭代时 Agent 被强制终止，没来得及生成页面文件。

### 2. Agent 自发读取上下文文件

**发现问题**：Agent 在执行时会自发读取 `design-context.md`、`stage2_tech_stack.json` 等文件，消耗额外迭代配额：

```
1. list_files
2. read_file: stage2_tech_stack.json  ← 未被 Prompt 要求
3. read_file: stage3_page_structure.json ← 未被 Prompt 要求
4. read_file: stage5_styles.json ← 未被 Prompt 要求
5. read_file: stage6_interactions.json ← 未被 Prompt 要求
6. read_file: design-context.md ← 未被 Prompt 要求
7-18. write_file: 配置文件、API路由等
```

这些自发读取消耗了 5 次迭代，导致页面生成被截断。

### 3. Prompt 步骤规划问题

当前 Prompt 步骤顺序：
```
Step 2-8: 前端核心文件（package.json → tailwind → globals.css → layout → page）
Step 9-12: 后端核心文件（prisma schema → prisma client → API routes）
Step 13: 根据 pages 数组生成页面 ← 被排在最后
Step 14-15: 确认文件列表 + npm install
```

**问题**：LLM 严格按照步骤顺序执行，核心基础设施先占用了大量迭代配额，页面生成被挤到迭代上限之外。

---

## 实施的修复方案

### P0-1：增加 max_iterations

**改动**：`stages_generate_async.py:746`
```python
# 原
max_iterations=15,

# 改
max_iterations=25,
```

### P0-2：优化 Prompt 步骤顺序

**改动**：`stages_generate_async.py:629-667`

将原来的 15 步精简为 7 步，页面生成提前到步骤 3：

```
原顺序（15步）：基础设施 → API → 页面（步骤13）
新顺序（7步）：
  步骤 1: list_files
  步骤 2: 批量写入配置文件（6个文件一次完成）
  步骤 3: 【优先】写入所有页面文件
  步骤 4: 数据层（prisma + lib）
  步骤 5: API 路由
  步骤 6: list_files 确认
  步骤 7: prisma migrate + npm install
```

---

## 验证结果

**测试项目**：`b3cc61f2-0b4a-4c58-b8a4-0f7ba9633c86`

**修复前**：
- 18 次工具调用
- "Agent 达到最大迭代次数，任务未完成"
- 仅生成首页 + API 路由

**修复后**（重启后端加载新代码）：
- 生成 49 个文件，耗时 27.8 秒
- agent_reply: "已完成代码生成"
- 全部页面文件生成成功：
  - `app/page.tsx` ✅
  - `app/products/page.tsx` ✅
  - `app/product/[id]/page.tsx` ✅
  - `app/cart/page.tsx` ✅
  - `app/about/page.tsx` ✅
  - `app/contact/page.tsx` ✅

---

## 遗留问题

### P1-1：Stage 7 分批生成

当项目规模更大时（如 10+ 页面），单次生成可能仍会超限。建议实现：
- Stage 7.1: 页面骨架生成
- Stage 7.2: 数据层生成
- Stage 7.3: API 路由生成

### P1-2：Stage 3-5 数据丢失

Stage 4 生成完成后 `output_data` 仅包含 `components`，缺少 `options` 和 `selected_option_id`，导致 Stage 5 验证失败。需要排查 Stage 4 的生成逻辑。

---

## 关键经验

1. **后端重启是必须的**：代码修改后必须重启 uvicorn 才能生效
2. **迭代配额要预留**：Agent 可能会自发执行额外操作（如读取上下文文件）
3. **Prompt 顺序很重要**：关键任务应排在前面，避免被基础设施挤占

---

## 相关文件

- `apps/server/app/api/v1/endpoints/stages_generate_async.py` — Stage 7 异步生成逻辑（已修改）
- `apps/server/app/agent/code_agent.py` — CodeAgent 实现
- `apps/server/aiwebgen.db` — SQLite 数据库