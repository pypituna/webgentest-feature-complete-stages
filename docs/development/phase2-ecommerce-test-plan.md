# Phase 2 全栈测试规划

## 测试目标

验证 LLM 能通过工具调用生成完整的 Nuxt + Prisma + SQLite 全栈项目，并能本地运行。

## 测试项目

- **名称**: 电商网站测试
- **ID**: 07e05d7e-d570-4b69-8b9a-021b56c89307
- **技术栈**: Nuxt 3 + Prisma + SQLite + Tailwind CSS

## 数据模型设计

```prisma
model User {
  id       String   @id @default(cuid())
  email    String   @unique
  name     String?
  orders   Order[]
}

model Product {
  id          String    @id @default(cuid())
  name        String
  price       Int       // 单位：分
  description String    @db.Text
  image       String?
  categoryId  String
  category    Category  @relation(fields: [categoryId], references: [id])
  stock       Int       @default(0)
}

model Category {
  id       String    @id @default(cuid())
  name     String    @unique
  products Product[]
}

model Order {
  id        String     @id @default(cuid())
  userId    String
  user      User       @relation(fields: [userId], references: [id])
  items     OrderItem[]
  total     Int
  status    String     @default("pending")
  createdAt DateTime   @default(now())
}

model OrderItem {
  id        String  @id @default(cuid())
  orderId   String
  order     Order   @relation(fields: [orderId], references: [id])
  productId String
  product   Product @relation(fields: [productId], references: [id])
  quantity  Int
  price     Int
}
```

## 页面结构

| 页面 | 路径 | 功能 |
|------|------|------|
| 首页 | `/` | 商品分类 + 热门商品 |
| 商品列表 | `/products` | 按分类筛选 |
| 商品详情 | `/products/:id` | 单品信息 + 加购 |
| 购物车 | `/cart` | 查看已加购商品 |
| 订单 | `/orders` | 用户订单列表 |

## API Routes (Nuxt Server Routes)

| 路径 | 方法 | 功能 |
|------|------|------|
| `/api/products` | GET | 获取商品列表 |
| `/api/products/:id` | GET | 获取单个商品 |
| `/api/categories` | GET | 获取分类列表 |
| `/api/cart` | POST/GET/DELETE | 购物车操作 |
| `/api/orders` | GET/POST | 订单查询和创建 |

## 测试流程

### Step 1: 创建项目
- 已完成: 项目 ID `07e05d7e-d570-4b69-8b9a-021b56c89307`

### Step 2: 快速通过 Stage 1-6
- Stage 1: 需求分析 → 已保存电商数据
- Stage 2: 技术栈选型 → 选择 Nuxt 3 + Prisma
- Stage 3: 页面结构 → 生成页面骨架
- Stage 4: 组件布局 → 简单布局
- Stage 5: 样式配色 → 基础配色
- Stage 6: 交互逻辑 → 基础交互

### Step 3: Stage 7 重点测试
LLM 必须执行的工具调用序列：

1. `list_files` - 查看工作区状态
2. `write_file` - 生成 `prisma/schema.prisma`
3. `run_terminal` - 执行 `npx prisma migrate dev --name init`
4. `run_terminal` - 执行 `npx prisma generate`
5. `write_file` - 生成 `nuxt.config.ts`
6. `write_file` - 生成 `package.json`（包含 prisma 依赖）
7. `write_file` - 生成 `pages/*.vue`
8. `write_file` - 生成 `server/api/*.ts`（使用 Prisma Client）
9. `run_terminal` - 执行 `npm install`
10. `list_files` - 验证文件结构

### Step 4: 验证项目可运行

1. `npm run dev` 能正常启动
2. 访问页面能看到内容
3. 数据库有正确的表结构（`prisma/dev.db`）

## 关键依赖

```json
{
  "dependencies": {
    "@prisma/client": "^5.0.0"
  },
  "devDependencies": {
    "prisma": "^5.0.0"
  }
}
```

## 成功标准

- ✅ 生成完整 Nuxt 3 项目结构
- ✅ Prisma schema 正确，migrate 成功
- ✅ 页面可访问，有真实内容（非占位符）
- ✅ API routes 能操作数据库
- ✅ `npm run dev` 无报错启动

## 部署方案（后续）

Phase 2 只测试本地运行。Vercel 部署流程：

1. 本地切换 provider 到 postgresql
2. 配置 Neon 连接字符串
3. 执行 `prisma migrate dev`
4. 部署到 Vercel