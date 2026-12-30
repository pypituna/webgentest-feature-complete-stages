# Stage 7 运行逻辑重构计划

## 背景
当前 Stage 7 的生成、构建、预览逻辑存在以下问题：
1. 重新生成时未关闭旧预览进程
2. 构建硬编码 `nuxi generate`，不支持 Next.js / Astro / Nuxt 全栈
3. 预览只支持静态 `python http.server`，不支持动态网站
4. 顶部"保存/确认/下一步"按钮在 Stage 7 多余
5. 缺少项目下载功能

## 设计确认（2026-04-21）

### 1. 重新生成流程
```
点击"重新生成" → 停止旧预览 → 清理旧文件（保留 node_modules）→ AI CodeAgent 生成新代码 → 提示"生成完成"
```
- 用户手动点击"构建" → 构建完成 → 用户手动点击"启动预览"

### 2. 构建支持多技术栈
| 技术栈 | 构建命令 | 产物目录 |
|--------|----------|----------|
| Nuxt 3 静态 | `npx nuxi generate` | `.output/public/` |
| Nuxt 3 + Prisma 全栈 | `npx nuxi build` | `.output/` |
| Next.js | `next build` | `.next/` |
| Astro | `astro build` | `dist/` |

构建失败时返回具体错误（stdout/stderr）。

### 3. 预览支持动态网站（方案 B）
- **静态网站**：`python -m http.server` serving `.output/public` 或 `dist/`
- **动态网站**：`npm run build` 后，用 `node .output/server/index.mjs`（或 `.next/standalone/server.js`）启动生产服务器
- **端口**：复用现有 3100-3999 自动分配池
- **停止**：`proc.kill()` + 清理子进程（`pkill -P {pid}`）

### 4. 按钮重构
- **顶部通用栏**（Stage 7 专属）：
  - 隐藏"保存、确认、下一步"
  - 显示：推送仓库（禁用）、Vercel 部署（禁用）、项目下载（构建完成后激活）
- **右侧面板**：
  - 保留：生成代码、构建项目、启动预览、停止预览、打开预览
  - 隐藏"部署目标"整栏（Phase 3 再开放）

### 5. 项目下载
- **后端**：新增 `POST /api/v1/projects/{id}/stages/7/download`
- **内容**：zip 打包 `workspace/project-{id}/`（源码 + README.md + dist/build 产物，**不包含 node_modules**）
- **AI Prompt 要求**：生成代码时让 AI 写 `README.md`（含 `npm install && npm start` 说明）

## 变更文件清单

### 后端
| 文件 | 变更 |
|------|------|
| `stages_generate_async.py` | 生成前调用 `stop_preview(project_id)` |
| `builder.py` | 根据技术栈选择构建命令；区分 install/build 阶段错误 |
| `preview.py` | 支持动态预览（`node server/index.mjs`）；改进 stop 清理子进程 |
| `stages.py` | 新增 `/7/download` 接口；zip 打包 |

### 前端
| 文件 | 变更 |
|------|------|
| `editor.vue` | Stage 7 顶部按钮替换；右侧面板保留原按钮；新增下载按钮 |

### 文档
| 文件 | 变更 |
|------|------|
| `progress.md` | 更新 Stage 7 完成状态 |
| `pitfalls.md` | 记录动态预览进程管理陷阱 |

## 实施顺序
1. 后端：stages_generate_async.py（关闭旧预览）
2. 后端：builder.py（多技术栈构建）
3. 后端：preview.py（动态预览）
4. 后端：stages.py（下载接口）
5. 前端：editor.vue（按钮重构）
6. 文档更新
7. 测试验证
