<template>
  <div class="h-screen flex flex-col bg-gray-100">
    <!-- 编辑器顶部栏 -->
    <div class="bg-white border-b border-gray-200 px-4 py-3">
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-4">
          <NuxtLink to="/projects" class="text-gray-500 hover:text-gray-700">
            <svg class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 19l-7-7m0 0l7-7m-7 7h18" />
            </svg>
          </NuxtLink>
          <div>
            <h1 class="text-lg font-semibold text-gray-900">{{ projectName }}</h1>
            <p class="text-sm text-gray-500">{{ currentStage }}</p>
          </div>
        </div>
        <div class="flex items-center gap-3">
          <!-- 用户信息 -->
          <div v-if="currentUser" class="flex items-center gap-2 mr-2">
            <div class="w-8 h-8 rounded-full bg-indigo-500 flex items-center justify-center text-white text-sm font-medium">
              {{ currentUser.username?.charAt(0).toUpperCase() || 'U' }}
            </div>
            <span class="text-sm text-gray-700">{{ currentUser.username }}</span>
            <el-button text size="small" class="text-gray-400 hover:text-red-500" @click="handleLogout">
              退出
            </el-button>
          </div>
          <!-- 阶段帮助按钮 -->
          <el-popover
            placement="bottom-end"
            :width="320"
            trigger="click"
          >
            <template #reference>
              <el-button text size="small" class="text-gray-400 hover:text-primary-500">
                <svg class="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                本阶段帮助
              </el-button>
            </template>
            <div class="text-sm text-gray-700">
              <p class="font-medium text-gray-900 mb-2">Stage {{ currentStageIndex + 1 }}: {{ currentStage }}</p>
              <p class="text-xs text-gray-500 leading-relaxed">{{ stageHelpTexts[currentStageIndex] || '暂无说明' }}</p>
              <div class="mt-3 pt-3 border-t border-gray-100">
                <p class="text-xs text-gray-400">💡 提示：左侧导航栏也可以查看每个阶段的帮助</p>
              </div>
            </div>
          </el-popover>
          <template v-if="currentStageIndex === 6">
            <el-button :disabled="!stage7Status.built" size="small" @click="showPushPanel = !showPushPanel">推送仓库</el-button>
            <el-button :disabled="!stage7Status.built" size="small" @click="showCloudPanel = !showCloudPanel">云端部署</el-button>
            <el-button 
              :disabled="!stage7Status.built" 
              size="small" 
              @click="downloadProject"
            >
              项目下载
            </el-button>
          </template>
          <template v-else>
            <el-button type="default" size="small" @click="handleStageSave" :loading="isSaving">
              保存
            </el-button>
            <el-button type="primary" size="small" @click="handleStageConfirm" :disabled="!canConfirmStage">
              确认
            </el-button>
            <el-button type="success" size="small" @click="handleStageNext" :disabled="!isStageConfirmed">
              下一步
            </el-button>
          </template>
        </div>
      </div>
    </div>

    <!-- 主体区域 -->
    <div class="flex-1 flex overflow-hidden">
      <!-- 左侧：阶段导航 -->
      <div class="w-64 bg-white border-r border-gray-200 overflow-y-auto">
        <div class="p-4">
          <h2 class="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-4">
            项目阶段
          </h2>
          <nav class="space-y-2">
            <div
              v-for="(stage, index) in stages"
              :key="stage.id"
            >
              <button
                :class="[
                  'w-full flex items-center px-3 py-2 text-sm font-medium rounded-md transition-colors',
                  currentStageIndex === index
                    ? 'bg-primary-50 text-primary-700'
                    : 'text-gray-600 hover:bg-gray-50'
                ]"
                @click="currentStageIndex = index"
              >
                <span :class="[
                  'flex-shrink-0 w-6 h-6 flex items-center justify-center rounded-full text-xs mr-3',
                  stage.status === 'completed'
                    ? 'bg-green-100 text-green-600'
                    : stage.status === 'current'
                    ? 'bg-primary-100 text-primary-600'
                    : 'bg-gray-100 text-gray-400'
                ]">
                  {{ stage.status === 'completed' ? '✓' : index + 1 }}
                </span>
                <span class="flex-1 text-left">
                  {{ stage.name }}
                  <span class="block text-[10px] font-normal text-gray-400 mt-0.5">{{ stage.desc }}</span>
                </span>
                <!-- Help icon -->
                <span
                  class="ml-1 flex-shrink-0 w-4 h-4 flex items-center justify-center rounded-full text-[10px] text-gray-400 hover:text-primary-500 hover:bg-primary-50 cursor-help"
                  @click.stop="toggleStageHelp(index)"
                  :title="stageHelpTexts[index]"
                >
                  ?
                </span>
              </button>
              <!-- Help tooltip -->
              <div v-if="showStageHelp === index" class="mx-3 mt-1 mb-2 bg-blue-50 border border-blue-200 rounded-lg p-2 text-xs text-blue-800 leading-relaxed">
                {{ stageHelpTexts[index] }}
              </div>
            </div>
          </nav>
        </div>
      </div>

      <!-- 中间：工作区 -->
      <div class="flex-1 flex flex-col min-w-0 bg-gray-50 overflow-hidden">
        <!-- Stage 1: 需求分析 -->
        <template v-if="currentStageIndex === 0">
          <!-- 分栏布局：左侧对话区，右侧输出区 -->
          <div class="flex-1 flex overflow-hidden min-h-0">
            <!-- 左侧：多轮对话区 (限制最大高度) -->
            <div class="flex-[1.5] flex flex-col min-w-0 min-h-0 max-h-[580px] bg-white border-r border-gray-200">
              <div class="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
                <h3 class="text-sm font-medium text-gray-900">需求讨论</h3>
                <span class="text-xs text-gray-500">与 AI 多轮对话，逐步明确需求</span>
              </div>

              <!-- 对话消息列表 (滚动区域) -->
              <div ref="chatScrollRef" class="flex-1 overflow-y-auto p-4 space-y-4 min-h-0">
                <!-- 空状态提示 -->
                <div v-if="chatHistory.length === 0" class="flex flex-col items-center justify-center h-full text-gray-400">
                  <el-icon class="text-5xl mb-4"><chat-line-round /></el-icon>
                  <p class="text-base font-medium text-gray-500">向 AI 描述你的需求，开始协作</p>
                </div>

                <!-- 消息气泡 -->
                <div
                  v-for="(msg, idx) in chatHistory"
                  :key="idx"
                  :class="[
                    'flex',
                    msg.role === 'user' ? 'justify-end' : 'justify-start'
                  ]"
                >
                  <div
                    :class="[
                      'max-w-[80%] px-4 py-2 rounded-lg text-sm',
                      msg.role === 'user'
                        ? 'bg-primary-600 text-white rounded-br-none'
                        : 'bg-gray-100 text-gray-800 rounded-bl-none'
                    ]"
                  >
                    <div class="markdown-content" v-html="renderMarkdown(msg.content)"></div>
                  </div>
                </div>

                <!-- 加载状态 -->
                <div v-if="chatLoading" class="flex justify-start">
                  <div class="bg-gray-100 px-4 py-2 rounded-lg rounded-bl-none">
                    <el-icon class="is-loading"><loading /></el-icon>
                  </div>
                </div>
              </div>

              <!-- 输入区 (永远固定在底部) -->
              <div class="px-4 py-3 bg-gray-50 flex-shrink-0 border-t border-gray-200">
                <!-- 图片预览 -->
                <div v-if="chatImageBase64" class="mb-2 flex items-center gap-2">
                  <img :src="chatImageBase64" class="h-12 w-12 object-cover rounded border" />
                  <el-button text size="small" @click="chatImageBase64 = null">移除图片</el-button>
                </div>

                <div class="w-full bg-white rounded-xl shadow-lg border border-gray-200 p-2">
                  <el-input
                    v-model="chatInput"
                    type="textarea"
                    :rows="2"
                    :placeholder="chatHistory.length === 0 ? '例如：我想做一个上海大学通信学院的官网，展示学院信息和科研成果...' : '继续描述你的需求，AI 会帮你逐步理清...'"
                    class="flex-1"
                    @keydown.enter.prevent="sendChatMessage"
                  />
                  <div class="flex justify-between items-center mt-2 px-2 pb-1">
                    <div class="flex gap-2">
                      <el-upload
                        :show-file-list="false"
                        :auto-upload="false"
                        :on-change="handleChatImageChange"
                        accept="image/*"
                        class="flex-shrink-0"
                      >
                        <el-button :icon="Picture" text size="small" class="text-gray-400">
                          <span class="text-xs ml-1">图片</span>
                        </el-button>
                      </el-upload>
                    </div>
                    <el-button
                      type="primary"
                      :icon="Promotion"
                      :loading="chatLoading"
                      size="small"
                      @click="sendChatMessage"
                    >
                      发送
                    </el-button>
                  </div>
                </div>
              </div>
            </div>

            <!-- 右侧：业务信息 + 分析结果 -->
            <div class="w-[360px] bg-gray-50 flex flex-col min-h-0 overflow-hidden">
              <!-- 业务信息（始终可见，用户预填） -->
              <div class="px-4 py-3 border-b border-gray-200 bg-white">
                <h3 class="text-sm font-medium text-gray-900 mb-3">业务信息</h3>
                <div class="space-y-2">
                  <el-input v-model="businessInfo.site_name" size="small" placeholder="网站/品牌/组织名称" />
                  <el-input v-model="businessInfo.author_name" size="small" placeholder="作者/负责人/品牌名" />
                  <el-input v-model="businessInfo.slogan" size="small" placeholder="标语 / 一句话介绍" />
                  <el-input v-model="businessInfo.contact_email" size="small" placeholder="联系邮箱" />
                  <el-input v-model="businessInfo.contact_wechat" size="small" placeholder="微信号" />
                  <el-input v-model="businessInfo.bio" type="textarea" :rows="2" size="small" placeholder="简介 / 关于我文案" />
                </div>
              </div>

              <!-- 分析结果 -->
              <div class="px-4 py-3 border-b border-gray-200 flex items-center justify-between bg-white">
                <h3 class="text-sm font-medium text-gray-900">分析结果</h3>
                <el-button
                  type="primary"
                  size="small"
                  :loading="analyzing"
                  :disabled="chatHistory.length === 0"
                  @click="runAnalyze"
                >
                  <el-icon class="mr-1"><magic-stick /></el-icon>
                  生成分析
                </el-button>
              </div>

              <div class="flex-1 overflow-y-auto p-4">
                <!-- 空状态 -->
                <div v-if="!hasAnalysisResult" class="flex flex-col items-center justify-center h-full text-gray-400">
                  <el-icon class="text-4xl mb-3"><document /></el-icon>
                  <p class="text-sm text-center">对话完成后，点击"生成分析"获取结构化需求</p>
                </div>

                <!-- 结果展示 -->
                <div v-else class="space-y-4">
                  <!-- 项目类型 -->
                  <div class="bg-white rounded-lg p-4 border border-gray-200">
                    <h4 class="text-xs font-semibold text-gray-500 uppercase mb-2">项目类型</h4>
                    <p class="text-sm font-medium text-gray-900">{{ analysisResult.project_type || '-' }}</p>
                  </div>

                  <!-- 页面列表 -->
                  <div class="bg-white rounded-lg p-4 border border-gray-200">
                    <h4 class="text-xs font-semibold text-gray-500 uppercase mb-2">页面结构</h4>
                    <div v-if="analysisResult.pages?.length" class="space-y-2">
                      <div
                        v-for="page in analysisResult.pages"
                        :key="page.id"
                        class="flex items-center justify-between text-sm"
                      >
                        <span class="text-gray-900">{{ page.name }}</span>
                        <el-tag size="small" type="info">{{ page.type }}</el-tag>
                      </div>
                    </div>
                    <p v-else class="text-sm text-gray-400">暂无页面</p>
                  </div>

                  <!-- 功能列表 -->
                  <div class="bg-white rounded-lg p-4 border border-gray-200">
                    <h4 class="text-xs font-semibold text-gray-500 uppercase mb-2">功能需求</h4>
                    <div v-if="analysisResult.features?.length" class="space-y-2">
                      <div
                        v-for="feat in analysisResult.features"
                        :key="feat.id"
                        class="flex items-center justify-between text-sm"
                      >
                        <span class="text-gray-900">{{ feat.name }}</span>
                        <el-tag
                          size="small"
                          :type="feat.priority === 'high' ? 'danger' : feat.priority === 'medium' ? 'warning' : 'info'"
                        >
                          {{ feat.priority }}
                        </el-tag>
                      </div>
                    </div>
                    <p v-else class="text-sm text-gray-400">暂无功能</p>
                  </div>

                  <!-- 风格指南 -->
                  <div class="bg-white rounded-lg p-4 border border-gray-200">
                    <h4 class="text-xs font-semibold text-gray-500 uppercase mb-2">风格指南</h4>
                    <div class="grid grid-cols-2 gap-3 text-sm">
                      <div>
                        <span class="text-gray-500">主题:</span>
                        <span class="text-gray-900 ml-1">{{ analysisResult.style_guide?.theme || '-' }}</span>
                      </div>
                      <div>
                        <span class="text-gray-500">主色:</span>
                        <span class="text-gray-900 ml-1">{{ analysisResult.style_guide?.primary_color || '-' }}</span>
                      </div>
                      <div>
                        <span class="text-gray-500">字体:</span>
                        <span class="text-gray-900 ml-1">{{ analysisResult.style_guide?.typography || '-' }}</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <!-- 底部操作已移至右上角按钮组 -->
            </div>
          </div>
        </template>

        <!-- Stage 2: 技术栈选型 -->
        <template v-else-if="currentStageIndex === 1">
          <div class="flex-1 flex overflow-hidden">
            <!-- 左侧：AI 聊天 -->
            <div class="w-80 bg-white border-r border-gray-200 flex flex-col min-h-0 max-h-[600px]">
              <div class="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
                <h3 class="text-sm font-medium text-gray-900">AI 协助</h3>
                <span class="text-xs text-gray-400">技术栈讨论</span>
              </div>
              <div class="flex-1 overflow-y-auto p-3 space-y-3 min-h-0">
                <div
                  v-for="(msg, idx) in stage2Messages"
                  :key="idx"
                  :class="msg.role === 'user' ? 'flex justify-end' : 'flex justify-start'"
                >
                  <div
                    :class="[
                      'max-w-[90%] rounded-lg px-3 py-2 text-sm',
                      msg.role === 'user' ? 'bg-primary-50 text-gray-900' : 'bg-gray-100 text-gray-800'
                    ]"
                  >
                    <div class="markdown-content" v-html="renderMarkdown(msg.content)"></div>
                  </div>
                </div>
              </div>

              <!-- 输入区 (固定在底部) -->
              <div class="px-3 py-3 bg-gray-50 flex-shrink-0 border-t border-gray-200">
                <div class="w-full bg-white rounded-xl shadow-sm border border-gray-200 p-2">
                  <el-input
                    v-model="stage2ChatInput"
                    type="textarea"
                    :rows="2"
                    placeholder="与 AI 讨论技术偏好..."
                    class="flex-1"
                    :disabled="stage2ChatLoading"
                    @keydown.enter.prevent="sendStage2Chat"
                  />
                  <div class="flex justify-end mt-2 px-1 pb-1">
                    <el-button
                      type="primary"
                      size="small"
                      :loading="stage2ChatLoading"
                      @click="sendStage2Chat"
                    >
                      发送
                    </el-button>
                  </div>
                </div>
              </div>
            </div>

            <!-- 右侧：方案推荐 -->
            <div class="flex-1 flex flex-col min-h-0 max-h-[600px] bg-gray-50">
              <!-- 标题区 -->
              <div class="px-4 py-3 border-b border-gray-200 flex-shrink-0 flex items-center justify-between">
                <div>
                  <h3 class="text-base font-semibold text-gray-900">技术栈选型</h3>
                  <p class="text-xs text-gray-500 mt-0.5">基于 Stage 1 的需求分析，AI 将推荐适合的技术方案</p>
                </div>
                <el-button
                  v-if="stage2Options.length > 0"
                  type="primary"
                  size="small"
                  :loading="stage2Loading"
                  @click="generateStage2Recommend"
                >
                  <el-icon class="mr-1"><magic-stick /></el-icon>
                  AI 重新生成推荐
                </el-button>
              </div>

              <!-- 内容区 -->
              <div class="flex-1 flex flex-col min-h-0 p-4">
                <!-- 生成推荐按钮 -->
                <div v-if="stage2Options.length === 0" class="bg-white rounded-xl border border-gray-200 p-12 text-center">
                  <el-icon class="text-5xl text-primary-500 mb-4"><cpu /></el-icon>
                  <h4 class="text-base font-medium text-gray-900 mb-2">还没有生成技术栈推荐</h4>
                  <p class="text-sm text-gray-500 mb-6">点击下方按钮，AI 将根据需求分析结果生成 2-3 个差异化技术方案</p>
                  <el-button
                    type="primary"
                    size="large"
                    :loading="stage2Loading"
                    @click="generateStage2Recommend"
                  >
                    <el-icon class="mr-1"><magic-stick /></el-icon>
                    生成技术栈推荐
                  </el-button>
                </div>

                <!-- 选项卡片列表 -->
                <div v-else class="grid grid-cols-1 lg:grid-cols-3 gap-6 items-stretch h-full overflow-y-auto">
                  <div
                    v-for="opt in stage2Options"
                    :key="opt.id"
                    :class="[
                      'bg-white rounded-xl border p-3 flex flex-col transition-shadow',
                      stage2SelectedId === opt.id
                        ? 'border-primary-500 ring-1 ring-primary-500 shadow-md'
                        : 'border-gray-200 hover:shadow-sm'
                    ]"
                  >
                    <!-- 方案标题 -->
                    <div class="flex items-center justify-between mb-1.5">
                      <h4 class="text-base font-semibold text-gray-900">{{ opt.name }}</h4>
                      <el-tag v-if="stage2SelectedId === opt.id" type="success" size="small">已选择</el-tag>
                    </div>

                    <!-- 架构标签 -->
                    <div class="mb-2">
                      <el-tag type="primary" size="small" effect="dark" class="mr-2">{{ opt.architecture }}</el-tag>
                      <el-tag v-if="opt.deployment" type="info" size="small">{{ opt.deployment }}</el-tag>
                      <!-- 本地预览提示 -->
                      <el-tag v-if="opt.local_preview === true" type="success" size="small" class="mr-2">
                        <el-icon class="mr-0.5"><check /></el-icon>本地可预览
                      </el-tag>
                      <el-tag v-else-if="opt.local_preview === false" type="warning" size="small" class="mr-2">
                        <el-icon class="mr-0.5"><warning /></el-icon>需第三方服务
                      </el-tag>
                    </div>

                    <!-- 预览说明 -->
                    <div v-if="opt.preview_note" class="mb-2 p-2 rounded-lg" :class="opt.local_preview ? 'bg-green-50 text-green-700' : 'bg-yellow-50 text-yellow-700'">
                      <p class="text-xs font-medium">{{ opt.preview_note }}</p>
                    </div>

                    <!-- 技术栈明细 -->
                    <div class="space-y-1 text-sm mb-2">
                      <div class="flex justify-between py-1 border-b border-gray-100">
                        <span class="text-gray-500">前端框架</span>
                        <span class="font-medium text-gray-900">{{ opt.frontend_framework }}</span>
                      </div>
                      <div class="flex justify-between py-1 border-b border-gray-100">
                        <span class="text-gray-500">后端框架</span>
                        <span class="font-medium text-gray-900">{{ opt.backend_framework || '-' }}</span>
                      </div>
                      <div class="flex justify-between py-1 border-b border-gray-100">
                        <span class="text-gray-500">数据库</span>
                        <span class="font-medium text-gray-900">{{ opt.database || '-' }}</span>
                      </div>
                      <div class="flex justify-between py-1 border-b border-gray-100">
                        <span class="text-gray-500">UI 库</span>
                        <span class="font-medium text-gray-900">{{ opt.ui_library }}</span>
                      </div>
                    </div>

                    <!-- 推荐理由 -->
                    <div class="bg-gray-50 rounded-lg p-2 mb-2">
                      <p class="text-xs text-gray-600 leading-relaxed">{{ opt.reasoning }}</p>
                    </div>

                    <!-- 优缺点 -->
                    <div class="space-y-2 mb-2 text-xs">
                      <div>
                        <span class="text-green-600 font-medium">优点:</span>
                        <ul class="mt-1 space-y-0.5 text-gray-600 list-disc list-inside">
                          <li v-for="(p, i) in opt.pros" :key="`pro-${i}`">{{ p }}</li>
                        </ul>
                      </div>
                      <div>
                        <span class="text-orange-600 font-medium">缺点:</span>
                        <ul class="mt-1 space-y-0.5 text-gray-600 list-disc list-inside">
                          <li v-for="(c, i) in opt.cons" :key="`con-${i}`">{{ c }}</li>
                        </ul>
                      </div>
                    </div>

                    <!-- 选择按钮 -->
                    <el-button
                      :type="stage2SelectedId === opt.id ? 'success' : 'primary'"
                      class="w-full mt-auto"
                      :disabled="stage2SelectedId === opt.id"
                      @click="selectStage2Option(opt.id)"
                    >
                      {{ stage2SelectedId === opt.id ? '已选择' : '选择此方案' }}
                    </el-button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </template>

        <!-- Stage 3: 页面结构设计 -->
        <template v-else-if="currentStageIndex === 2">
          <div class="flex-1 flex overflow-hidden">
            <!-- 左侧：AI 聊天 -->
            <div class="w-80 bg-white border-r border-gray-200 flex flex-col min-h-0 max-h-[600px]">
              <div class="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
                <h3 class="text-sm font-medium text-gray-900">AI 协助</h3>
                <span class="text-xs text-gray-400">自然语言提需求</span>
              </div>
              <div class="flex-1 overflow-y-auto p-3 space-y-3 min-h-0">
                <div
                  v-for="(msg, idx) in stage3Messages"
                  :key="idx"
                  :class="msg.role === 'user' ? 'flex justify-end' : 'flex justify-start'"
                >
                  <div
                    :class="[
                      'max-w-[90%] rounded-lg px-3 py-2 text-sm',
                      msg.role === 'user' ? 'bg-primary-50 text-gray-900' : 'bg-gray-100 text-gray-800'
                    ]"
                  >
                    <div class="markdown-content" v-html="renderMarkdown(msg.content)"></div>
                  </div>
                </div>
              </div>
              <div class="px-3 py-3 bg-gray-50 flex-shrink-0 border-t border-gray-200">
                <div class="w-full bg-white rounded-xl shadow-sm border border-gray-200 p-2">
                  <el-input
                    v-model="stage3ChatInput"
                    type="textarea"
                    :rows="2"
                    placeholder="描述页面需求..."
                    class="flex-1"
                    :disabled="stage3ChatLoading"
                    @keydown.enter.prevent="sendStage3Chat"
                  />
                  <div class="flex justify-end mt-2 px-1 pb-1">
                    <el-button
                      type="primary"
                      size="small"
                      :loading="stage3ChatLoading"
                      @click="sendStage3Chat"
                    >
                      发送
                    </el-button>
                  </div>
                </div>
              </div>
            </div>

            <!-- 中间：页面编辑器 -->
            <div class="w-64 bg-white border-r border-gray-200 flex flex-col min-h-0 max-h-[590px]">
              <div class="px-4 py-3 border-b border-gray-200">
                <h3 class="text-sm font-medium text-gray-900">页面列表</h3>
              </div>
              <div class="flex-1 overflow-y-auto p-2 space-y-1 min-h-0">
                <button
                  v-for="page in stage3Data.pages"
                  :key="page.id"
                  :class="[
                    'w-full text-left px-3 py-2 rounded-md text-sm transition-colors',
                    currentPageId === page.id
                      ? 'bg-primary-50 text-primary-700 font-medium'
                      : 'text-gray-700 hover:bg-gray-100'
                  ]"
                  @click="currentPageId = page.id"
                >
                  {{ page.name }}
                  <span class="text-xs text-gray-400 ml-1">{{ page.route }}</span>
                </button>
                <div v-if="!stage3Data.pages.length" class="text-center text-gray-400 py-4 text-sm">
                  暂无页面，请先生成或选择方案
                </div>
              </div>
              <div class="px-3 py-3 bg-gray-50 flex-shrink-0 border-t border-gray-200">
                <el-button type="primary" size="small" class="w-full" @click="addPage">
                  <el-icon class="mr-1"><plus /></el-icon>
                  添加页面
                </el-button>
              </div>
            </div>

            <!-- 右侧：编辑区 + 方案选择 -->
            <div class="flex-1 flex flex-col min-w-0 bg-gray-50 overflow-hidden min-h-0 max-h-[600px]">
              <div class="flex-1 overflow-y-auto p-6">
                <!-- 方案选择卡片 -->
                <!-- 空状态引导 -->
                <div v-if="!stage3Options.length" class="bg-white rounded-xl border border-gray-200 p-6 mb-6">
                  <div class="flex items-start gap-3">
                    <div class="flex-shrink-0 w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center text-blue-600 font-bold text-sm">3</div>
                    <div>
                      <h4 class="text-sm font-semibold text-gray-900 mb-1">如何设计页面结构？</h4>
                      <p class="text-xs text-gray-500 leading-relaxed mb-3">AI 将根据 Stage 1 和 Stage 2 的结果，自动生成 2-3 个页面结构方案。你也可以先在左侧与 AI 讨论需求，然后点击下方按钮生成。</p>
                      <div class="flex gap-2">
                        <el-button type="primary" size="small" :loading="stage3Loading" @click="generateStage3">
                          <el-icon class="mr-1"><magic-stick /></el-icon> AI 生成页面结构
                        </el-button>
                      </div>
                    </div>
                  </div>
                </div>

                <div v-if="stage3Options.length" class="mb-6">
                  <div class="flex items-center justify-between mb-3">
                    <h3 class="text-sm font-semibold text-gray-900">选择 AI 方案</h3>
                    <el-button type="primary" size="small" :loading="stage3Loading" @click="generateStage3">
                      <el-icon class="mr-1"><magic-stick /></el-icon>
                      AI 重新生成方案
                    </el-button>
                  </div>
                  <div class="grid grid-cols-1 xl:grid-cols-2 gap-4">
                    <div
                      v-for="opt in stage3Options"
                      :key="opt.id"
                      :class="[
                        'rounded-xl border p-4 transition-shadow bg-white',
                        stage3SelectedOptionId === opt.id
                          ? 'border-primary-500 ring-1 ring-primary-500'
                          : 'border-gray-200 hover:shadow-sm'
                      ]"
                    >
                      <div class="flex items-center justify-between mb-1">
                        <h4 class="font-medium text-gray-900 cursor-pointer" @click="selectStage3Option(opt.id)">{{ opt.name }}</h4>
                        <el-tag v-if="stage3SelectedOptionId === opt.id" type="primary" size="small">已选择</el-tag>
                      </div>
                      <p class="text-xs text-gray-500 mb-2">{{ opt.description }}</p>
                      <div class="text-xs text-gray-400 mb-3">
                        共 {{ opt.pages?.length || 0 }} 个页面 / {{ opt.layouts?.length || 0 }} 种布局
                      </div>
                      <div class="flex gap-2">
                        <el-button type="info" size="small" @click="previewStageOption(3, opt.id)">
                          <el-icon class="mr-1"><view /></el-icon>
                          预览
                        </el-button>
                        <el-button type="primary" size="small" :disabled="stage3SelectedOptionId === opt.id" @click="selectStage3Option(opt.id)">
                          {{ stage3SelectedOptionId === opt.id ? '已选择' : '选择此方案' }}
                        </el-button>
                      </div>
                    </div>
                  </div>

                  <!-- 预览 iframe -->
                  <div v-if="stagePreviewUrl" class="mt-6 bg-white rounded-xl border border-gray-200 p-4">
                    <div class="flex items-center justify-between mb-3">
                      <h4 class="text-sm font-semibold text-gray-900">方案预览</h4>
                      <div class="flex gap-2">
                        <el-button type="primary" size="small" tag="a" :href="stagePreviewUrl" target="_blank">新窗口打开</el-button>
                        <el-button type="danger" size="small" plain @click="stagePreviewUrl = null">关闭预览</el-button>
                      </div>
                    </div>
                    <iframe :src="stagePreviewUrl" class="w-full h-[500px] rounded-lg border border-gray-200" sandbox="allow-scripts allow-same-origin"></iframe>
                  </div>
                </div>

                <div v-if="!currentPage" class="text-center text-gray-400 mt-10">
                  <el-icon class="text-4xl mb-3"><document /></el-icon>
                  <p>请在左侧选择或添加一个页面</p>
                </div>

                <div v-else class="max-w-3xl mx-auto space-y-6">
                  <div class="flex items-center justify-between">
                    <h3 class="text-lg font-semibold text-gray-900">编辑页面：{{ currentPage.name }}</h3>
                    <el-button type="danger" size="small" plain @click="removePage(currentPage.id)">
                      删除页面
                    </el-button>
                  </div>

                  <div class="bg-white rounded-xl border border-gray-200 p-5 space-y-4">
                    <div class="grid grid-cols-2 gap-4">
                      <div>
                        <label class="block text-xs font-medium text-gray-500 mb-1">页面名称</label>
                        <el-input v-model="currentPage.name" placeholder="如：首页" />
                      </div>
                      <div>
                        <label class="block text-xs font-medium text-gray-500 mb-1">路由路径</label>
                        <el-input v-model="currentPage.route" placeholder="如：/" />
                      </div>
                    </div>
                    <div>
                      <label class="block text-xs font-medium text-gray-500 mb-1">布局</label>
                      <el-select v-model="currentPage.layout" class="w-full">
                        <el-option label="默认布局（含导航和底部）" value="default" />
                        <el-option label="空布局（无全局组件）" value="empty" />
                        <el-option label="侧边栏布局" value="sidebar" />
                      </el-select>
                    </div>
                  </div>

                  <div class="bg-white rounded-xl border border-gray-200 p-5">
                    <div class="flex items-center justify-between mb-4">
                      <h4 class="text-sm font-semibold text-gray-900">Section 列表</h4>
                      <el-button type="primary" size="small" @click="addSection(currentPage.id)">
                        <el-icon class="mr-1"><plus /></el-icon>
                        添加 Section
                      </el-button>
                    </div>
                    <div v-if="currentPage.sections.length === 0" class="text-center text-gray-400 py-8">
                      <p class="text-sm">暂无 Section，点击上方按钮添加</p>
                    </div>
                    <div v-else class="space-y-2">
                      <div
                        v-for="(section, idx) in sortedSections(currentPage.sections)"
                        :key="section.id"
                        class="flex items-center gap-3 bg-gray-50 rounded-lg px-3 py-2"
                      >
                        <span class="text-xs text-gray-400 w-6">{{ idx + 1 }}</span>
                        <el-input v-model="section.name" size="small" class="w-32" placeholder="名称" />
                        <el-input v-model="section.type" size="small" class="w-28" placeholder="类型" />
                        <div class="flex-1"></div>
                        <el-button text size="small" :disabled="idx === 0" @click="moveSection(currentPage.id, section.id, -1)">
                          <el-icon><arrow-up /></el-icon>
                        </el-button>
                        <el-button text size="small" :disabled="idx === currentPage.sections.length - 1" @click="moveSection(currentPage.id, section.id, 1)">
                          <el-icon><arrow-down /></el-icon>
                        </el-button>
                        <el-button text type="danger" size="small" @click="removeSection(currentPage.id, section.id)">
                          <el-icon><delete /></el-icon>
                        </el-button>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <!-- 底部操作栏 -->
            </div>
          </div>
        </template>

        <!-- Stage 4: 组件选择 -->
        <template v-else-if="currentStageIndex === 3">
          <div class="flex-1 flex overflow-hidden">
            <!-- 左侧：AI 聊天 -->
            <div class="w-80 bg-white border-r border-gray-200 flex flex-col min-h-0 max-h-[600px]">
              <div class="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
                <h3 class="text-sm font-medium text-gray-900">AI 协助</h3>
                <span class="text-xs text-gray-400">组件与布局讨论</span>
              </div>
              <div class="flex-1 overflow-y-auto p-3 space-y-3 min-h-0">
                <div
                  v-for="(msg, idx) in stage4Messages"
                  :key="idx"
                  :class="msg.role === 'user' ? 'flex justify-end' : 'flex justify-start'"
                >
                  <div
                    :class="[
                      'max-w-[90%] rounded-lg px-3 py-2 text-sm',
                      msg.role === 'user' ? 'bg-primary-50 text-gray-900' : 'bg-gray-100 text-gray-800'
                    ]"
                  >
                    <div class="markdown-content" v-html="renderMarkdown(msg.content)"></div>
                  </div>
                </div>
              </div>
              <div class="px-3 py-3 bg-gray-50 flex-shrink-0 border-t border-gray-200">
                <div class="w-full bg-white rounded-xl shadow-sm border border-gray-200 p-2">
                  <el-input
                    v-model="stage4ChatInput"
                    type="textarea"
                    :rows="2"
                    placeholder="讨论组件方案..."
                    class="flex-1"
                    :disabled="stage4ChatLoading"
                    @keydown.enter.prevent="sendStage4Chat"
                  />
                  <div class="flex justify-end mt-2 px-1 pb-1">
                    <el-button
                      type="primary"
                      size="small"
                      :loading="stage4ChatLoading"
                      @click="sendStage4Chat"
                    >
                      发送
                    </el-button>
                  </div>
                </div>
              </div>
            </div>

            <!-- 右侧：方案选择 + 编辑 -->
            <div class="flex-1 flex flex-col min-w-0 bg-gray-50 overflow-hidden max-h-[600px]">
              <div class="flex-1 overflow-y-auto p-6">
                <div class="max-w-5xl mx-auto space-y-6">
                  <!-- 标题区 -->
                  <div class="flex items-center justify-between">
                    <div>
                      <h3 class="text-lg font-semibold text-gray-900">组件选择与布局</h3>
                      <p class="text-sm text-gray-500 mt-1">基于 Stage 3 页面结构，AI 将推荐组件组合方案</p>
                    </div>
                    <el-button
                      v-if="stage4Components.length > 0"
                      type="primary"
                      :loading="stage4Loading"
                      @click="generateStage4"
                    >
                      <el-icon class="mr-1"><magic-stick /></el-icon>
                      AI 重新生成组件
                    </el-button>
                  </div>

                  <!-- 未生成组件时 -->
                  <div v-if="stage4Components.length === 0" class="bg-white rounded-xl border border-gray-200 p-6 mb-6">
                    <div class="flex items-start gap-3">
                      <div class="flex-shrink-0 w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center text-blue-600 font-bold text-sm">4</div>
                      <div>
                        <h4 class="text-sm font-semibold text-gray-900 mb-1">如何选择组件样式？</h4>
                        <p class="text-xs text-gray-500 leading-relaxed mb-3">AI 将为每个组件生成多种样式方案，你可以逐个预览并选择喜欢的样式。</p>
                        <el-button type="primary" size="small" :loading="stage4Loading" @click="generateStage4">
                          <el-icon class="mr-1"><magic-stick /></el-icon> AI 生成组件方案
                        </el-button>
                      </div>
                    </div>
                  </div>

                  <!-- 组件列表 -->
                  <div v-else class="space-y-4">
                    <!-- 组件卡片 -->
                    <div
                      v-for="comp in stage4Components"
                      :key="comp.name"
                      class="bg-white rounded-xl border border-gray-200 overflow-hidden"
                    >
                      <!-- 组件标题 -->
                      <div class="px-5 py-4 border-b border-gray-100 bg-gray-50 flex items-center justify-between">
                        <div class="flex items-center gap-3">
                          <span class="text-sm font-semibold text-gray-900">{{ comp.name }}</span>
                          <el-tag v-if="comp.selected_option_id" type="success" size="small">已选择</el-tag>
                          <el-tag v-else type="warning" size="small">未选择</el-tag>
                        </div>
                        <span class="text-xs text-gray-500">{{ comp.options?.length || 0 }} 种样式</span>
                      </div>
                      
                      <!-- 样式选项网格 -->
                      <div class="p-5">
                        <div class="grid grid-cols-2 lg:grid-cols-3 gap-4">
                          <div
                            v-for="opt in comp.options"
                            :key="opt.id"
                            :class="[
                              'border rounded-lg p-4 transition-all cursor-pointer',
                              comp.selected_option_id === opt.id
                                ? 'border-primary-500 bg-primary-50 ring-1 ring-primary-500'
                                : 'border-gray-200 hover:border-gray-300 hover:shadow-sm'
                            ]"
                            @click="selectComponentOption(comp.name, opt.id)"
                          >
                            <!-- 选项名称 -->
                            <div class="flex items-center justify-between mb-2">
                              <span class="text-sm font-medium text-gray-900">{{ opt.name }}</span>
                              <el-icon v-if="comp.selected_option_id === opt.id" class="text-primary-500"><check /></el-icon>
                            </div>
                            <!-- 选项描述 -->
                            <p class="text-xs text-gray-500 mb-3 line-clamp-2">{{ opt.description }}</p>
                            <!-- 预览按钮 -->
                            <el-button 
                              type="info" 
                              size="small" 
                              plain
                              @click.stop="previewComponentOption(comp.name, opt.id)"
                            >
                              <el-icon class="mr-1"><view /></el-icon> 预览
                            </el-button>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>

                  <!-- 已选择方案后的编辑器 -->
                  <div v-if="stage4SelectedOptionId && currentEditPage4" class="mt-6 space-y-4">
                    <h4 class="text-base font-semibold text-gray-900">
                      {{ currentEditPage4.name }} - 组件编辑
                      <el-select v-model="editPageId4" size="small" class="ml-2" @change="onEditPage4Change">
                        <el-option v-for="p in editPages4" :key="p.id" :label="p.name" :value="p.id" />
                      </el-select>
                    </h4>

                    <div
                      v-for="section in sortedSections4(currentEditPage4.sections)"
                      :key="section.id"
                      class="bg-white rounded-xl border border-gray-200 overflow-hidden"
                    >
                      <div class="px-5 py-4 border-b border-gray-200 bg-gray-50 flex items-center justify-between">
                        <div class="flex items-center gap-3">
                          <span class="text-xs font-medium text-gray-500 px-2 py-1 bg-white rounded border">#{{ section.order }}</span>
                          <span class="font-medium text-gray-900">{{ section.name }}</span>
                          <el-tag size="small" type="info">{{ section.type }}</el-tag>
                        </div>
                        <el-select v-model="section.layout_template" size="small" style="width: 160px">
                          <el-option v-for="lt in layoutTemplates" :key="lt.value" :label="lt.label" :value="lt.value" />
                        </el-select>
                      </div>

                      <div class="p-5">
                        <div v-if="!section.components || section.components.length === 0" class="text-center text-gray-400 py-6">
                          <p class="text-sm">暂无组件</p>
                        </div>
                        <div v-else class="space-y-3">
                          <div v-for="(comp, cidx) in section.components" :key="comp.id" class="flex items-start gap-3 bg-gray-50 rounded-lg px-3 py-3">
                            <span class="text-xs text-gray-400 w-5 mt-1.5">{{ cidx + 1 }}</span>
                            <div class="flex-1 grid grid-cols-12 gap-3">
                              <div class="col-span-3">
                                <el-input v-model="comp.name" size="small" placeholder="组件名称" />
                              </div>
                              <div class="col-span-3">
                                <el-select v-model="comp.type" size="small" class="w-full" placeholder="组件类型">
                                  <el-option v-for="ct in componentTypes" :key="ct.value" :label="ct.label" :value="ct.value" />
                                </el-select>
                              </div>
                              <div class="col-span-6">
                                <el-input v-model="comp.propsJson" size="small" placeholder='props JSON' />
                              </div>
                            </div>
                            <el-button text type="danger" size="small" class="mt-0.5" @click="removeComponent(section, cidx)">
                              <el-icon><delete /></el-icon>
                            </el-button>
                          </div>
                        </div>
                        <div class="mt-4">
                          <el-button type="primary" size="small" plain @click="addComponent(section)">
                            <el-icon class="mr-1"><plus /></el-icon> 添加组件
                          </el-button>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </template>

        <!-- Stage 5: 样式生成 -->
        <template v-else-if="currentStageIndex === 4">
          <div class="flex-1 flex overflow-hidden">
            <!-- 左侧：AI 聊天 -->
            <div class="w-80 bg-white border-r border-gray-200 flex flex-col min-h-0 max-h-[600px]">
              <div class="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
                <h3 class="text-sm font-medium text-gray-900">AI 协助</h3>
                <span class="text-xs text-gray-400">样式与配色讨论</span>
              </div>
              <div class="flex-1 overflow-y-auto p-3 space-y-3 min-h-0">
                <div v-for="(msg, idx) in stage5Messages" :key="idx" :class="msg.role === 'user' ? 'flex justify-end' : 'flex justify-start'">
                  <div :class="['max-w-[90%] rounded-lg px-3 py-2 text-sm', msg.role === 'user' ? 'bg-primary-50 text-gray-900' : 'bg-gray-100 text-gray-800']">
                    <div class="markdown-content" v-html="renderMarkdown(msg.content)"></div>
                  </div>
                </div>
              </div>
              <div class="px-3 py-3 bg-gray-50 flex-shrink-0 border-t border-gray-200">
                <div class="w-full bg-white rounded-xl shadow-sm border border-gray-200 p-2">
                  <el-input
                    v-model="stage5ChatInput"
                    type="textarea"
                    :rows="2"
                    placeholder="讨论样式方案..."
                    class="flex-1"
                    :disabled="stage5ChatLoading"
                    @keydown.enter.prevent="sendStage5Chat"
                  />
                  <div class="flex justify-end mt-2 px-1 pb-1">
                    <el-button
                      type="primary"
                      size="small"
                      :loading="stage5ChatLoading"
                      @click="sendStage5Chat"
                    >
                      发送
                    </el-button>
                  </div>
                </div>
              </div>
            </div>

            <!-- 右侧：方案选择 + 样式编辑 -->
            <div class="flex-1 flex flex-col min-w-0 bg-gray-50 overflow-hidden max-h-[600px]">
              <div class="flex-1 overflow-y-auto p-6">
                <div class="max-w-5xl mx-auto space-y-6">
                  <div class="flex items-center justify-between">
                    <div>
                      <h3 class="text-lg font-semibold text-gray-900">样式生成</h3>
                      <p class="text-sm text-gray-500 mt-1">基于组件结构，AI 将推荐配色和样式方案</p>
                    </div>
                    <el-button v-if="stage5Options.length > 0" type="primary" :loading="stage5Loading" @click="generateStage5">
                      <el-icon class="mr-1"><magic-stick /></el-icon> 重新生成样式方案
                    </el-button>
                  </div>

                  <!-- 未生成方案 -->
                  <div v-if="stage5Options.length === 0" class="bg-white rounded-xl border border-gray-200 p-6 mb-6">
                    <div class="flex items-start gap-3">
                      <div class="flex-shrink-0 w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center text-blue-600 font-bold text-sm">5</div>
                      <div>
                        <h4 class="text-sm font-semibold text-gray-900 mb-1">如何设计样式和配色？</h4>
                        <p class="text-xs text-gray-500 leading-relaxed mb-3">系统预设了 3 种配色主题（深色科技、简约明亮、自然森林），AI 还将基于项目分析生成 1 个智能推荐方案。选择后可以使用取色器调整颜色，也可以直接编辑 CSS 属性。</p>
                        <el-button type="primary" size="small" :loading="stage5Loading" @click="generateStage5">
                          <el-icon class="mr-1"><magic-stick /></el-icon> 生成样式方案
                        </el-button>
                      </div>
                    </div>
                  </div>

                  <!-- 方案卡片 -->
                  <div v-else class="grid grid-cols-1 lg:grid-cols-3 gap-6">
                    <div v-for="opt in stage5Options" :key="opt.id" :class="['bg-white rounded-xl border p-5 flex flex-col transition-shadow', stage5SelectedOptionId === opt.id ? 'border-primary-500 ring-1 ring-primary-500 shadow-md' : 'border-gray-200 hover:shadow-sm']">
                      <div class="flex items-center justify-between mb-3">
                        <h4 class="text-base font-semibold text-gray-900">{{ opt.name }}</h4>
                        <div class="flex gap-1.5">
                          <el-tag v-if="opt.id === 'opt-ai'" type="warning" size="small">AI</el-tag>
                          <el-tag v-if="stage5SelectedOptionId === opt.id" type="success" size="small">已选择</el-tag>
                        </div>
                      </div>
                      <p class="text-sm text-gray-600 mb-4">{{ opt.summary || opt.description }}</p>
                      <div class="flex gap-2 mb-3">
                        <div v-for="color in [opt.global_styles?.primary_color || '#3B82F6', opt.global_styles?.secondary_color || '#10B981', opt.global_styles?.background_color || '#FFFFFF', opt.global_styles?.text_color || '#1F2937']" :key="color" class="h-6 w-6 rounded border" :style="{backgroundColor: color}" :title="color"></div>
                      </div>
                      <div class="flex gap-2 mb-3">
                        <el-button :type="stage5SelectedOptionId === opt.id ? 'success' : 'primary'" class="w-full" :disabled="stage5SelectedOptionId === opt.id" @click="selectStage5Option(opt.id)">
                          {{ stage5SelectedOptionId === opt.id ? '已选择' : '选择此方案' }}
                        </el-button>
                      </div>
                    </div>
                  </div>

                  <!-- 已选择后编辑 -->
                  <div v-if="stage5SelectedOptionId" class="space-y-4">
                    <div class="bg-white rounded-xl border border-gray-200 p-5">
                      <h4 class="text-sm font-semibold text-gray-900 mb-4">全局样式</h4>
                      <div class="grid grid-cols-2 gap-4">
                        <div><label class="block text-xs font-medium text-gray-500 mb-1">主色</label><div class="flex items-center gap-2"><input v-model="editGlobalStyles.primary_color" type="color" class="h-8 w-8 rounded border" /><el-input v-model="editGlobalStyles.primary_color" size="small" /></div></div>
                        <div><label class="block text-xs font-medium text-gray-500 mb-1">背景色</label><div class="flex items-center gap-2"><input v-model="editGlobalStyles.background_color" type="color" class="h-8 w-8 rounded border" /><el-input v-model="editGlobalStyles.background_color" size="small" /></div></div>
                        <div><label class="block text-xs font-medium text-gray-500 mb-1">文字色</label><div class="flex items-center gap-2"><input v-model="editGlobalStyles.text_color" type="color" class="h-8 w-8 rounded border" /><el-input v-model="editGlobalStyles.text_color" size="small" /></div></div>
                        <div><label class="block text-xs font-medium text-gray-500 mb-1">标题色</label><div class="flex items-center gap-2"><input v-model="editGlobalStyles.heading_color" type="color" class="h-8 w-8 rounded border" /><el-input v-model="editGlobalStyles.heading_color" size="small" /></div></div>
                        <div class="col-span-2"><label class="block text-xs font-medium text-gray-500 mb-1">字体</label><el-input v-model="editGlobalStyles.font_family" size="small" /></div>
                        <div><label class="block text-xs font-medium text-gray-500 mb-1">基础字号</label><el-input v-model="editGlobalStyles.base_font_size" size="small" /></div>
                        <div><label class="block text-xs font-medium text-gray-500 mb-1">圆角</label><el-input v-model="editGlobalStyles.border_radius" size="small" /></div>
                      </div>
                    </div>

                    <div v-for="sec in editStylePages[selectedStylePageIdx]?.sections || []" :key="sec.id" class="bg-white rounded-xl border border-gray-200 overflow-hidden">
                      <div class="px-5 py-3 border-b border-gray-200 bg-gray-50"><span class="font-medium text-gray-900">Section: {{ sec.id }}</span></div>
                      <div class="p-5 space-y-3">
                        <div class="grid grid-cols-2 gap-4">
                          <div><label class="block text-xs font-medium text-gray-500 mb-1">Classes</label><el-input v-model="sec.classes" size="small" /></div>
                          <div><label class="block text-xs font-medium text-gray-500 mb-1">Styles JSON</label><el-input v-model="sec.stylesJson" size="small" /></div>
                        </div>
                        <div v-if="sec.components?.length" class="space-y-2">
                          <div class="text-xs font-medium text-gray-500">组件样式</div>
                          <div v-for="comp in sec.components" :key="comp.id" class="grid grid-cols-12 gap-3 bg-gray-50 rounded-lg px-3 py-2">
                            <div class="col-span-2 text-xs text-gray-600 flex items-center">{{ comp.id }}</div>
                            <div class="col-span-5"><el-input v-model="comp.classes" size="small" /></div>
                            <div class="col-span-5"><el-input v-model="comp.stylesJson" size="small" /></div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </template>

        <!-- Stage 6: 交互逻辑 -->
        <template v-else-if="currentStageIndex === 5">
          <div class="flex-1 flex overflow-hidden">
            <!-- 左侧：AI 聊天 -->
            <div class="w-80 bg-white border-r border-gray-200 flex flex-col min-h-0 max-h-[600px]">
              <div class="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
                <h3 class="text-sm font-medium text-gray-900">AI 协助</h3>
                <span class="text-xs text-gray-400">交互与动画讨论</span>
              </div>
              <div class="flex-1 overflow-y-auto p-3 space-y-3 min-h-0">
                <div v-for="(msg, idx) in stage6Messages" :key="idx" :class="msg.role === 'user' ? 'flex justify-end' : 'flex justify-start'">
                  <div :class="['max-w-[90%] rounded-lg px-3 py-2 text-sm', msg.role === 'user' ? 'bg-primary-50 text-gray-900' : 'bg-gray-100 text-gray-800']">
                    <div class="markdown-content" v-html="renderMarkdown(msg.content)"></div>
                  </div>
                </div>
              </div>
              <div class="px-3 py-3 bg-gray-50 flex-shrink-0 border-t border-gray-200">
                <div class="w-full bg-white rounded-xl shadow-sm border border-gray-200 p-2">
                  <el-input
                    v-model="stage6ChatInput"
                    type="textarea"
                    :rows="2"
                    placeholder="讨论交互方案..."
                    class="flex-1"
                    :disabled="stage6ChatLoading"
                    @keydown.enter.prevent="sendStage6Chat"
                  />
                  <div class="flex justify-end mt-2 px-1 pb-1">
                    <el-button
                      type="primary"
                      size="small"
                      :loading="stage6ChatLoading"
                      @click="sendStage6Chat"
                    >
                      发送
                    </el-button>
                  </div>
                </div>
              </div>
            </div>

            <!-- 右侧：方案选择 + 交互编辑 -->
            <div class="flex-1 flex flex-col min-w-0 bg-gray-50 overflow-hidden max-h-[600px]">
              <div class="flex-1 overflow-y-auto p-6">
                <div class="max-w-5xl mx-auto space-y-6">
                  <div class="flex items-center justify-between">
                    <div>
                      <h3 class="text-lg font-semibold text-gray-900">交互逻辑</h3>
                      <p class="text-sm text-gray-500 mt-1">基于组件结构，AI 将推荐交互方案</p>
                    </div>
                    <el-button v-if="stage6Options.length > 0" type="primary" :loading="stage6Loading" @click="generateStage6">
                      <el-icon class="mr-1"><magic-stick /></el-icon> AI 重新生成方案
                    </el-button>
                  </div>

                  <div class="mb-4 p-4 bg-blue-50 rounded-lg border border-blue-200">
                    <div class="flex items-center gap-2 mb-2">
                      <el-icon class="text-blue-500"><info-filled /></el-icon>
                      <span class="text-sm font-medium text-blue-700">适用范围说明</span>
                    </div>
                    <p class="text-sm text-blue-600 leading-relaxed">
                      <strong>动态网站</strong>（Nuxt、Next.js、React 等）：需要交互逻辑，如路由导航、状态管理、表单验证、API 调用等。<br>
                      <strong>静态网站</strong>（Astro、纯 HTML）：无需交互逻辑阶段，可设计交互效果。
                    </p>
                  </div>

                  <div v-if="stage6Options.length === 0" class="bg-white rounded-xl border border-gray-200 p-6 mb-6">
                    <div class="flex items-start gap-3">
                      <div class="flex-shrink-0 w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center text-blue-600 font-bold text-sm">6</div>
                      <div class="flex-1">
                        <h4 class="text-sm font-semibold text-gray-900 mb-1">如何设计交互效果？</h4>
                        <p class="text-xs text-gray-500 leading-relaxed mb-4">AI 将为需要交互的组件（按钮、卡片、表单等）生成事件处理，如滚动显示动画、悬停效果、点击跳转等。</p>
                        <div class="flex gap-3">
                          <el-button type="primary" size="small" :loading="stage6Loading" @click="generateStage6">
                            <el-icon class="mr-1"><magic-stick /></el-icon> AI 生成交互方案
                          </el-button>
                        </div>
                      </div>
                    </div>
                  </div>

                  <div v-else class="grid grid-cols-1 lg:grid-cols-3 gap-6">
                    <div v-for="opt in stage6Options" :key="opt.id" :class="['bg-white rounded-xl border p-5 flex flex-col transition-shadow', stage6SelectedOptionId === opt.id ? 'border-primary-500 ring-1 ring-primary-500 shadow-md' : 'border-gray-200 hover:shadow-sm']">
                      <div class="flex items-center justify-between mb-2">
                        <h4 class="text-base font-semibold text-gray-900">{{ opt.name }}</h4>
                        <div class="flex gap-1.5">
                          <el-tag :type="opt.type === 'effect' ? 'info' : 'warning'" size="small">{{ opt.type === 'effect' ? '效果' : '架构' }}</el-tag>
                          <el-tag v-if="stage6SelectedOptionId === opt.id" type="success" size="small">已选择</el-tag>
                        </div>
                      </div>
                      <p class="text-sm text-gray-600 mb-3">{{ opt.summary || opt.description }}</p>
                      <!-- features -->
                      <ul class="text-xs text-gray-500 mb-3 space-y-1">
                        <li v-for="f in opt.features" :key="f" class="flex items-center gap-1">
                          <span class="w-1 h-1 rounded-full bg-gray-400"></span>
                          {{ f }}
                        </li>
                      </ul>
                      <!-- modules (仅架构类型) -->
                      <div v-if="opt.type === 'architecture' && opt.modules?.length" class="mb-3 bg-gray-50 rounded-lg p-2.5">
                        <p class="text-[10px] font-medium text-gray-500 uppercase mb-1.5">代码模块</p>
                        <ul class="text-[11px] text-gray-600 space-y-0.5">
                          <li v-for="m in opt.modules" :key="m" class="flex items-center gap-1">
                            <span class="w-1 h-1 rounded-full bg-primary-400"></span>
                            {{ m }}
                          </li>
                        </ul>
                      </div>
                      <!-- data_flow (仅架构类型) -->
                      <div v-if="opt.type === 'architecture' && opt.data_flow" class="mb-3 text-[11px] text-gray-500 bg-blue-50 rounded-lg p-2">
                        <span class="font-medium text-blue-600">数据流：</span>{{ opt.data_flow }}
                      </div>
                      <div class="mt-auto">
                        <el-button :type="stage6SelectedOptionId === opt.id ? 'success' : 'primary'" class="w-full" :disabled="stage6SelectedOptionId === opt.id" @click="selectStage6Option(opt.id)">
                          {{ stage6SelectedOptionId === opt.id ? '已选择' : '选择此方案' }}
                        </el-button>
                      </div>
                    </div>
                  </div>

                  <!-- 已选择后编辑 -->
                  <div v-if="stage6SelectedOptionId && currentEditPage6" class="space-y-4">
                    <h4 class="text-base font-semibold text-gray-900">
                      {{ currentEditPage6.name || currentEditPage6.id }} - 交互编辑
                      <el-select v-model="editPageId6" size="small" class="ml-2" @change="onEditPage6Change">
                        <el-option v-for="p in editPages6" :key="p.id" :label="p.name || p.id" :value="p.id" />
                      </el-select>
                    </h4>

                    <div v-for="sec in currentEditPage6.sections" :key="sec.id" class="bg-white rounded-xl border border-gray-200 overflow-hidden">
                      <div class="px-5 py-3 border-b border-gray-200 bg-gray-50"><span class="font-medium text-gray-900">Section: {{ sec.id }}</span></div>
                      <div class="p-5 space-y-4">
                        <div v-for="comp in sec.components" :key="comp.id" class="bg-gray-50 rounded-lg p-4">
                          <div class="flex items-center justify-between mb-3">
                            <span class="text-sm font-medium text-gray-700">Component {{ comp.id }}</span>
                            <el-button type="primary" size="small" plain @click="addInteraction(comp)">
                              <el-icon class="mr-1"><plus /></el-icon> 添加交互
                            </el-button>
                          </div>
                          <div v-if="!comp.interactions?.length" class="text-xs text-gray-400">暂无交互</div>
                          <div v-else class="space-y-2">
                            <div v-for="(interaction, idx) in comp.interactions" :key="idx" class="grid grid-cols-12 gap-3 items-center bg-white rounded border border-gray-200 px-3 py-2">
                              <div class="col-span-3">
                                <el-select v-model="interaction.type" size="small" class="w-full" placeholder="交互类型">
                                  <el-option v-for="it in interactionTypes" :key="it.value" :label="it.label" :value="it.value" />
                                </el-select>
                              </div>
                              <div class="col-span-8">
                                <el-input v-model="interaction.configJson" size="small" placeholder='config JSON' />
                              </div>
                              <div class="col-span-1 text-right">
                                <el-button text type="danger" size="small" @click="removeInteraction(comp, idx)">
                                  <el-icon><delete /></el-icon>
                                </el-button>
                              </div>
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </template>

        <!-- Stage 7: 部署配置 -->
        <template v-else-if="currentStageIndex === 6">
          <div class="flex-1 flex overflow-hidden">
            <!-- 左侧：AI 聊天 -->
            <div class="w-80 bg-white border-r border-gray-200 flex flex-col min-h-0 max-h-[600px]">
              <div class="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
                <h3 class="text-sm font-medium text-gray-900">AI 协助</h3>
                <span class="text-xs text-gray-400">代码生成与部署</span>
              </div>
              <div class="flex-1 overflow-y-auto p-3 space-y-3 min-h-0">
                <div
                  v-for="(msg, idx) in stage7Messages"
                  :key="idx"
                  :class="msg.role === 'user' ? 'flex justify-end' : 'flex justify-start'"
                >
                  <div
                    :class="[
                      'max-w-[90%] rounded-lg px-3 py-2 text-sm',
                      msg.role === 'user' ? 'bg-primary-50 text-gray-900' : 'bg-gray-100 text-gray-800'
                    ]"
                  >
                    <div class="markdown-content" v-html="renderMarkdown(msg.content)"></div>
                  </div>
                </div>
              </div>
              <div class="px-3 py-3 bg-gray-50 flex-shrink-0 border-t border-gray-200">
                <div class="w-full bg-white rounded-xl shadow-sm border border-gray-200 p-2">
                  <el-input
                    v-model="stage7ChatInput"
                    type="textarea"
                    :rows="2"
                    placeholder="讨论部署配置..."
                    class="flex-1"
                    :disabled="stage7ChatLoading"
                    @keydown.enter.prevent="sendStage7Chat"
                  />
                  <div class="flex justify-end mt-2 px-1 pb-1">
                    <el-button
                      type="primary"
                      size="small"
                      :loading="stage7ChatLoading"
                      @click="sendStage7Chat"
                    >
                      发送
                    </el-button>
                  </div>
                  <div class="text-xs text-gray-400 px-1 pb-1">
                    💬 在聊天框中说出需求，AI 回复后点击右侧的「本地修改」按钮执行代码变更
                  </div>
                </div>
              </div>
            </div>

            <!-- 右侧：操作和预览 -->
            <div class="flex-1 overflow-y-auto bg-gray-50 p-6 max-h-[600px]">
              <div class="max-w-5xl mx-auto space-y-6">
                <div class="bg-white rounded-xl border border-gray-200 p-6">
                  <div class="flex items-center justify-between mb-4">
                    <div>
                      <h3 class="text-lg font-semibold text-gray-900">部署配置</h3>
                      <p class="text-sm text-gray-500">将前面所有阶段的配置转换为可部署的 Nuxt 3 静态站点。</p>
                    </div>
                    <el-button v-if="stage7Status.generated" type="primary" :loading="stage7Loading === 'generate'" @click="generateStage7">
                      <el-icon class="mr-1"><magic-stick /></el-icon>
                      AI 重新生成代码
                    </el-button>
                  </div>

                  <div class="grid grid-cols-3 gap-4 mb-6">
                    <div class="bg-gray-50 rounded-lg p-4 text-center">
                      <div class="text-sm text-gray-500 mb-1">代码生成</div>
                      <div :class="stage7Status.generated ? 'text-green-600' : 'text-gray-400'" class="font-semibold">
                        {{ stage7Status.generated ? '已生成' : '未生成' }}
                      </div>
                    </div>
                    <div class="bg-gray-50 rounded-lg p-4 text-center">
                      <div class="text-sm text-gray-500 mb-1">本地构建</div>
                      <div :class="stage7Status.built ? 'text-green-600' : 'text-gray-400'" class="font-semibold">
                        {{ stage7Status.built ? '已构建' : '未构建' }}
                      </div>
                    </div>
                    <div class="bg-gray-50 rounded-lg p-4 text-center">
                      <div class="text-sm text-gray-500 mb-1">预览状态</div>
                      <div :class="stage7Status.preview_url ? 'text-blue-600' : 'text-gray-400'" class="font-semibold">
                        {{ stage7Status.preview_url ? '运行中' : '未启动' }}
                      </div>
                    </div>
                  </div>

                  <div class="flex flex-wrap gap-3 mb-6">
                    <el-button v-if="!stage7Status.generated" type="primary" :loading="stage7Loading === 'generate'" @click="generateStage7">
                      <el-icon class="mr-1"><document /></el-icon>
                      生成代码
                    </el-button>
                    <el-button :type="stage7Status.built ? 'success' : 'default'" :loading="stage7Loading === 'build'" @click="buildStage7">
                      <el-icon class="mr-1"><cpu /></el-icon>
                      构建项目
                    </el-button>
                    <el-button v-if="!stage7Status.preview_url" type="warning" :loading="stage7Loading === 'preview'" @click="startPreview">
                      <el-icon class="mr-1"><video-play /></el-icon>
                      启动预览
                    </el-button>
                    <el-button v-else type="danger" plain @click="stopPreview">
                      <el-icon class="mr-1"><video-pause /></el-icon>
                      停止预览
                    </el-button>
                    <el-button v-if="stage7Status.preview_url" type="info" plain tag="a" :href="stage7Status.preview_url" target="_blank">
                      <el-icon class="mr-1"><link /></el-icon>
                      打开预览
                    </el-button>
                    <el-button v-if="stage7Status.generated" type="warning" :loading="stage7Loading === 'modify'" @click="modifyStage7">
                      <el-icon class="mr-1"><edit /></el-icon>
                      本地修改
                    </el-button>
                  </div>

                  <div v-if="stage7AgentReply" class="bg-blue-50 rounded-lg p-4 mb-6 text-sm text-blue-800">
                    <div class="font-medium mb-1">AI 响应</div>
                    <div class="leading-relaxed">{{ stage7AgentReply }}</div>
                  </div>

                  <div v-if="stage7Status.generated_files.length" class="mb-6">
                    <h4 class="text-sm font-medium text-gray-700 mb-2">生成的文件</h4>
                    <div class="bg-gray-50 rounded-lg p-3 max-h-40 overflow-y-auto text-xs text-gray-600 space-y-1">
                      <div v-for="f in stage7Status.generated_files" :key="f">{{ f }}</div>
                    </div>
                  </div>

                  <div v-if="buildLog">
                    <h4 class="text-sm font-medium text-gray-700 mb-2">构建日志</h4>
                    <pre class="bg-gray-900 text-gray-100 rounded-lg p-4 text-xs overflow-x-auto max-h-96 overflow-y-auto">{{ buildLog }}</pre>
                  </div>
                </div>

                <!-- 预览 iframe -->
                <div v-if="stage7Status.preview_url" class="bg-white rounded-xl border border-gray-200 p-4">
                  <div class="flex items-center justify-between mb-3">
                    <h3 class="text-sm font-semibold text-gray-900">实时预览</h3>
                    <el-button type="primary" size="small" tag="a" :href="stage7Status.preview_url" target="_blank">新窗口打开</el-button>
                  </div>
                  <iframe
                    :src="stage7Status.preview_url"
                    class="w-full h-[500px] rounded-lg border border-gray-200"
                    sandbox="allow-scripts allow-same-origin allow-popups"
                  />
                </div>

                <!-- 推送仓库面板 - Phase 3 -->
                <div v-if="showPushPanel" class="bg-white rounded-xl border border-gray-200 p-6">
                  <div class="flex items-center justify-between mb-4">
                    <h3 class="text-lg font-semibold text-gray-900">📦 推送至云端仓库</h3>
                    <button @click="showPushPanel = false" class="text-gray-400 hover:text-gray-600">✕</button>
                  </div>
                  
                  <div class="space-y-5">
                    <!-- 科普与指引 -->
                    <div class="bg-blue-50 rounded-lg p-4 text-sm text-blue-800 leading-relaxed">
                      <p class="font-medium mb-2">什么是 Git 与云端仓库？</p>
                      <p class="mb-3">Git 是代码版本管理工具。云端仓库（如 Gitee、GitHub、GitCode）用于安全托管你的项目代码，支持多人协作与版本回溯。</p>
                      <p class="font-medium mb-2">如何操作？</p>
                      <ol class="list-decimal list-inside space-y-1">
                        <li>前往 <a href="https://gitee.com" target="_blank" class="underline font-semibold">Gitee</a> 或 <a href="https://github.com" target="_blank" class="underline font-semibold">GitHub</a> 注册账号。</li>
                        <li>在「设置-私人令牌」中生成 Access Token（勾选 <code>read_repository</code> 和 <code>write_repository</code>）。</li>
                        <li>新建一个空白仓库，复制 HTTPS 仓库地址（如 <code>https://gitee.com/你的用户名/仓库名.git</code>）。</li>
                        <li>将令牌和地址填入下方。</li>
                      </ol>
                    </div>

                    <!-- 输入表单 -->
                    <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <label class="block text-sm font-medium text-gray-700 mb-1">私人令牌 (Token)</label>
                        <el-input v-model="pushToken" type="password" show-password placeholder="ghp_xxxx 或 gitee_xxxx" />
                        <p class="text-xs text-gray-400 mt-1">令牌仅在推送时使用，不会保存到服务器</p>
                      </div>
                      <div>
                        <label class="block text-sm font-medium text-gray-700 mb-1">仓库地址 (URL)</label>
                        <el-input v-model="pushRemoteUrl" placeholder="https://gitee.com/user/repo.git" />
                      </div>
                    </div>

                    <!-- 推送按钮 -->
                    <div class="flex items-center justify-between">
                      <el-button type="primary" :loading="isPushing" @click="handlePushRepository" :disabled="!pushToken || !pushRemoteUrl">
                        🚀 执行推送
                      </el-button>
                      <span class="text-xs text-gray-400">支持首次推送与增量更新，安全非强制推送</span>
                    </div>

                    <!-- 实时日志 -->
                    <div v-if="pushLogs.length" class="bg-gray-900 rounded-lg p-4 max-h-60 overflow-y-auto">
                      <div v-for="(log, i) in pushLogs" :key="i" class="text-sm mb-2 last:mb-0">
                        <span :class="log.status === 'ok' ? 'text-green-400' : log.status === 'error' ? 'text-red-400' : 'text-gray-400'">
                          {{ log.status === 'ok' ? '✅' : log.status === 'error' ? '❌' : 'ℹ️' }}
                        </span>
                        <span class="text-gray-300 ml-2">{{ log.step }}: {{ log.msg }}</span>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- 云端部署指南 - Phase 3 -->
                <div v-if="showCloudPanel" class="bg-white rounded-xl border border-gray-200 p-6">
                  <div class="flex items-center justify-between mb-4">
                    <h3 class="text-lg font-semibold text-gray-900">🌐 云端部署指南</h3>
                    <button @click="showCloudPanel = false" class="text-gray-400 hover:text-gray-600">✕</button>
                  </div>
                  
                  <!-- GitOps 介绍 -->
                  <div class="bg-indigo-50 rounded-lg p-4 mb-6">
                    <div class="flex items-start">
                      <div class="mr-3 mt-1">🔄</div>
                      <div>
                        <h4 class="font-semibold text-indigo-900 mb-1">什么是 GitOps？</h4>
                        <p class="text-sm text-indigo-800 leading-relaxed">
                          <strong>核心原理：</strong>将 Git 仓库作为基础设施的唯一事实来源。
                        </p>
                        <p class="text-sm text-indigo-700 mt-2">
                          <strong>工作流：</strong><br>
                          1. 你推送代码 (git push) → 平台检测到变更。<br>
                          2. 自动拉取代码 → 自动安装依赖 → 自动构建 (Build)。<br>
                          3. 部署新版本，旧版本保留以便回退。
                        </p>
                        <p class="text-sm text-indigo-600 mt-2">告别 FTP，告别手动重启服务器，一切源于一次提交。</p>
                      </div>
                    </div>
                  </div>

                  <!-- 平台推荐 -->
                  <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
                    <!-- Vercel -->
                    <a href="https://vercel.com" target="_blank" class="block p-4 rounded-lg border border-gray-200 hover:border-black hover:shadow-md transition-all group">
                      <div class="flex items-center mb-2">
                        <span class="text-lg font-bold group-hover:text-black">Vercel</span>
                        <span class="ml-auto text-xs bg-gray-100 text-gray-500 px-1.5 py-0.5 rounded">前端首选</span>
                      </div>
                      <p class="text-xs text-gray-600 leading-snug">
                        Next.js 母公司出品。高度集成 GitOps，连接仓库后零配置自动发布。全球边缘网络加速，支持预览部署。
                      </p>
                    </a>

                    <!-- Prisma -->
                    <a href="https://www.prisma.io" target="_blank" class="block p-4 rounded-lg border border-gray-200 hover:border-indigo-500 hover:shadow-md transition-all group">
                      <div class="flex items-center mb-2">
                        <span class="text-lg font-bold text-indigo-600 group-hover:text-indigo-700">Prisma</span>
                        <span class="ml-auto text-xs bg-indigo-50 text-indigo-500 px-1.5 py-0.5 rounded">数据库</span>
                      </div>
                      <p class="text-xs text-gray-600 leading-snug">
                        为云端部署提供数据库支持。管理 Schema 变更，安全连接数据库，提供 Prisma Data Platform 用于优化连接池与监控。
                      </p>
                    </a>

                    <!-- EdgeOne -->
                    <a href="https://edgeone.ai/products/pages" target="_blank" class="block p-4 rounded-lg border border-gray-200 hover:border-blue-500 hover:shadow-md transition-all group">
                      <div class="flex items-center mb-2">
                        <span class="text-lg font-bold text-blue-600 group-hover:text-blue-700">EdgeOne</span>
                        <span class="ml-auto text-xs bg-blue-50 text-blue-500 px-1.5 py-0.5 rounded">腾讯云</span>
                      </div>
                      <p class="text-xs text-gray-600 leading-snug">
                        面向国内用户的极速边缘部署平台。支持从 Gitee/GitHub 自动构建，国内访问速度极快，免费额度丰厚。
                      </p>
                    </a>

                    <!-- Gitee Pages -->
                    <a href="https://gitee.com/help/articles/4136" target="_blank" class="block p-4 rounded-lg border border-gray-200 hover:border-red-500 hover:shadow-md transition-all group">
                      <div class="flex items-center mb-2">
                        <span class="text-lg font-bold text-red-600 group-hover:text-red-700">Gitee Pages</span>
                        <span class="ml-auto text-xs bg-red-50 text-red-500 px-1.5 py-0.5 rounded">代码源</span>
                      </div>
                      <p class="text-xs text-gray-600 leading-snug">
                        依托国内最大代码托管平台，实现“代码即网页”。适合静态站点展示，审核较严格，国内访问稳定。
                      </p>
                    </a>
                  </div>

                  <!-- 提示 -->
                  <div class="flex items-center text-sm text-gray-500">
                    <svg class="w-4 h-4 mr-1.5 text-yellow-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    提示：将上面生成的代码推送到仓库后，在这些平台绑定仓库地址即可自动开始部署。
                  </div>
                </div>
              </div>
            </div>
          </div>
        </template>

        <!-- 其他阶段占位 -->
        <div v-else class="flex-1 flex items-center justify-center">
          <div class="text-center text-gray-500">
            <el-icon class="text-4xl mb-4"><tools /></el-icon>
            <p>该阶段功能开发中...</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, nextTick } from 'vue'
