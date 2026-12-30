# 用户认证系统实施计划

> **目标**: 为 AIWebGen 添加用户注册/登录功能

## 架构设计

### 技术选型
- **JWT**: `PyJWT` 用于 token 生成和验证
- **密码哈希**: `bcrypt` 或 `passlib[bcrypt]`
- **依赖注入**: FastAPI 的 `Depends` 实现认证中间件

### 数据模型
- `User`: id, username, email, hashed_password, created_at, updated_at
- Project 表增加 `owner_id` 外键关联 User

### API 端点
- `POST /api/v1/auth/register` - 注册
- `POST /api/v1/auth/login` - 登录
- `POST /api/v1/auth/logout` - 登出（前端清除 token）
- `GET /api/v1/auth/me` - 获取当前用户信息
- `GET /api/v1/projects` - 返回当前用户的项目（增加认证过滤）

### 前端变更
- 新增登录/注册页面
- Token 存储在 localStorage
- 所有 API 请求携带 Authorization header
- 未登录用户引导到登录页

## 实施步骤

### Step 1: 安装依赖
- 添加 PyJWT 和 passlib[bcrypt] 到 requirements.txt

### Step 2: 数据库模型
- 新增 User 模型
- Project 增加 owner_id 外键
- 创建 Alembic 迁移脚本

### Step 3: 认证工具
- 创建 `app/auth.py` - JWT 生成/验证、密码哈希
- 创建 `app/dependencies.py` - get_current_user 依赖

### Step 4: Auth API 端点
- 创建 `app/api/v1/endpoints/auth.py`
- 注册/登录/获取当前用户

### Step 5: 项目 API 改造
- projects 端点增加 owner_id 过滤
- stages 端点增加权限校验

### Step 6: 前端登录页
- 创建 `pages/login.vue`
- 创建 `pages/register.vue`
- 创建 `composables/useAuth.ts`

### Step 7: API 拦截器
- Nuxt 插件自动附加 token 到所有请求
- 未登录重定向到登录页
