# 环境搭建指南

> **文档编号**: DEV-001  
> **创建时间**: 2026-04-11  
> **适用平台**: Windows / macOS / Linux

---

## 前置要求

| 工具 | 版本要求 | 用途 |
|------|----------|------|
| Python | 3.11+ | 后端开发 |
| Node.js | 20+ | 前端开发 |
| MySQL | 8.0+ | 数据存储 |
| Git | 任意 | 版本控制 |

---

## 后端环境搭建（FastAPI）

### 1. 创建虚拟环境

```bash
cd apps/server

# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

在项目根目录创建 `.env` 文件：

```env
# 应用配置
APP_NAME=AIWebGen
APP_VERSION=0.1.0
DEBUG=true

# 服务器配置
HOST=0.0.0.0
PORT=8000

# 数据库配置
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=aiwebgen
MYSQL_PASSWORD=aiwebgen
MYSQL_DATABASE=aiwebgen

# AI配置（请替换为你的API密钥）
AI_BASE_URL=https://api.openai.com/v1
AI_API_KEY=sk-your-api-key-here
AI_MODEL=gpt-4o
AI_TEMPERATURE=0.7

# 工作目录
WORKSPACE_DIR=workspace

# CORS配置
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

### 4. 启动开发服务器

**注意**: 由于项目使用 `apps/server` 作为根目录，需要设置 `PYTHONPATH`。

**Windows PowerShell:**
```bash
# 在项目根目录执行
$env:PYTHONPATH="apps/server"
apps/server/venv/Scripts/uvicorn.exe app.main:app --reload --port 8000
```

**Windows CMD:**
```cmd
set PYTHONPATH=apps/server
apps/server/venv/Scripts/uvicorn.exe app.main:app --reload --port 8000
```

**macOS/Linux:**
```bash
PYTHONPATH=apps/server uvicorn app.main:app --reload --port 8000
```

访问 http://localhost:8000 验证后端运行正常。

**已知问题**: Windows 终端可能不支持某些 Unicode 字符（如 emoji），如果出现编码错误，请检查 `app/main.py` 中的 print 语句。

---

## 前端环境搭建（Nuxt 3）

### 1. 安装依赖

```bash
cd apps/web
npm install
```

### 2. 配置开发代理

确保 `apps/web/nuxt.config.ts` 包含代理配置：

```typescript
export default defineNuxtConfig({
  devtools: { enabled: true },
  modules: [
    '@element-plus/nuxt',
    '@pinia/nuxt'
  ],
  css: ['~/assets/css/main.css'],
  devServer: {
    port: 3000
  },
  nitro: {
    devProxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  }
})
```

### 3. 启动开发服务器

```bash
npm run dev
```

访问 http://localhost:3000 验证前端运行正常。

**注意**: 如果 `npm` 命令因执行策略被阻止，可以直接使用 node 运行：
```bash
node "C:\Program Files\nodejs\node_modules\npm\bin\npm-cli.js" run dev
```

---

## MySQL 环境配置

### 方式一：使用 Docker Compose（推荐）

项目根目录已提供 `docker-compose.yml`：

```bash
# 启动 MySQL
docker-compose up -d mysql

# 查看状态
docker-compose ps
```

**国内镜像加速**: 如果镜像拉取速度慢，已配置 DaoCloud 国内镜像：
```yaml
# docker-compose.yml
services:
  mysql:
    image: m.daocloud.io/docker.io/library/mysql:8.0
    # ...
```

### 方式二：本地 MySQL

1. 安装 MySQL 8.0+
2. 创建数据库和用户：

```sql
CREATE DATABASE aiwebgen CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'aiwebgen'@'localhost' IDENTIFIED BY 'aiwebgen';
GRANT ALL PRIVILEGES ON aiwebgen.* TO 'aiwebgen'@'localhost';
FLUSH PRIVILEGES;
```

---

## 验证安装

### 后端健康检查

```bash
curl http://localhost:8000/health
```

预期返回：
```json
{"status": "healthy"}
```

### 前端访问

打开浏览器访问 http://localhost:3000，应能看到 Nuxt 3 欢迎页面。

---

## 常见问题

### Q: 后端启动报错 "ModuleNotFoundError: No module named 'app'"

需要设置 `PYTHONPATH` 环境变量：
```bash
$env:PYTHONPATH="apps/server"  # Windows PowerShell
export PYTHONPATH=apps/server    # macOS/Linux
```

### Q: 后端启动报错 "error parsing value for field CORS_ORIGINS"

`.env` 文件中的 `CORS_ORIGINS` 必须是逗号分隔的字符串，不是 JSON 数组：
```env
# 正确
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# 错误
CORS_ORIGINS=["http://localhost:3000"]
```

### Q: 后端启动报错 "UnicodeEncodeError: 'gbk' codec can't encode character"

Windows 终端不支持某些 Unicode 字符（如 emoji）。已在 `app/main.py` 中修复，如果还有问题，请删除所有 emoji 字符。

### Q: 前端 npm 命令被阻止执行

PowerShell 执行策略可能阻止 npm 脚本。解决方案：
1. 直接使用 node 运行 npm-cli：
   ```bash
   node "C:\Program Files\nodejs\node_modules\npm\bin\npm-cli.js" install
   ```
2. 或修改 PowerShell 执行策略（需要管理员权限）

### Q: Docker 镜像拉取失败/超时

1. 配置 Docker Desktop 使用国内镜像源
2. 或使用已配置的 DaoCloud 镜像：`m.daocloud.io/docker.io/library/mysql:8.0`
3. 检查 Docker 代理配置是否正确

### Q: 前端代理不生效

检查后端是否运行在 8000 端口，且前端配置正确。

### Q: MySQL 连接失败

检查 MySQL 服务是否运行，且 `.env` 中的配置正确。

---

## 变更历史

| 日期 | 变更内容 | 作者 |
|------|----------|------|
| 2026-04-11 | 补充实际启动步骤、常见问题解决方案 | AIWebGen Team |
| 2026-04-11 | 初始创建 | AIWebGen Team |