import { marked } from 'marked'

marked.setOptions({
  breaks: true,
  gfm: true,
})

const renderMarkdown = (text: string) => {
  if (!text) return ''
  return marked.parse(text) as string
}
import { useRoute, useRouter } from 'vue-router'
import { ChatLineRound, Loading, MagicStick, Tools, Document, Promotion, Picture, Cpu, Plus, ArrowUp, ArrowDown, Delete, View, Check, Warning } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { sseChat } from '~/utils/sseChat'
import { authFetch, getUser, logout } from '~/utils/auth'

definePageMeta({
  middleware: 'auth',
})

const route = useRoute()
const router = useRouter()
const projectId = route.params.id
const currentUser = ref(getUser())

const handleLogout = () => {
  logout()
  window.location.href = '/login'
}

useHead({
  title: `项目编辑器 - AIWebGen`
})

// 项目信息
const projectName = ref('未命名项目')

// 阶段列表
const stages = ref([
  { id: 's1', name: '需求分析', status: 'current', desc: '与 AI 对话明确网站需求' },
  { id: 's2', name: '技术栈选型', status: 'pending', desc: 'AI 推荐技术方案' },
  { id: 's3', name: '页面结构', status: 'pending', desc: '设计页面路由和布局' },
  { id: 's4', name: '组件选择', status: 'pending', desc: '选择组件和布局模板' },
  { id: 's5', name: '样式生成', status: 'pending', desc: '配色和样式设计' },
  { id: 's6', name: '交互逻辑', status: 'pending', desc: '动画和事件处理' },
  { id: 's7', name: '部署配置', status: 'pending', desc: '生成代码并部署' },
])

