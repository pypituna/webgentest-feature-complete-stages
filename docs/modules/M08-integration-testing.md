# M08 - 功能集成测试 (Integration Testing)

> **文档编号**: M08  
> **关联阶段**: Phase 4  
> **创建时间**: 2026-04-14  
> **最后更新**: 2026-04-14  

---

## 1. 目标

在完成 Stage 1-7 的逐层开发后，通过系统性的集成测试验证从需求分析到部署预览的全链路可用性，并在边界场景中发现、定位、修复潜在缺陷。

---

## 2. 测试策略

### 2.1 测试范围

- **全链路 API 测试**：从新建项目到 Stage 7 预览服务器的完整流程
- **前端 UI 走查**：各阶段数据回显、状态切换、按钮响应
- **边界 Case 测试**：单页面、空项目、特殊字符
- **安全性测试**：用户输入是否会破坏生成的 Vue 模板

### 2.2 测试工具

- `curl` + `python -m json.tool` 用于后端 API 验证
- `浏览器自动化` 用于前端页面走查
- `脚本注入测试数据` 用于快速构造边界场景

---

## 3. 测试执行记录

### 3.1 E2E 全链路测试

**测试项目**: `f5f6a73f-59ea-4d67-a085-3ed023303f85`  
**测试时间**: 2026-04-14

#### 测试步骤
1. `POST /projects` 新建项目
2. `POST /stages/1/chat` 发起需求对话
3. `POST /stages/1/analyze` 生成结构化需求
4. `POST /stages/2/recommend` 获取技术栈方案
5. `POST /stages/2/confirm` 确认方案
6. `POST /stages/3/generate` 生成页面结构
7. `POST /stages/4/generate` 生成组件配置
8. `POST /stages/5/generate` 生成样式配置
9. `POST /stages/6/generate` 生成交互配置
10. `POST /stages/7/generate` 生成 Nuxt 3 代码
11. `POST /stages/7/build` 本地构建
12. `POST /stages/7/preview` 启动预览服务
13. `POST /stages/7/stop-preview` 停止预览服务
14. `POST /stages/7/save` 保存并完成 Stage 7

#### 测试结果
所有阶段 **通过** ✓

#### 前端走查结果
- Stage 1~6 数据回显正确，组件状态、样式编辑、交互配置均可视化管理
- Stage 7 状态面板（已生成/已构建/运行中）切换正常
- 预览页面 `http://127.0.0.1:3101` 内容渲染正确

---

### 3.2 边界 Case 测试

#### Case 1: 单页面项目
- **场景**：仅 1 个首页，1 个 Section（1 个 heading 组件）
- **结果**：generate 和 build 均通过 ✓
- **说明**：系统对简单项目具备很好的兼容性

#### Case 2: 空项目（无页面结构）
- **场景**：`pages: []`
- **结果**：`POST /stages/7/generate` 返回 `400`，提示 `No page structure available from Stage 3/4`
- **说明**：**合理拦截**，等待前端补充更友好的空态引导

#### Case 3: 特殊字符项目
- **场景**：项目名/组件名/文本内容含 `< > & " ' \n \t \ud83c\udf89` 等特殊字符
- **首次结果**：构建失败，报 `Element is missing end tag`
- **根因**：用户输入的 `<div>` 直接注入 Vue 模板，破坏了 HTML 结构
- **修复后**：通过 `html.escape()` 对所有用户文本进行转义，generate + build 全部通过 ✓
- **安全意义**：避免了模板注入风险

---

## 4. 测试过程中发现并修复的 Bug

### Bug 1: avatar 组件重复 class 属性
- **发现时机**：E2E 测试首次 build 时
- **表现**：`RollupError: Duplicate attribute` 于 `pages/index.vue`
- **根因**：`codegen.py` 中 `avatar` 组件在 `common_attrs` 已含 `class` 的情况下，又硬编码了一个 `class="rounded-full ..."`
- **修复**：将 `rounded-full` 合并到 `common_attrs` 的 class 字符串中
- **提交**：`d03df43`

### Bug 2: 用户输入未转义导致模板破坏/注入
- **发现时机**：特殊字符边界 case
- **表现**：`<div>` 等标签直接渲入 Vue 模板，导致 `Element is missing end tag`
- **根因**：`render_component()` 对用户输入文本（组件名、文本内容、placeholder、alt 等）未做 HTML 转义
- **修复**：在 `codegen.py` 中引入 `html`，对所有用户可编辑文本统一应用 `html.escape()`
- **提交**：`c43e64e`

---

## 5. 待续测试项

- [ ] 前端手动走查（多标签切换、状态回显、空态引导）
- [ ] 浏览器兼容性测试（Chrome / Firefox / Edge / Safari）
- [ ] 多项目并发构建/预览测试
- [ ] 性能测试（大型页面结构的生成速度和构建时间）
- [ ] Vercel 云端部署测试（Phase 4+ 扩展）

---

## 6. 关键决策

| 决策 | 内容 | 理由 |
|--------|------|------|
| 边界防御 | 对空页面结构直接拒绝生成 | 避免生成无意义的空 Nuxt 项目 |
| 安全转义 | 使用 `html.escape()` 处理所有用户输入 | 保护生成的 Vue 模板结构完整，防止注入 |
| 测试流程 | API + 前端 + 边界 Case 三层覆盖 | 最大化缺陷发现率，尤其是安全性问题 |
