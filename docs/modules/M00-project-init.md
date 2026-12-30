# M00 - 项目初始化模块

> **文档编号**: M00  
> **模块名称**: 项目初始化  
> **创建时间**: 2026-04-11  
> **状态**: 已完成

---

## 功能概述

本模块负责 AIWebGen 项目的初始化和基础环境搭建，包括：
- 项目目录结构创建
- 后端 FastAPI 框架搭建
- 前端 Nuxt3 框架搭建
- 数据库环境配置
- 基础页面实现
- 文档体系建立

---

## 技术方案

### 1. 目录结构

采用前后端分离的 monorepo 结构：
```
apps/
├── server/          # FastAPI 后端
└── web/             # Nuxt3 前端
```

### 2. 后端技术栈

- **框架**: FastAPI 0.115.0
- **配置管理**: Pydantic Settings
- **CORS 处理**: FastAPI CORSMiddleware
- **热重载**: Uvicorn with WatchFiles

### 3. 前端技术栈

- **框架**: Nuxt 3.21.2
- **UI 库**: Element Plus
- **CSS**: Tailwind CSS 3.4.16
- **状态管理**: Pinia
- **构建工具**: Vite 6.4.2

### 4. 数据库

- **类型**: MySQL 8.0
- **部署**: Docker Compose
- **镜像源**: DaoCloud 国内镜像

---

## 实现细节

### 后端配置 (`apps/server/app/config.py`)

```python
class Settings(BaseSettings):
    # 使用 Pydantic Settings 管理环境变量
    # CORS_ORIGINS 使用逗号分隔字符串存储
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    
    @property
    def CORS_ORIGINS_LIST(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
```

**关键决策**: CORS 配置使用字符串而非列表，避免环境变量解析问题。

### 应用入口 (`apps/server/app/main.py`)

```python
def create_app() -> FastAPI:
    settings = get_settings()
    
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
    )
    
    # CORS 配置
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS_LIST,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    @app.get("/health")
    async def health_check():
        return {"status": "healthy"}
    
    return app
```

### 前端代理配置 (`apps/web/nuxt.config.ts`)

```typescript
export default defineNuxtConfig({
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

### Docker Compose 配置

```yaml
services:
  mysql:
    image: m.daocloud.io/docker.io/library/mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: rootpassword
      MYSQL_DATABASE: aiwebgen
      MYSQL_USER: aiwebgen
      MYSQL_PASSWORD: aiwebgen
    ports:
      - "3306:3306"
```

---

## 遇到的问题与解决方案

### 问题 1: CORS 配置解析错误

**现象**: pydantic_settings.sources.SettingsError

**原因**: 环境变量中的列表格式被解析为 JSON，但格式不正确。

**解决**: 改为字符串存储，使用时转换为列表。

### 问题 2: Windows 编码错误

**现象**: UnicodeEncodeError: 'gbk' codec can't encode character

**原因**: Windows PowerShell 默认使用 GBK 编码，不支持某些 Unicode 字符。

**解决**: 移除所有 emoji 字符，使用 ASCII 字符。

### 问题 3: Docker 镜像拉取慢/失败

**现象**: 连接 Docker Hub 超时

**原因**: 官方镜像源在国外，网络连接不稳定。

**解决**: 使用 DaoCloud 国内镜像。

### 问题 4: Python 模块导入错误

**现象**: ModuleNotFoundError: No module named 'app'

**原因**: 项目使用 apps/server 作为根目录，但 Python 不知道去哪里找模块。

**解决**: 设置 PYTHONPATH 环境变量。

### 问题 5: PowerShell 执行策略阻止 npm

**现象**: 无法加载文件 npm.ps1

**原因**: PowerShell 执行策略限制了脚本执行。

**解决**: 直接使用 node 运行 npm-cli。

---

## 接口定义

### 后端 API

**健康检查**
```
GET /health
Response: {"status": "healthy"}
```

**服务信息**
```
GET /
Response: {"name": "AIWebGen", "version": "0.1.0", "status": "running"}
```

### 前端页面

| 页面 | 路径 | 功能 |
|------|------|------|
| 首页 | / | 项目介绍、快速开始 |
| 项目列表 | /projects | 查看项目、创建项目 |
| 项目编辑器 | /projects/:id/editor | Stage 工作区 |
| AI 设置 | /settings | 配置 AI 参数 |

---

## 使用示例

**启动数据库**
```bash
docker-compose up -d mysql
```

**启动后端**
```bash
cd apps/server
$env:PYTHONPATH="apps/server"
venv/Scripts/uvicorn.exe app.main:app --reload --port 8000
```

**启动前端**
```bash
cd apps/web
npm run dev
```

---

## 注意事项

1. **PYTHONPATH 必须设置**: 否则后端无法找到 app 模块
2. **CORS 配置格式**: 使用逗号分隔的字符串，不是 JSON 数组
3. **Windows 编码**: 避免使用 emoji 等特殊字符
4. **Docker 镜像**: 国内用户建议使用 DaoCloud 镜像

---

## 变更历史

| 日期 | 变更内容 | 作者 |
|------|----------|------|
| 2026-04-11 | 初始创建，记录初始化过程 | AIWebGen Team |