// 阶段详细说明（用于 help tooltip）
const stageHelpTexts = {
  0: '与 AI 多轮对话描述你的网站需求，也可以上传 UI 设计稿图片。对话完成后点击"生成分析"获得结构化需求文档。',
  1: 'AI 根据 Stage 1 的需求分析，推荐 2-3 个差异化的技术栈方案。你可以在左侧与 AI 讨论技术偏好，然后点击"重新生成推荐"获得更符合需求的方案。',
  2: 'AI 生成 2-3 个页面结构方案，每个方案包含页面列表和 Section 布局。选择方案后可以编辑页面名称、路由、Section 排序等。',
  3: '基于 Stage 3 的页面结构，AI 为每个 Section 推荐组件组合和布局模板。选择方案后可以编辑组件类型、props、布局模板等。',
  4: 'AI 生成 2-3 个配色和样式方案。选择方案后可以编辑全局样式（主色、背景色、字体等）以及每个 Section/组件的具体样式。',
  5: 'AI 为需要交互的组件生成事件处理（滚动显示、悬停效果、点击导航等）。选择方案后可以编辑交互类型和参数。',
  6: '汇总前面所有阶段的配置，AI 生成完整的 Nuxt 3 项目代码。生成后可以本地构建和预览，确认无误后即可部署。',
}

