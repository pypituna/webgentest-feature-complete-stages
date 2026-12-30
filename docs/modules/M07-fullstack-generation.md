# M07 - 全栈代码生成验证

## 概述

验证 Stage 7 动态生成功能，确保选择 Next.js + Prisma 方案时能生成带后端 API 和数据库的完整项目。

## 测试日期

2026-04-18

## 测试项目

- 项目 ID: `eff56dcf-3307-45d7-a1da-73277f7570f8`
- 项目名: 全栈电商测试
- 技术栈: Next.js 14 + Prisma + SQLite

## 发现的问题与修复

### 1. TechStackOption Pydantic Model 缺少字段

**问题**: Stage 2 API 返回的技术栈选项缺少 `local_preview`, `external_services`, `preview_note` 字段。

**根因**: `TechStackOption` 类定义未包含这些字段，导致 Pydantic 在序列化时丢弃。

**修复**: 在 `apps/server/app/api/v1/endpoints/stages.py` 中添加：
```python
class TechStackOption(BaseModel):
    ...
    local_preview: Optional[bool] = None  # 是否可本地完整预览
    external_services: Optional[List[str]] = None  # 依赖的第三方服务
    preview_note: Optional[str] = None  # 预览说明
```

### 2. Stage 6 需设置 selected_option_id

**问题**: Stage 7 generate 返回 400 错误，提示 "Stage 6 交互逻辑方案尚未确认"。

**根因**: Stage 6 的 `output_data.selected_option_id` 为 null，即使 Stage 6 save 成功。

**解决**: 调用 Stage 6 save 时传入 `selected_option_id: 'option-a'`。

### 3. SQLite 不支持 Prisma Enum

**问题**: `npx prisma generate` 报错，SQLite connector 不支持 enum 类型。

**修复**: 将 `OrderStatus` 和 `PaymentStatus` enum 改为 String 字段：
```prisma
status        String   @default("PENDING")  // PENDING, PROCESSING, SHIPPED...
paymentStatus String   @default("PENDING")  // PENDING, PAID, FAILED...
```

## 验证结果

### 生成的文件结构

```
workspace/project-eff56dcf-.../
├── app/
│   ├── api/
│   │   ├── products/route.ts  # 商品 CRUD API
│   │   └── cart/route.ts      # 购物车 API
│   ├── globals.css
│   ├── layout.tsx             # 根布局
│   └── page.tsx               # 首页
├── lib/
│   └── prisma.ts              # Prisma 客户端
├── prisma/
│   └── schema.prisma          # 数据模型定义
├── package.json               # 含 Next.js + Prisma 依赖
├── tailwind.config.js
├── tsconfig.json
├── next.config.js
└── .env                       # DATABASE_URL 配置
```

### Prisma Schema 包含的模型

- User（用户）
- Category（分类）
- Product（商品）
- Order（订单）
- OrderItem（订单项）
- CartItem（购物车项）
- Review（评价）

### API 实现的功能

**Products API** (`/api/products`):
- GET: 获取商品列表（支持分页、搜索、分类筛选）
- POST: 创建商品

**Cart API** (`/api/cart`):
- GET: 获取购物车内容
- POST: 添加商品到购物车
- PUT: 更新购物车商品数量
- DELETE: 移除购物车商品

### 安装与初始化

```bash
npm install                    # ✓ 成功
npx prisma generate            # ✓ 成功（修复 enum 后）
```

## 本地预览测试结果

### 2026-04-18 测试执行

1. **数据库初始化**: `npx prisma migrate dev --name init` ✓ 成功
2. **服务启动**: `PORT=3001 npm run dev` ✓ 成功（避免与 AIWebGen 端口冲突）
3. **API 测试**:
   - `/api/products` GET → ✓ 返回空商品列表
   - `/api/products` POST → ✓ 创建商品成功（需提供 `slug` 字段）
   - `/api/cart` GET → ✓ 返回空购物车
4. **前端测试**:
   - `/` 首页 → ✓ 完整电商布局（导航、Hero、优势展示、Footer）
   - `/products` → ❌ **404 Not Found**（页面未生成）
   - `/about` → ❌ **404 Not Found**（页面未生成）
   - `/contact` → ❌ **404 Not Found**（页面未生成）

### 发现的新问题

**页面生成不完整**: Stage 7 只生成了首页 (`page.tsx`) 和 API 路由，缺少导航栏中链接的其他页面。layout.tsx 包含完整导航，但实际页面文件不存在。

**修复建议**: Stage 7 prompt 需要明确要求生成所有页面：
- `/products` 商品列表页
- `/products/[slug]` 商品详情页
- `/about` 关于我们
- `/contact` 联系我们
- `/cart` 购物车页面

## 改进建议

### Prompt 优化

Stage 7 的 Next.js + Prisma prompt 应添加提示：
```
注意：SQLite 不支持 enum 类型，状态字段请使用 String 并注释可选值
```

### 流程优化

1. Stage 4-6 的 chat/save 流程可简化，目前需要手动调用多个端点
2. 可考虑添加"一键完成 Stages 3-6"的批量接口

## 相关提交

- `TechStackOption` 字段修复: stages.py patch
- Prisma schema enum 修复: workspace 文件修改