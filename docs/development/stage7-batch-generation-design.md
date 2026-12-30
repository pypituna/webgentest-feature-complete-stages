# Stage 7 分批生成架构设计

**日期**: 2026-04-18
**状态**: 设计阶段
**目标**: 解决复杂项目（10+ 页面）生成超限问题

---

## 问题背景

当前 Stage 7 单次调用 CodeAgent 生成所有文件：
- 配置文件（package.json, tsconfig, next.config 等）
- 页面文件（app/page.tsx, app/products/page.tsx 等）
- 数据层（prisma/schema.prisma, lib/prisma.ts）
- API 路由（app/api/products/route.ts 等）

**瓶颈**：
- `max_iterations=25` 对简单项目（5-6 页面）足够
- 复杂项目（10+ 页面 + 多 API + 多组件）可能超限
- Agent 自发读取消耗迭代配额

---

## 分批架构设计

### 子阶段划分

| 子阶段 | 任务 | 预估迭代 | 依赖 |
|--------|------|---------|------|
| **7.1** | 页面骨架生成 | 8-12 | Stage 1 pages + Stage 3 layout |
| **7.2** | 数据层生成 | 4-6 | Stage 7.1 完成 |
| **7.3** | API 路由生成 | 6-8 | Stage 7.2 完成 |
| **7.4** | 组件填充 | 8-10 | Stage 7.1 + 7.3 完成 |
| **7.5** | 安装验证 | 2-3 | 所有子阶段完成 |

### 执行流程

```
用户点击 "生成代码"
    ↓
Stage 7.1 开始 → 页面骨架（空白页面 + 路由）
    ↓
Stage 7.2 开始 → Prisma schema + client
    ↓
Stage 7.3 开始 → API 路由（基于 schema）
    ↓
Stage 7.4 开始 → 组件填充（Header, Footer, UI组件）
    ↓
Stage 7.5 开始 → npm install + prisma migrate
    ↓
完成，返回预览链接
```

### 状态追踪

扩展 `stage_states` 表或新增 `stage7_subtasks` 表：

```json
{
  "stage_number": 7,
  "status": "in_progress",
  "subtasks": [
    {"id": "7.1", "name": "页面骨架", "status": "completed", "files": ["app/page.tsx", ...]},
    {"id": "7.2", "name": "数据层", "status": "in_progress", "files": []},
    {"id": "7.3", "name": "API路由", "status": "pending", "files": []},
    {"id": "7.4", "name": "组件填充", "status": "pending", "files": []},
    {"id": "7.5", "name": "安装验证", "status": "pending", "files": []}
  ],
  "current_subtask": "7.2",
  "progress": 40
}
```

---

## API 设计

### 触发分批生成

```
POST /api/v1/projects/{project_id}/stages/7/generate
Response: {
  "task_id": "task-xxx",
  "subtask_count": 5,
  "estimated_time": "120-180s"
}
```

### 查询进度

```
GET /api/v1/projects/{project_id}/stages/7/progress
Response: {
  "current_subtask": "7.2",
  "progress": 40,
  "subtasks": [...],
  "files_generated": 15,
  "files_total": 50
}
```

---

## Prompt 设计

### Stage 7.1: 页面骨架

```
你是 Next.js 页面架构师。
任务：生成项目页面骨架文件。

项目信息：
- 页面列表：{{pages}}
- 技术栈：{{tech_stack}}

要求：
1. 为每个页面创建空白骨架文件（app/page.tsx, app/products/page.tsx 等）
2. 骨架包含：页面路由、基本布局结构、占位文本
3. 使用 Tailwind CDN 样式
4. 不需要填充实际内容，只搭建骨架结构

输出：
- write_file: app/page.tsx
- write_file: app/products/page.tsx
- write_file: app/products/[id]/page.tsx
- ...（根据 pages 数组）

完成后回复 "页面骨架生成完成，共 N 个文件"
```

### Stage 7.2: 数据层

```
你是 Prisma 数据模型专家。
任务：根据需求生成 Prisma schema 和 client。

项目信息：
- 页面功能：{{pages}}
- 技术栈：{{tech_stack}}（SQLite/PostgreSQL）

要求：
1. 分析页面功能，提取数据模型（Product, Cart, User 等）
2. 生成 prisma/schema.prisma
3. 生成 lib/prisma.ts client
4. SQLite 兼容：enum 用 String 替代

输出：
- write_file: prisma/schema.prisma
- write_file: lib/prisma.ts

完成后回复 "数据层生成完成"
```

### Stage 7.3: API 路由

```
你是 Next.js API 开发专家。
任务：基于 Prisma schema 生成 API 路由。

数据模型：{{schema_content}}

要求：
1. 为每个模型生成 CRUD API
2. app/api/products/route.ts → GET, POST
3. app/api/products/[id]/route.ts → GET, PUT, DELETE
4. app/api/cart/route.ts → GET, POST, DELETE

输出：
- write_file: app/api/products/route.ts
- write_file: app/api/products/[id]/route.ts
- write_file: app/api/cart/route.ts

完成后回复 "API 路由生成完成"
```

---

## 前端 UI 设计

### 进度显示组件

```vue
<template>
  <div class="stage7-progress">
    <el-progress :percentage="progress" :format="formatProgress" />
    <div class="subtasks">
      <div v-for="subtask in subtasks" :key="subtask.id" class="subtask-item">
        <el-icon v-if="subtask.status === 'completed'"><Check /></el-icon>
        <el-icon v-else-if="subtask.status === 'in_progress'"><Loading /></el-icon>
        <el-icon v-else><Clock /></el-icon>
        <span>{{ subtask.name }}</span>
      </div>
    </div>
    <div class="files-count">
      已生成 {{ files_generated }} / {{ files_total }} 个文件
    </div>
  </div>
</template>
```

### 交互流程

1. 用户点击 "生成代码"
2. 弹出进度对话框，显示子阶段进度
3. 每个子阶段完成后打勾
4. 全部完成后显示 "预览" 按钮

---

## 实现步骤

1. **P1-1-2**: ✅ 修改 `stages_generate_async.py`，拆分 Stage 7 为 4 个子任务
   - 新增 `STAGE7_SUBTASKS` 定义（7.1 页面骨架, 7.2 数据层, 7.3 API路由, 7.4 安装验证）
   - 新增 `_run_stage7_subtask()` 子任务执行函数
   - 新增 `/7/generate-batch` 分批生成接口
   - 新增 `/7/progress` 进度查询接口
2. **P1-1-3**: 前端 editor.vue 添加进度显示组件（待实现）
3. **P1-1-4**: 10+ 页面复杂项目测试验证（待实现）

---

## 风险评估

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| 子阶段依赖失败 | 后续阶段无法执行 | 每阶段检查前置条件，失败时重试 |
| 并行执行冲突 | 文件写入冲突 | 串行执行，每阶段独立输出目录 |
| 进度追踪不准 | UI 显示错误 | 基于文件数量计算进度 |

---

## 备注

- 当前 `max_iterations=25` 对 5-6 页面项目已足够
- 分批生成主要针对 10+ 页面复杂项目
- 可作为可选功能：简单项目单次生成，复杂项目分批生成