const showStageHelp = ref(null) // 当前展开 help 的阶段 index

const toggleStageHelp = (idx) => {
  showStageHelp.value = showStageHelp.value === idx ? null : idx
}

const currentStageIndex = ref(0)
const currentStage = computed(() => stages.value[currentStageIndex.value]?.name)

// 顶部按钮状态
const isSaving = ref(false)
const isStageConfirmed = ref(false)

const canConfirmStage = computed(() => {
  if (currentStageIndex.value === 0) {
    return chatHistory.value.length > 0
  }
  if (currentStageIndex.value === 1) {
    return stage2Options.value.length > 0 && stage2SelectedId.value !== null
  }
  if (currentStageIndex.value === 2) {
    return stage3Data.value.pages && stage3Data.value.pages.length > 0
  }
  if (currentStageIndex.value === 3) {
    // Stage 4 组件级选择：检查所有组件是否都已选择样式
    if (stage4Components.value.length === 0) return false
    return stage4Components.value.every(comp => comp.selected_option_id !== null)
  }
  if (currentStageIndex.value === 4) {
    return stage5SelectedOptionId.value !== null
  }
  if (currentStageIndex.value === 5) {
    return stage6SelectedOptionId.value !== null
  }
  if (currentStageIndex.value === 6) {
    return stage7Status.value.generated === true
  }
  return false
})

