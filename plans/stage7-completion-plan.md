# Stage 7 完成计划

## 目标
在明天早上之前，完成后端驱动的 Stage 7 代码生成 → 构建 → 预览启动，用户打开浏览器即可看到完整作品。

## 核心策略
1. **后端驱动**：Stage 7 不再依赖 LLM 异步生成，改为后端根据前几阶段确认的数据（页面结构、组件样式、配色主题、交互方案）直接拼接生成静态 HTML。
2. **前端轻量化**：前端仅负责调用 API 和展示状态变化（已生成 / 已构建 / 预览中），不处理复杂逻辑。
3. **构建简化**：生成的静态 HTML 直接由 Python 内置 HTTP 服务器托管，无需 npm build。
4. **预览启动**：后端启动一个独立端口（如 9001）的静态文件服务，返回预览 URL。

## 实施步骤

### Step 1: 后端 `/7/generate` 改造
- 修改 `apps/server/app/api/v1/endpoints/stages_generate_async.py`
- 将 `_do_generate()` 改为直接生成，不调用 LLM
- 读取 Stage 3 页面结构、Stage 4 组件选择、Stage 5 配色主题、Stage 6 交互方案
- 根据数据拼接 4 个页面：index.html, articles.html, article.html, about.html
- 写入项目 workspace 目录
- 更新 stage7 状态为 completed，返回 generated_files

### Step 2: 后端 `/7/build` 改造
- build 接口直接标记成功，静态 HTML 无需真实构建
- 返回 `success: true`

### Step 3: 后端 `/7/preview` 改造
- 启动一个 Python HTTP 服务器（`http.server` 或 `uvicorn.staticfiles`）托管 workspace
- 使用独立端口 9001，返回 `url: http://localhost:9001/`
- 将 preview_url 持久化到 stage7.output_data

### Step 4: 前端 `editor.vue` 适配
- `generateStage7`：直接调用 `/7/generate`，成功后设置 `stage7Status.generated = true`
- `buildStage7`：调用 `/7/build`，成功后设置 `stage7Status.built = true`
- `startPreview`：调用 `/7/preview`，成功后设置 `stage7Status.preview_url`
- 加载时 `loadStage7`：正确读取后端返回的 `preview_url` 和状态

### Step 5:  tonight 执行脚本
- 写一个一键执行脚本 `scripts/tonight-deploy.sh`
- 确保服务启动后，自动触发当前项目的生成、构建、预览

### Step 6: 文档
- 更新 `docs/development/progress.md`
- 新建 `docs/modules/M07-deployment.md`

## 风险与规避
- 风险：后端生成逻辑有误导致页面空白
- 规避：生成后读取文件验证内容长度，确保每个页面 > 2KB

## 验收标准
- [ ] 打开 `http://localhost:9001/` 能看到深色主题博客首页
- [ ] 点击导航能在首页、文章列表、文章详情、关于我之间切换
- [ ] 前端 Stage 7 显示"已生成 / 已构建 / 运行中"