// 保存当前阶段进度
const handleStageSave = async () => {
  isSaving.value = true
  try {
    if (currentStageIndex.value === 0) {
      await authFetch(`/api/v1/projects/${projectId}/stages/1/save`, {
        method: 'POST',
        body: JSON.stringify({ chat_history: chatHistory.value }),
      })
    } else if (currentStageIndex.value === 1) {
      // Stage 2 保存聊天记录或选中状态
      await authFetch(`/api/v1/projects/${projectId}/stages/2/save`, {
        method: 'POST',
        body: JSON.stringify({ 
          messages: stage2Messages.value,
          selected_id: stage2SelectedId.value 
        }),
      })
    } else if (currentStageIndex.value === 2) {
      await saveStage3()
    } else if (currentStageIndex.value === 3) {
      await saveStage4()
    } else if (currentStageIndex.value === 4) {
      await saveStage5()
    } else if (currentStageIndex.value === 5) {
      await saveStage6()
    } else if (currentStageIndex.value === 6) {
      await authFetch(`/api/v1/projects/${projectId}/stages/7/save`, { method: 'POST' })
    }
    ElMessage.success('进度已保存')
  } catch (e) {
    ElMessage.error('保存失败')
  } finally {
    isSaving.value = false
  }
}

// 确认当前阶段（AI 分析完成，锁定结果）
const handleStageConfirm = async () => {
  analyzing.value = true
  try {
    if (currentStageIndex.value === 0) {
      // Stage 1 确认：触发 AI 分析
      const res = await authFetch(`/api/v1/projects/${projectId}/stages/1/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ business_info: businessInfo.value }),
      })
      if (res.ok) {
        const data = await res.json()
        analysisResult.value = data.result
        if (data.result?.business_info) {
          Object.assign(businessInfo.value, data.result.business_info)
        }
        isStageConfirmed.value = true
        stages.value[0].status = 'completed'
        ElMessage.success('已确认分析结果，可以进入下一阶段')
      }
    } else if (currentStageIndex.value === 1) {
      // Stage 2 确认：锁定技术栈方案
      if (!stage2SelectedId.value) {
        ElMessage.warning('请先选择一个技术栈方案')
        return
      }
      const res = await authFetch(`/api/v1/projects/${projectId}/stages/2/confirm`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ option_id: stage2SelectedId.value })
      })
      if (res.ok) {
        isStageConfirmed.value = true
        stages.value[1].status = 'completed'
        ElMessage.success('已确认技术栈方案，可以进入下一阶段')
      }
    } else if (currentStageIndex.value === 2) {
      // Stage 3 确认：保存页面结构
      await saveStage3()
      isStageConfirmed.value = true
      stages.value[2].status = 'completed'
      ElMessage.success('已确认页面结构，可以进入下一阶段')
    } else if (currentStageIndex.value === 3) {
      // Stage 4 确认：保存组件配置
      await saveStage4()
      isStageConfirmed.value = true
      stages.value[3].status = 'completed'
      ElMessage.success('已确认组件配置，可以进入下一阶段')
    } else if (currentStageIndex.value === 4) {
      // Stage 5 确认：保存样式
      await saveStage5()
      isStageConfirmed.value = true
      stages.value[4].status = 'completed'
      ElMessage.success('已确认样式配置，可以进入下一阶段')
    } else if (currentStageIndex.value === 5) {
      // Stage 6 确认：保存交互
      await saveStage6()
      isStageConfirmed.value = true
      stages.value[5].status = 'completed'
      ElMessage.success('已确认交互配置，可以进入下一阶段')
    } else if (currentStageIndex.value === 6) {
      // Stage 7 确认：标记完成
      await authFetch(`/api/v1/projects/${projectId}/stages/7/save`, { method: 'POST' })
      isStageConfirmed.value = true
      stages.value[6].status = 'completed'
      ElMessage.success('项目已完成，可以预览或下载代码')
    }
  } catch (e) {
    ElMessage.error('确认失败: ' + (e as Error).message)
  } finally {
    analyzing.value = false
  }
}

// 进入下一阶段
const isNavigating = ref(false)
const lastNavigateTime = ref(0)
const handleStageNext = async () => {
  if (!isStageConfirmed.value) {
    ElMessage.warning('请先确认当前阶段结果')
    return
  }
  if (isNavigating.value) {
    return
  }
  const now = Date.now()
  if (now - lastNavigateTime.value < 3000) {
    return
  }
  lastNavigateTime.value = now
  isNavigating.value = true
  
  try {
    // Stage 7 是最后一个阶段，触发构建预览
    if (currentStageIndex.value === 6) {
      if (!stage7Status.value.built) {
        await buildStage7()
      }
      if (!stage7Status.value.preview_url) {
        await startPreview()
      }
      if (stage7Status.value.preview_url) {
        window.open(stage7Status.value.preview_url, '_blank')
      }
      return
    }

    // 更新项目的 current_stage
    const nextStageNum = currentStageIndex.value + 1
    await authFetch(`/api/v1/projects/${projectId}`, {
      method: 'PUT',
      body: JSON.stringify({ current_stage: nextStageNum }),
    })
    // 更新本地状态
    currentStageIndex.value = currentStageIndex.value + 1
    stages.value[currentStageIndex.value - 1].status = 'completed'
    stages.value[currentStageIndex.value].status = 'current'
    isStageConfirmed.value = false // 重置确认状态
    ElMessage.success(`已进入${stages.value[currentStageIndex.value].name}`)
  } catch (e) {
    ElMessage.error('切换阶段失败')
  } finally {
    isNavigating.value = false
  }
}

// Stage 1 状态
const chatHistory = ref([])
const chatInput = ref('')
const chatImageBase64 = ref(null)
const chatLoading = ref(false)
const analyzing = ref(false)
const analysisResult = ref({})
const businessInfo = ref({
  site_name: '', author_name: '', slogan: '',
  contact_email: '', contact_wechat: '', bio: '',
  social_links: { github: '', twitter: '', zhihu: '' }
})
const chatScrollRef = ref(null)

const hasAnalysisResult = computed(() => {
  return analysisResult.value && Object.keys(analysisResult.value).length > 0
})

// Stage 2 状态
const stage2Options = ref([])
const stage2SelectedId = ref(null)
const stage2Loading = ref(false)

const stage2Messages = ref([])
const stage2ChatInput = ref('')
const stage2ChatLoading = ref(false)

// 加载项目和 Stage 1 状态
const loadProject = async () => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}`)
    if (res.ok) {
      const data = await res.json()
      projectName.value = data.name
      // 根据 current_stage 设置阶段状态
      const activeIndex = Math.min(data.current_stage, stages.value.length - 1)
      stages.value.forEach((stage, idx) => {
        if (idx < data.current_stage) {
          stage.status = 'completed'
        } else if (idx === activeIndex) {
          stage.status = 'current'
        } else {
          stage.status = 'pending'
        }
      })
      currentStageIndex.value = activeIndex
    }
  } catch (e) {
    console.error('load project error', e)
  }
}

const loadStage1 = async () => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/1`)
    if (res.ok) {
      const data = await res.json()
      chatHistory.value = data.chat_history || []
      analysisResult.value = data.output_data || {}
      // 同步 business_info 到表单
      if (data.output_data?.business_info) {
        Object.assign(businessInfo.value, data.output_data.business_info)
      }
      // 确保 business_info 存在（兼容旧数据）
      if (!analysisResult.value.business_info) {
        analysisResult.value.business_info = {
          site_name: '',
          author_name: '',
          slogan: '',
          contact_email: '',
          contact_wechat: '',
          bio: '',
          social_links: { github: '', twitter: '', zhihu: '' }
        }
      }
      if (data.status === 'completed') {
        stages.value[0].status = 'completed'
        isStageConfirmed.value = true
      }
      scrollToBottom()
    }
  } catch (e) {
    console.error('load stage1 error', e)
  }
}

// 聊天图片处理
const handleChatImageChange = (file) => {
  const reader = new FileReader()
  reader.onload = () => {
    chatImageBase64.value = reader.result
  }
  reader.readAsDataURL(file.raw)
}

// 发送消息 — SSE 流式
const sendChatMessage = async () => {
  const text = chatInput.value.trim()
  if (!text && !chatImageBase64.value) {
    ElMessage.warning('请输入内容或上传图片')
    return
  }

  // 发送后立即清空输入框，不等 AI 回复完成
  const imageToSend = chatImageBase64.value
  chatInput.value = ''
  chatImageBase64.value = null

  chatLoading.value = true
  chatAbort = new AbortController()
  try {
    let imageBase64 = null
    if (imageToSend) {
      imageBase64 = imageToSend.split(',')[1]
    }

    await sseChat({
      projectId,
      stage: 1,
      message: text || '请分析这张图片',
      imageBase64,
      messagesRef: chatHistory,
      signal: chatAbort.signal,
      onToken: () => scrollToBottom(),
      onDone: () => {
        scrollToBottom()
      },
    })
  } catch (error) {
    if (error.name !== 'AbortError') {
      ElMessage.error('发送失败: ' + error.message)
    }
    // 移除失败的 AI 空消息
    if (chatHistory.value[chatHistory.value.length - 1]?.role === 'assistant'
        && !chatHistory.value[chatHistory.value.length - 1]?.content) {
      chatHistory.value.pop()
    }
  } finally {
    chatLoading.value = false
    chatAbort = null
  }
}

let chatAbort: AbortController | null = null

const scrollToBottom = () => {
  nextTick(() => {
    const el = chatScrollRef.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

// 运行分析
const runAnalyze = async () => {
  analyzing.value = true
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/1/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ business_info: businessInfo.value })
    })

    if (!res.ok) throw new Error('请求失败')
    const data = await res.json()
    analysisResult.value = data.result
    // 同步业务信息到表单（AI 可能补充了一些字段）
    if (data.result?.business_info) {
      Object.assign(businessInfo.value, data.result.business_info)
    }
    ElMessage.success('需求分析完成')
  } catch (error) {
    ElMessage.error('分析失败: ' + error.message)
  } finally {
    analyzing.value = false
  }
}

// 保存 Stage 1 分析结果的手动修改
const saveStage1 = async () => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/1/save`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ result: analysisResult.value, chat_history: chatHistory.value })
    })
    if (!res.ok) throw new Error('保存失败')
    ElMessage.success('修改已保存')
  } catch (error) {
    ElMessage.error('保存失败: ' + error.message)
  }
}

// 进入下一阶段
const confirmStage1 = async () => {
  await saveStage1()
  stages.value[0].status = 'completed'
  stages.value[1].status = 'current'
  currentStageIndex.value = 1
  ElMessage.success('已进入技术栈选型阶段')
}

// Stage 2 方法
const loadStage2 = async () => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/2`)
    if (res.ok) {
      const data = await res.json()
      stage2Options.value = data.options || []
      stage2SelectedId.value = data.selected_option_id || null
      stage2Messages.value = data.messages || []
      if (data.status === 'completed' && stage2SelectedId.value) {
        stages.value[1].status = 'completed'
        isStageConfirmed.value = true
      }
    }
  } catch (e) {
    console.error('load stage2 error', e)
  }
}

const generateStage2Recommend = async () => {
  stage2Loading.value = true
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/2/recommend`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || '推荐失败')
    }
    const data = await res.json()
    stage2Options.value = data.options || []
    ElMessage.success('技术栈推荐已更新，请查看方案卡片')
  } catch (error) {
    ElMessage.error('生成失败: ' + error.message)
  } finally {
    stage2Loading.value = false
  }
}

const selectStage2Option = async (optionId) => {
  stage2SelectedId.value = optionId
  ElMessage.success('已选择方案，请点击右上角“确认”锁定')
}

let stage2Abort: AbortController | null = null

const sendStage2Chat = async () => {
  const text = stage2ChatInput.value.trim()
  if (!text) return
  stage2ChatInput.value = ''
  stage2ChatLoading.value = true
  stage2Abort = new AbortController()
  try {
    await sseChat({
      projectId,
      stage: 2,
      message: text,
      messagesRef: stage2Messages,
      signal: stage2Abort.signal,
      onToken: () => scrollToBottom(),
      onDone: () => {
        scrollToBottom()
      },
    })
  } catch (error) {
    if (error.name !== 'AbortError') {
      ElMessage.error('聊天失败: ' + error.message)
    }
    if (stage2Messages.value[stage2Messages.value.length - 1]?.role === 'assistant'
        && !stage2Messages.value[stage2Messages.value.length - 1]?.content) {
      stage2Messages.value.pop()
    }
  } finally {
    stage2ChatLoading.value = false
    stage2Abort = null
  }
}

const stage3Data = ref({ pages: [], layouts: [] })
const stage3Loading = ref(false)
const currentPageId = ref(null)

const stagePreviewUrl = ref(null)

const previewStageOption = (stage, optionId) => {
  stagePreviewUrl.value = `/api/v1/projects/${projectId}/stages/${stage}/preview/${optionId}?t=${Date.now()}`
}

const stage3Options = ref([])
const stage3SelectedOptionId = ref(null)
const stage3Messages = ref([])
const stage3ChatInput = ref('')
const stage3ChatLoading = ref(false)

const currentPage = computed(() => {
  return stage3Data.value.pages.find(p => p.id === currentPageId.value) || null
})

const sortedSections = (sections) => {
  return [...sections].sort((a, b) => a.order - b.order)
}

const loadStage3 = async () => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/3`)
    if (res.ok) {
      const data = await res.json()
      const output = data.output_data || { pages: [], layouts: [] }
      stage3Data.value = { pages: output.pages || [], layouts: output.layouts || [] }
      stage3Options.value = output.options || []
      stage3SelectedOptionId.value = output.selected_option_id || null
      stage3Messages.value = output.messages || []
      if (stage3Data.value.pages.length && !currentPageId.value) {
        currentPageId.value = stage3Data.value.pages[0].id
      }
      if (data.status === 'completed') {
        stages.value[2].status = 'completed'
        isStageConfirmed.value = true
      }
    }
  } catch (e) {
    console.error('load stage3 error', e)
  }
}


const pollTask = async (taskId, onProgress) => {
  const maxAttempts = 1800  // 30 分钟，Stage 7 全栈生成可能较慢
  for (let i = 0; i < maxAttempts; i++) {
    await new Promise(r => setTimeout(r, 1000))
    const res = await authFetch(`/api/v1/tasks/${taskId}`)
    if (!res.ok) continue
    const data = await res.json()
    if (data.status === 'completed') return data.result
    if (data.status === 'failed') throw new Error(data.error || '任务失败')
    if (onProgress) onProgress(data.status)
  }
  throw new Error('生成时间较长，后台仍在运行，请稍后刷新页面查看结果')
}

const generateStage3 = async () => {
  stage3Loading.value = true
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/3/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || '生成失败')
    }
    const { task_id } = await res.json()
    ElMessage.info('AI 正在生成方案，请稍候...')
    const data = await pollTask(task_id)
    stage3Options.value = data.options || []
    stage3SelectedOptionId.value = null
    stage3Data.value = { pages: [], layouts: [] }
    currentPageId.value = null
    ElMessage.success('AI 方案生成完成，请选择一个方案')

    // 自动选中第一个方案并加载页面数据
    if (data.options && data.options.length > 0) {
      const firstOpt = data.options[0]
      await selectStage3Option(firstOpt.id)
    }
  } catch (error) {
    ElMessage.error('生成失败: ' + error.message)
  } finally {
    stage3Loading.value = false
  }
}

const selectStage3Option = async (optionId) => {
  try {
    // 1. 立即更新选中状态，提供视觉反馈
    stage3SelectedOptionId.value = optionId
    
    // 2. 同步更新右侧预览（避免用户误以为卡死）
    stagePreviewUrl.value = `/api/v1/projects/${projectId}/stages/3/preview/${optionId}?t=${Date.now()}`
    
    const opt = stage3Options.value.find(o => o.id === optionId)
    if (opt) {
      const pages = (opt.pages || []).map(p => ({
        ...p,
        sections: p.sections || []
      }))
      stage3Data.value = {
        pages: pages,
        layouts: opt.layouts || []
      }
      if (stage3Data.value.pages.length) {
        currentPageId.value = stage3Data.value.pages[0].id
      }
    }
    
    // 3. 静默异步保存到后端，不阻塞 UI 交互
    authFetch(`/api/v1/projects/${projectId}/stages/3/select`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ option_id: optionId })
    }).catch(e => console.warn('后台保存失败:', e))
    
    ElMessage.success('方案已切换')
  } catch (error) {
    console.error('切换方案失败:', error)
    ElMessage.error('切换失败: ' + error.message)
  }
}

let stage3Abort: AbortController | null = null

const sendStage3Chat = async () => {
  const text = stage3ChatInput.value.trim()
  if (!text) return
  stage3ChatInput.value = ''
  stage3ChatLoading.value = true
  stage3Abort = new AbortController()
  try {
    await sseChat({
      projectId,
      stage: 3,
      message: text,
      messagesRef: stage3Messages,
      signal: stage3Abort.signal,
      onToken: () => scrollToBottom(),
      onDone: () => {
        scrollToBottom()
      },
    })
  } catch (error) {
    if (error.name !== 'AbortError') {
      ElMessage.error('聊天失败: ' + error.message)
    }
    if (stage3Messages.value[stage3Messages.value.length - 1]?.role === 'assistant'
        && !stage3Messages.value[stage3Messages.value.length - 1]?.content) {
      stage3Messages.value.pop()
    }
  } finally {
    stage3ChatLoading.value = false
    stage3Abort = null
  }
}

const normalizeSectionOrders = (pages) => {
  // 自动补全 sections 的 order 字段，按数组索引生成
  pages.forEach(page => {
    (page.sections || []).forEach((sec, idx) => {
      sec.order = idx + 1
    })
  })
  return pages
}

const saveStage3 = async () => {
  try {
    // 保存前自动补全 order 字段
    const pagesData = normalizeSectionOrders(JSON.parse(JSON.stringify(stage3Data.value.pages)))
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/3/save`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        pages: pagesData,
        layouts: stage3Data.value.layouts,
        messages: stage3Messages.value
      })
    })
    if (!res.ok) throw new Error('保存失败')
    ElMessage.success('页面结构已保存')
  } catch (error) {
    ElMessage.error('保存失败: ' + error.message)
  }
}

const addPage = () => {
  const id = 'page_' + Date.now()
  stage3Data.value.pages.push({
    id,
    name: '新页面',
    route: '/new-page',
    layout: 'default',
    sections: []
  })
  currentPageId.value = id
}

const removePage = (pageId) => {
  const idx = stage3Data.value.pages.findIndex(p => p.id === pageId)
  if (idx > -1) {
    stage3Data.value.pages.splice(idx, 1)
    if (currentPageId.value === pageId) {
      currentPageId.value = stage3Data.value.pages[0]?.id || null
    }
  }
}

const addSection = (pageId) => {
  const page = stage3Data.value.pages.find(p => p.id === pageId)
  if (!page) return
  const maxOrder = page.sections.reduce((m, s) => Math.max(m, s.order), 0)
  page.sections.push({
    id: 'sec_' + Date.now(),
    name: '新 Section',
    type: 'content',
    order: maxOrder + 1
  })
}

const removeSection = (pageId, sectionId) => {
  const page = stage3Data.value.pages.find(p => p.id === pageId)
  if (!page) return
  const idx = page.sections.findIndex(s => s.id === sectionId)
  if (idx > -1) {
    page.sections.splice(idx, 1)
    page.sections.sort((a, b) => a.order - b.order)
    page.sections.forEach((s, i) => { s.order = i + 1 })
  }
}

const moveSection = (pageId, sectionId, direction) => {
  const page = stage3Data.value.pages.find(p => p.id === pageId)
  if (!page) return
  const sorted = [...page.sections].sort((a, b) => a.order - b.order)
  const idx = sorted.findIndex(s => s.id === sectionId)
  if (idx === -1) return
  const newIdx = idx + direction
  if (newIdx < 0 || newIdx >= sorted.length) return
  const temp = sorted[idx].order
  sorted[idx].order = sorted[newIdx].order
  sorted[newIdx].order = temp
}

const confirmStage3 = async () => {
  // Logic moved to global handleStageConfirm / handleStageNext
  await saveStage3()
  ElMessage.success('页面结构已保存，请点击右上角确认')
}

const confirmStage4 = async () => {
  // 检查所有组件是否都已选择
  if (!allComponentsSelected.value) {
    ElMessage.warning('请为所有组件选择样式后再确认')
    return
  }
  try {
    // 调用后端确认接口
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/4/select`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ option_id: 'confirmed' })
    })
    if (!res.ok) throw new Error('确认失败')
    stage4SelectedOptionId.value = 'confirmed'
    stages.value[3].status = 'completed'
    ElMessage.success('组件样式已确认，请点击下一步进入 Stage 5')
  } catch (error) {
    ElMessage.error('确认失败: ' + error.message)
  }
}

// Stage 4 状态
const stage4Data = ref({ pages: [] })
const stage4Loading = ref(false)

const stage4Options = ref([])  // 兼容旧格式
const stage4Components = ref([])  // 新格式：组件列表
const stage4SelectedOptionId = ref(null)
const stage4Messages = ref([])
const stage4ChatInput = ref('')
const stage4ChatLoading = ref(false)

// 计算属性：是否所有组件都已选择
const allComponentsSelected = computed(() => {
  if (stage4Components.value.length === 0) return false
  return stage4Components.value.every(c => c.selected_option_id)
})

const editPageId4 = ref('')
const editPages4 = ref([])
const currentEditPage4 = computed(() => {
  return editPages4.value.find(p => p.id === editPageId4.value) || null
})

const currentPage4 = computed(() => {
  return stage4Data.value.pages.find(p => p.id === currentPageId.value) || null
})

const sortedSections4 = (sections) => {
  return [...(sections || [])].sort((a, b) => a.order - b.order)
}

const componentTypes = [
  { label: '标题 heading', value: 'heading' },
  { label: '文本 text', value: 'text' },
  { label: '按钮 button', value: 'button' },
  { label: '图片 image', value: 'image' },
  { label: '卡片 card', value: 'card' },
  { label: '网格 grid', value: 'grid' },
  { label: '列表 list', value: 'list' },
  { label: '表单 form', value: 'form' },
  { label: '输入框 input', value: 'input' },
  { label: '头像 avatar', value: 'avatar' },
  { label: '徽章 badge', value: 'badge' },
  { label: '分隔线 divider', value: 'divider' },
  { label: '图标 icon', value: 'icon' },
  { label: 'Hero区 hero', value: 'hero' },
  { label: '特性展示 features', value: 'features' },
  { label: '客户评价 testimonials', value: 'testimonials' },
  { label: '价格表 pricing', value: 'pricing' },
  { label: '行动号召 cta', value: 'cta' },
  { label: '常见问题 faq', value: 'faq' },
  { label: '联系信息 contact', value: 'contact' },
  { label: '社交链接 social-links', value: 'social-links' },
  { label: '版权信息 copyright', value: 'copyright' },
]

const layoutTemplates = [
  { label: '默认流式布局', value: 'default' },
  { label: '全宽背景', value: 'full-width' },
  { label: '两列布局', value: 'two-column' },
  { label: '三列布局', value: 'three-column' },
  { label: '左图右文', value: 'left-image-right-text' },
  { label: '居中紧凑', value: 'centered' },
]

const loadStage4 = async () => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/4`)
    if (res.ok) {
      const data = await res.json()
      const pages = data.output_data?.pages || []
      pages.forEach(page => {
        page.sections?.forEach(sec => {
          sec.components?.forEach(comp => {
            comp.propsJson = JSON.stringify(comp.props || {})
          })
        })
      })
      stage4Data.value = { pages }
      
      // 新格式：components（组件级选择）
      const components = data.output_data?.components || []
      if (components.length > 0) {
        stage4Components.value = components
      }
      
      // 兼容旧格式：options（整体方案）
      stage4Options.value = data.options || []
      stage4SelectedOptionId.value = data.selected_option_id || null
      stage4Messages.value = data.messages || []
      
      if (pages.length && !currentPageId.value) {
        currentPageId.value = pages[0].id
      }
      if (stage4SelectedOptionId.value && stage4Options.value.length > 0) {
        const selected = stage4Options.value.find(o => o.id === stage4SelectedOptionId.value)
        if (selected) {
          editPages4.value = selected.pages || []
          if (editPages4.value.length) {
            editPageId4.value = editPages4.value[0].id
          }
        }
      }
      if (data.status === 'completed') {
        stages.value[3].status = 'completed'
        isStageConfirmed.value = true
      }
    }
  } catch (e) {
    console.error('load stage4 error', e)
  }
}

const generateStage4 = async () => {
  stage4Loading.value = true
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/4/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || '生成失败')
    }
    const { task_id } = await res.json()
    ElMessage.info('AI 正在生成组件方案，请稍候...')
    const data = await pollTask(task_id)
    // Stage 4 返回 components 数组，不是 options
    stage4Components.value = data.components || []
    stage4SelectedOptionId.value = null
    ElMessage.success('组件方案生成完成，共 ' + (data.components?.length || 0) + ' 个组件')
    
    // 默认选中每个组件的第一个选项
    if (data.components && data.components.length > 0) {
      for (const comp of data.components) {
        if (comp.options && comp.options.length > 0) {
          // 不自动选中，让用户手动选择
        }
      }
    }
  } catch (error) {
    ElMessage.error('生成失败: ' + error.message)
  } finally {
    stage4Loading.value = false
  }
}

const selectStage4Option = async (optionId) => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/4/select`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ option_id: optionId })
    })
    if (!res.ok) throw new Error('选择失败')
    const data = await res.json()
    stage4SelectedOptionId.value = optionId
    editPages4.value = data.selected?.pages || []
    if (editPages4.value.length) {
      editPageId4.value = editPages4.value[0].id
    }
    ElMessage.success('方案已选择')
  } catch (error) {
    ElMessage.error('选择失败: ' + error.message)
  }
}

// 新增：组件级选择
const selectComponentOption = async (componentName, optionId) => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/4/select`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ component_name: componentName, option_id: optionId })
    })
    if (!res.ok) throw new Error('选择失败')
    // 更新本地状态
    const comp = stage4Components.value.find(c => c.name === componentName)
    if (comp) {
      comp.selected_option_id = optionId
    }
    ElMessage.success(`${componentName} 样式已选择`)
  } catch (error) {
    ElMessage.error('选择失败: ' + error.message)
  }
}

// 新增：预览组件样式 - 新窗口打开
const previewComponentOption = (componentName, optionId) => {
  const previewUrl = `/api/v1/projects/${projectId}/stages/4/component/${encodeURIComponent(componentName)}/preview/${optionId}`
  window.open(previewUrl, '_blank')
}

const onEditPage4Change = () => {}

let stage4Abort: AbortController | null = null

const sendStage4Chat = async () => {
  const text = stage4ChatInput.value.trim()
  if (!text) return
  stage4ChatInput.value = ''
  stage4ChatLoading.value = true
  stage4Abort = new AbortController()
  try {
    await sseChat({
      projectId,
      stage: 4,
      message: text,
      messagesRef: stage4Messages,
      signal: stage4Abort.signal,
      onToken: () => scrollToBottom(),
      onDone: () => {
        scrollToBottom()
      },
    })
  } catch (error) {
    if (error.name !== 'AbortError') {
      ElMessage.error('聊天失败: ' + error.message)
    }
    if (stage4Messages.value[stage4Messages.value.length - 1]?.role === 'assistant'
        && !stage4Messages.value[stage4Messages.value.length - 1]?.content) {
      stage4Messages.value.pop()
    }
  } finally {
    stage4ChatLoading.value = false
    stage4Abort = null
  }
}

const saveStage4 = async () => {
  try {
    // 合并 pages 和 components 数据，确保不丢失组件数据
    const payload = {
      pages: JSON.parse(JSON.stringify(stage4Data.value.pages || [])),
      components: JSON.parse(JSON.stringify(stage4Components.value || [])),
      options: JSON.parse(JSON.stringify(stage4Options.value || [])),
      selected_option_id: stage4SelectedOptionId.value || null,
      messages: JSON.parse(JSON.stringify(stage4Messages.value || [])),
    }
    payload.pages.forEach(page => {
      // 自动补全 sections 的 order 字段
      page.sections?.forEach((sec, idx) => {
        sec.order = idx + 1
        sec.components?.forEach(comp => {
          try {
            comp.props = JSON.parse(comp.propsJson || '{}')
          } catch {
            comp.props = {}
          }
          delete comp.propsJson
        })
      })
    })

    const res = await authFetch(`/api/v1/projects/${projectId}/stages/4/save`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ result: payload })
    })
    if (!res.ok) throw new Error('保存失败')
    ElMessage.success('组件配置已保存')
  } catch (error) {
    ElMessage.error('保存失败: ' + error.message)
  }
}

const addComponent = (section) => {
  if (!section.components) section.components = []
  section.components.push({
    id: 'comp_' + Date.now(),
    name: '新组件',
    type: 'text',
    props: {},
    propsJson: '{}'
  })
}

const removeComponent = (section, index) => {
  if (section.components) {
    section.components.splice(index, 1)
  }
}

const confirmStage5 = async () => {
  // Logic moved to global handleStageConfirm / handleStageNext
  await saveStage5()
  ElMessage.success('样式已保存，请点击右上角确认')
}

// Stage 5 状态
const stage5Data = ref({
  global_styles: {
    primary_color: '#3b82f6',
    secondary_color: '#64748b',
    background_color: '#ffffff',
    text_color: '#1f2937',
    heading_color: '#111827',
    font_family: 'Inter, system-ui, sans-serif',
    heading_font_family: 'Inter, system-ui, sans-serif',
    base_font_size: '16px',
    border_radius: '8px',
    section_padding_y: '80px'
  },
  pages: []
})
const stage5Loading = ref(false)

const stage5Options = ref([])
const stage5SelectedOptionId = ref(null)
const stage5Messages = ref([])
const stage5ChatInput = ref('')
const stage5ChatLoading = ref(false)
const editGlobalStyles = ref({})
const editStylePages = ref([])
const selectedStylePageIdx = ref(0)

const currentPage5 = computed(() => {
  return stage5Data.value.pages.find(p => p.id === currentPageId.value) || null
})

const loadStage5 = async () => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/5`)
    if (res.ok) {
      const data = await res.json()
      const pages = data.output_data?.pages || []
      pages.forEach(page => {
        page.sections?.forEach(sec => {
          sec.stylesJson = JSON.stringify(sec.styles || {})
          sec.components?.forEach(comp => {
            comp.stylesJson = JSON.stringify(comp.styles || {})
          })
        })
      })
      stage5Data.value = {
        global_styles: { ...stage5Data.value.global_styles, ...(data.output_data?.global_styles || {}) },
        pages
      }
      stage5Options.value = data.options || []
      stage5SelectedOptionId.value = data.selected_option_id || null
      stage5Messages.value = data.messages || []
      if (stage5SelectedOptionId.value) {
        const sel = stage5Options.value.find(o => o.id === stage5SelectedOptionId.value)
        if (sel) {
          editGlobalStyles.value = sel.global_styles || {}
          editStylePages.value = sel.pages || []
        }
      }
      if (pages.length && !currentPageId.value) {
        currentPageId.value = pages[0].id
      }
      if (data.status === 'completed') {
        stages.value[4].status = 'completed'
        isStageConfirmed.value = true
      }
    }
  } catch (e) {
    console.error('load stage5 error', e)
  }
}

const generateStage5 = async () => {
  stage5Loading.value = true
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/5/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || '生成失败')
    }
    const { task_id } = await res.json()
    ElMessage.info('正在加载预设样式方案...')
    const data = await pollTask(task_id)
    stage5Options.value = data.options || []
    stage5SelectedOptionId.value = null
    ElMessage.success('样式方案生成完成，请选择一个方案')
    
    // 自动选中第一个方案
    if (data.options && data.options.length > 0) {
      await selectStage5Option(data.options[0].id)
    }
  } catch (error) {
    ElMessage.error('生成失败: ' + error.message)
  } finally {
    stage5Loading.value = false
  }
}

const selectStage5Option = async (optionId) => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/5/select`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ option_id: optionId })
    })
    if (!res.ok) throw new Error('选择失败')
    const data = await res.json()
    stage5SelectedOptionId.value = optionId
    editGlobalStyles.value = data.selected?.global_styles || {}
    editStylePages.value = (data.selected?.pages || []).map(p => {
      p.sections?.forEach(sec => {
        sec.stylesJson = JSON.stringify(sec.styles || {})
        sec.components?.forEach(comp => {
          comp.stylesJson = JSON.stringify(comp.styles || {})
        })
      })
      return p
    })
    selectedStylePageIdx.value = 0
    ElMessage.success('方案已选择')
  } catch (error) {
    ElMessage.error('选择失败: ' + error.message)
  }
}

let stage5Abort: AbortController | null = null

const sendStage5Chat = async () => {
  const text = stage5ChatInput.value.trim()
  if (!text) return
  stage5ChatInput.value = ''
  stage5ChatLoading.value = true
  stage5Abort = new AbortController()
  try {
    await sseChat({
      projectId,
      stage: 5,
      message: text,
      messagesRef: stage5Messages,
      signal: stage5Abort.signal,
      onToken: () => scrollToBottom(),
      onDone: () => {
        scrollToBottom()
      },
    })
  } catch (error) {
    if (error.name !== 'AbortError') {
      ElMessage.error('聊天失败: ' + error.message)
    }
    if (stage5Messages.value[stage5Messages.value.length - 1]?.role === 'assistant'
        && !stage5Messages.value[stage5Messages.value.length - 1]?.content) {
      stage5Messages.value.pop()
    }
  } finally {
    stage5ChatLoading.value = false
    stage5Abort = null
  }
}

const saveStage5 = async () => {
  try {
    // 只传编辑后的核心配置，selected_option_id 放到请求顶层
    const payload = {
      global_styles: stage5Data.value.global_styles || {},
      pages: JSON.parse(JSON.stringify(stage5Data.value.pages || [])),
    }
    payload.pages.forEach(page => {
      page.sections?.forEach(sec => {
        try {
          sec.styles = JSON.parse(sec.stylesJson || '{}')
        } catch {
          sec.styles = {}
        }
        delete sec.stylesJson
        sec.components?.forEach(comp => {
          try {
            comp.styles = JSON.parse(comp.stylesJson || '{}')
          } catch {
            comp.styles = {}
          }
          delete comp.stylesJson
        })
      })
    })

    const res = await authFetch(`/api/v1/projects/${projectId}/stages/5/save`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ 
        result: payload,
        selected_option_id: stage5SelectedOptionId.value,
        messages: stage5Messages.value
      })
    })
    if (!res.ok) throw new Error('保存失败')
    ElMessage.success('样式配置已保存')
  } catch (error) {
    ElMessage.error('保存失败: ' + error.message)
  }
}

// Stage 6 状态
const interactionTypes = [
  { label: '滚动显示', value: 'scroll_reveal' },
  { label: '悬停放大', value: 'hover_scale' },
  { label: '悬停变色', value: 'hover_color' },
  { label: '点击导航', value: 'click_navigate' },
  { label: '点击滚动', value: 'click_scroll_to' },
  { label: '外链跳转', value: 'click_external' },
  { label: '表单提交', value: 'form_submit' },
  { label: '切换菜单', value: 'toggle_menu' },
  { label: '轮播自动', value: 'carousel_auto' },
  { label: '轮播导航', value: 'carousel_nav' }
]

const stage6Data = ref({ pages: [] })
const stage6Loading = ref(false)

const stage6Options = ref([])
const stage6SelectedOptionId = ref(null)
const stage6Messages = ref([])
const stage6ChatInput = ref('')
const stage6ChatLoading = ref(false)
const editPageId6 = ref('')
const editPages6 = ref([])
const currentEditPage6 = computed(() => {
  return editPages6.value.find(p => p.id === editPageId6.value) || null
})

const currentPage6 = computed(() => {
  return stage6Data.value.pages.find(p => p.id === currentPageId.value) || null
})

const loadStage6 = async () => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/6`)
    if (res.ok) {
      const data = await res.json()
      const pages = data.output_data?.pages || []
      pages.forEach(page => {
        page.sections?.forEach(sec => {
          sec.components?.forEach(comp => {
            comp.interactions?.forEach(interaction => {
              interaction.configJson = JSON.stringify(interaction.config || '{}')
              delete interaction.config
            })
          })
        })
      })
      stage6Data.value = { pages }
      stage6Options.value = data.options || []
      stage6SelectedOptionId.value = data.selected_option_id || null
      stage6Messages.value = data.messages || []
      if (stage6SelectedOptionId.value) {
        const sel = stage6Options.value.find(o => o.id === stage6SelectedOptionId.value)
        if (sel) {
          editPages6.value = sel.pages || []
          if (editPages6.value.length) {
            editPageId6.value = editPages6.value[0].id
          }
        }
      }
      if (pages.length && !currentPageId.value) {
        currentPageId.value = pages[0].id
      }
      if (data.status === 'completed') {
        stages.value[5].status = 'completed'
        isStageConfirmed.value = true
      }
    }
  } catch (e) {
    console.error('load stage6 error', e)
  }
}

const generateStage6 = async () => {
  stage6Loading.value = true
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/6/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || '生成失败')
    }
    const { task_id } = await res.json()
    ElMessage.info('AI 正在生成交互方案，请稍候...')
    const data = await pollTask(task_id)
    stage6Options.value = data.options || []
    stage6SelectedOptionId.value = null
    ElMessage.success('交互方案生成完成，请选择一个方案')
    
    // 自动选中第一个方案
    if (data.options && data.options.length > 0) {
      await selectStage6Option(data.options[0].id)
    }
  } catch (error) {
    ElMessage.error('生成失败: ' + error.message)
  } finally {
    stage6Loading.value = false
  }
}

const selectStage6Option = async (optionId) => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/6/select`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ option_id: optionId })
    })
    if (!res.ok) throw new Error('选择失败')
    const data = await res.json()
    stage6SelectedOptionId.value = optionId
    editPages6.value = (data.selected?.pages || []).map(p => {
      p.sections?.forEach(sec => {
        sec.components?.forEach(comp => {
          comp.interactions?.forEach(interaction => {
            interaction.configJson = JSON.stringify(interaction.config || '{}')
            delete interaction.config
          })
        })
      })
      return p
    })
    if (editPages6.value.length) editPageId6.value = editPages6.value[0].id
    ElMessage.success('方案已选择')
  } catch (error) {
    ElMessage.error('选择失败: ' + error.message)
  }
}

const onEditPage6Change = () => {}

let stage6Abort: AbortController | null = null

const sendStage6Chat = async () => {
  const text = stage6ChatInput.value.trim()
  if (!text) return
  stage6ChatInput.value = ''
  stage6ChatLoading.value = true
  stage6Abort = new AbortController()
  try {
    await sseChat({
      projectId,
      stage: 6,
      message: text,
      messagesRef: stage6Messages,
      signal: stage6Abort.signal,
      onToken: () => scrollToBottom(),
      onDone: () => {
        scrollToBottom()
      },
    })
  } catch (error) {
    if (error.name !== 'AbortError') {
      ElMessage.error('聊天失败: ' + error.message)
    }
    if (stage6Messages.value[stage6Messages.value.length - 1]?.role === 'assistant'
        && !stage6Messages.value[stage6Messages.value.length - 1]?.content) {
      stage6Messages.value.pop()
    }
  } finally {
    stage6ChatLoading.value = false
    stage6Abort = null
  }
}

const saveStage6 = async () => {
  try {
    // 只传编辑后的核心配置，selected_option_id 放到请求顶层
    const pages = JSON.parse(JSON.stringify(stage6Data.value.pages || []))
    pages.forEach(page => {
      page.sections?.forEach(sec => {
        sec.components?.forEach(comp => {
          comp.interactions = (comp.interactions || []).map(interaction => {
            try {
              return {
                type: interaction.type,
                config: JSON.parse(interaction.configJson || '{}')
              }
            } catch {
              return { type: interaction.type, config: {} }
            }
          })
        })
      })
    })

    const payload = { pages }

    const res = await authFetch(`/api/v1/projects/${projectId}/stages/6/save`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ 
        result: payload,
        selected_option_id: stage6SelectedOptionId.value,
        messages: stage6Messages.value
      })
    })
    if (!res.ok) throw new Error('保存失败')
    ElMessage.success('交互配置已保存')
  } catch (error) {
    ElMessage.error('保存失败: ' + error.message)
  }
}

const confirmStage6 = async () => {
  // Logic moved to global handleStageConfirm / handleStageNext
  await saveStage6()
  ElMessage.success('交互配置已保存，请点击右上角确认')
}

const addInteraction = (comp) => {
  if (!comp.interactions) comp.interactions = []
  comp.interactions.push({
    type: 'scroll_reveal',
    configJson: '{}'
  })
}

const removeInteraction = (comp, index) => {
  if (comp.interactions) {
    comp.interactions.splice(index, 1)
  }
}

// Stage 7 状态
const stage7Status = ref({
  generated: false,
  built: false,
  preview_url: null,
  generated_files: [],
  last_build_log: null
})
const stage7Loading = ref('')
const buildLog = ref('')
const deployTarget = ref('local')

// 推送仓库相关状态
const showPushPanel = ref(false)
const pushToken = ref('')
const pushRemoteUrl = ref('')
const isPushing = ref(false)
const pushLogs = ref([])

// 云端部署指南面板状态
const showCloudPanel = ref(false)

async function handlePushRepository() {
  if (!projectId) {
    ElMessage.error('项目ID缺失')
    return
  }
  isPushing.value = true
  pushLogs.value = []
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/7/push`, {
      method: 'POST',
      body: JSON.stringify({ token: pushToken.value, remote_url: pushRemoteUrl.value })
    })
    
    const data = await res.json()
    
    if (data.logs) {
      pushLogs.value = data.logs
    }
    
    if (data.success) {
      ElMessage.success(data.final_msg || '推送成功')
    } else {
      ElMessage.error(data.final_msg || data.detail || '推送过程中出现错误')
    }
  } catch (e) {
    pushLogs.value.push({ step: '异常', status: 'error', msg: e.message || String(e) })
    ElMessage.error('推送失败：' + (e.message || String(e)))
  } finally {
    isPushing.value = false
  }
}

const stage7Messages = ref([])
const stage7ChatInput = ref('')
const stage7ChatLoading = ref(false)
let stage7Abort: AbortController | null = null
const stage7AgentReply = ref('')

const resolvePreviewUrl = (url) => {
  if (!url) return null
  if (typeof window !== 'undefined') {
    return url.replace(/127\.0\.0\.1|localhost/, window.location.hostname)
  }
  return url
}

const loadStage7 = async () => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/7`)
    if (res.ok) {
      const data = await res.json()
      stage7Status.value = {
        generated: data.generated,
        built: data.built,
        preview_url: resolvePreviewUrl(data.preview_url) || null,
        generated_files: data.generated_files || [],
        last_build_log: data.last_build_log || null
      }
      stage7Messages.value = data.messages || []
      if (data.status === 'completed') {
        stages.value[6].status = 'completed'
        isStageConfirmed.value = true
      }
    }
  } catch (e) {
    console.error('load stage7 error', e)
  }
}

const generateStage7 = async () => {
  stage7Loading.value = 'generate'
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/7/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || '生成失败')
    }
    const { task_id } = await res.json()
    ElMessage.info('AI 正在生成代码，请稍候...')
    const data = await pollTask(task_id)
    stage7Status.value.generated = true
    stage7Status.value.generated_files = data.generated_files || []
    stage7AgentReply.value = data.agent_reply || ''
    ElMessage.success(data.message || '代码生成完成')
    await loadStage7()
  } catch (error) {
    ElMessage.error('生成失败: ' + error.message)
  } finally {
    stage7Loading.value = ''
  }
}

const sendStage7Chat = async () => {
  const text = stage7ChatInput.value.trim()
  if (!text) return
  stage7ChatInput.value = ''
  stage7ChatLoading.value = true
  stage7Abort = new AbortController()
  try {
    await sseChat({
      projectId,
      stage: 7,
      message: text,
      messagesRef: stage7Messages,
      signal: stage7Abort.signal,
      onToken: () => scrollToBottom(),
      onDone: () => {
        scrollToBottom()
      },
    })
  } catch (error) {
    if (error.name !== 'AbortError') {
      ElMessage.error('聊天失败: ' + error.message)
    }
    if (stage7Messages.value[stage7Messages.value.length - 1]?.role === 'assistant'
        && !stage7Messages.value[stage7Messages.value.length - 1]?.content) {
      stage7Messages.value.pop()
    }
  } finally {
    stage7ChatLoading.value = false
    stage7Abort = null
  }
}

const buildStage7 = async () => {
  stage7Loading.value = 'build'
  buildLog.value = ''
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/7/build`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || '构建失败')
    }
    const data = await res.json()
    stage7Status.value.built = data.success
    buildLog.value = data.stdout + '\n' + data.stderr
    if (data.success) {
      ElMessage.success('构建成功')
    } else {
      ElMessage.warning('构建完成但有警告')
    }
    await loadStage7()
  } catch (error) {
    ElMessage.error('构建失败: ' + error.message)
  } finally {
    stage7Loading.value = ''
  }
}

const startPreview = async () => {
  stage7Loading.value = 'preview'
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/7/preview`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || '启动失败')
    }
    const data = await res.json()
    stage7Status.value.preview_url = resolvePreviewUrl(data.url)
    ElMessage.success('预览服务器已启动')
    await loadStage7()
  } catch (error) {
    ElMessage.error('预览启动失败: ' + error.message)
  } finally {
    stage7Loading.value = ''
  }
}

const stopPreview = async () => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/7/stop-preview`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
    if (!res.ok) throw new Error('停止失败')
    stage7Status.value.preview_url = null
    ElMessage.success('预览服务器已停止')
  } catch (error) {
    ElMessage.error('停止失败: ' + error.message)
  }
}

const modifyStage7 = async () => {
  stage7Loading.value = 'modify'
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/7/modify`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ messages: stage7Messages.value })
    })
    if (!res.ok) {
      const err = await res.json()
      throw new Error(err.detail || '修改失败')
    }
    const data = await res.json()
    stage7AgentReply.value = data.reply
    ElMessage.success('本地修改完成')
    await loadStage7()
  } catch (error) {
    ElMessage.error('修改失败: ' + error.message)
  } finally {
    stage7Loading.value = ''
  }
}

const confirmStage7 = async () => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/7/save`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
    if (!res.ok) throw new Error('保存失败')
    stages.value[6].status = 'completed'
    ElMessage.success('部署配置已确认')
  } catch (error) {
    ElMessage.error('保存失败: ' + error.message)
  }
}

const downloadProject = async () => {
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}/stages/7/download`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || '下载失败')
    }
    const blob = await res.blob()
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    const filename = res.headers.get('content-disposition')?.match(/filename="?([^"]+)"?/)?.[1] || `project-${projectId.slice(0, 8)}.zip`
    a.download = filename
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    window.URL.revokeObjectURL(url)
    ElMessage.success('项目下载成功')
  } catch (error) {
    ElMessage.error('下载失败: ' + error.message)
  }
}

onMounted(() => {
  loadProject()
  loadStage1()
  loadStage2()
  loadStage3()
  loadStage4()
  loadStage5()
  loadStage6()
  loadStage7()
})
</script>

<style scoped>
/* 编辑器特定样式 */
:deep(.el-tabs__nav-wrap::after) {
  height: 1px;
}

/* Markdown 渲染样式 */
:deep(.markdown-content) {
  line-height: 1.5;
}
:deep(.markdown-content p) {
  margin: 0.25em 0;
}
:deep(.markdown-content ul),
:deep(.markdown-content ol) {
  margin: 0.25em 0;
  padding-left: 1.25em;
}
:deep(.markdown-content li) {
  margin: 0.1em 0;
}
:deep(.markdown-content code) {
  background: rgba(0, 0, 0, 0.06);
  padding: 0.1em 0.3em;
  border-radius: 3px;
  font-size: 0.85em;
  font-family: monospace;
}
:deep(.markdown-content pre) {
  background: #f5f5f5;
  padding: 0.5em;
  border-radius: 4px;
  overflow-x: auto;
  margin: 0.5em 0;
}
:deep(.markdown-content pre code) {
  background: none;
  padding: 0;
}
:deep(.markdown-content h1),
:deep(.markdown-content h2),
:deep(.markdown-content h3),
:deep(.markdown-content h4) {
  margin: 0.5em 0 0.25em;
  font-weight: 600;
  font-size: 0.9em;
}
:deep(.markdown-content blockquote) {
  border-left: 3px solid #e5e7eb;
  padding-left: 0.75em;
  margin: 0.5em 0;
  color: #6b7280;
}
:deep(.markdown-content a) {
  color: inherit;
  text-decoration: underline;
}
:deep(.markdown-content table) {
  font-size: 0.85em;
  border-collapse: collapse;
  margin: 0.5em 0;
}
:deep(.markdown-content th),
:deep(.markdown-content td) {
  border: 1px solid #e5e7eb;
  padding: 0.25em 0.5em;
}
</style>
