<template>
  <div class="min-h-screen flex flex-col lg:flex-row bg-white">
    
    <!-- 左侧：内容区域 (一屏显示，垂直居中) -->
    <div class="hidden lg:flex flex-[1.2] bg-white flex-col justify-center overflow-hidden">
      
      <!-- 内容容器：左右收窄 (max-w-3xl)，增加上下间距，整体更修长 -->
      <div class="max-w-3xl w-full mx-auto pl-12 pr-8">
        
        <!-- 顶部组合：Logo/Badge + 主标题 -->
        <div class="flex items-start gap-6 mb-5">
          
          <!-- 左侧：Logo 与 Badge 堆叠 -->
          <div class="flex flex-col gap-2 shrink-0 pt-1">
            <div class="flex items-center gap-3">
              <div class="w-10 h-10 bg-primary-600 rounded-xl flex items-center justify-center text-white text-xl font-bold shadow-lg shadow-primary-200">
                AI
              </div>
              <span class="text-2xl font-normal text-gray-900 tracking-tight">WebGen</span>
            </div>
            <span class="text-[11px] font-bold tracking-wider text-blue-600 bg-blue-50 border border-blue-100 px-2 py-1 rounded uppercase w-fit">
              Human-AI Collaboration
            </span>
          </div>
          
          <!-- 右侧：两行主标题 (紧跟 Logo) -->
          <div class="flex flex-col gap-0.5 pt-1">
            <h1 class="text-2xl font-bold text-gray-800 leading-tight">
              从灵感到代码
            </h1>
            <h2 class="text-2xl font-bold text-primary-600 leading-tight">
              全程人机协作
            </h2>
          </div>
        </div>

        <!-- 描述文字 -->
        <p class="text-[15px] text-gray-600 mb-12 leading-relaxed max-w-lg font-medium">
          拒绝"一键生成"的黑盒。全程由你主导决策，AI 负责高效执行，交付真正可维护的前端源码。
        </p>

        <!-- 7 阶段工作流标题 -->
        <h3 class="text-sm font-bold text-gray-400 uppercase tracking-widest mb-8">
          AIWebGen 将开发拆解为 7 阶段的核心工作流
        </h3>

        <!-- 7 阶段网格 (加大行间距) -->
        <div class="grid grid-cols-4 gap-x-10 gap-y-7">
          <div v-for="stage in stages" :key="stage.num" class="group">
            <div class="flex items-start gap-2.5 mb-1">
              <span class="w-6 h-6 flex items-center justify-center rounded-lg bg-blue-50 text-primary-600 text-xs font-bold shrink-0 mt-0.5">
                {{ stage.num }}
              </span>
              <span class="text-sm font-bold text-gray-900 group-hover:text-primary-600 transition-colors leading-tight pt-0.5">
                {{ stage.title }}
              </span>
            </div>
            <p class="text-xs text-gray-500 leading-relaxed pl-8">
              {{ stage.desc }}
            </p>
          </div>
        </div>

      </div>
    </div>

    <!-- 移动端头部 (仅在手机显示) -->
    <div class="lg:hidden p-6 bg-white border-b">
       <div class="flex items-center gap-2 mb-2">
          <div class="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center text-white text-sm font-bold">AI</div>
          <span class="text-xl font-bold text-gray-900">WebGen</span>
       </div>
       <h1 class="text-2xl font-bold text-primary-600">全程人机协作</h1>
    </div>

    <!-- 右侧：登录卡片 (大幅加宽灰色背景，登录 UI 保持原尺寸严格居中) -->
    <div class="hidden lg:flex lg:w-[650px] bg-gray-50 border-l border-gray-200 flex-col items-center justify-center shrink-0 sticky top-0 h-screen">
      
      <!-- 恢复登录卡片原始宽度 (384px)，确保在宽灰色背景中精致居中 -->
      <div class="w-full max-w-sm">
        
        <!-- 登录卡片容器 (上下拉长，增加垂直内边距) -->
        <div class="bg-white rounded-2xl shadow-xl py-16 px-8 border border-gray-100">
          <div class="text-center mb-6">
            <h2 class="text-2xl font-bold text-gray-900">欢迎回来</h2>
            <p class="text-sm text-gray-500 mt-2">登录以继续你的创作之旅</p>
          </div>

          <!-- 登录表单 -->
          <form @submit.prevent="handleLogin" class="space-y-4">
            <div>
              <label class="block text-xs font-medium text-gray-500 mb-1 ml-1">用户名</label>
              <input v-model="username" type="text" required placeholder="请输入用户名"
                     class="w-full px-4 py-2.5 rounded-lg border border-gray-200 focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none transition bg-gray-50 focus:bg-white text-sm" />
            </div>
            
            <div>
              <label class="block text-xs font-medium text-gray-500 mb-1 ml-1">密码</label>
              <input v-model="password" type="password" required placeholder="请输入密码"
                     class="w-full px-4 py-2.5 rounded-lg border border-gray-200 focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none transition bg-gray-50 focus:bg-white text-sm" />
            </div>

            <div class="flex items-center justify-between text-xs text-gray-500 px-1">
              <label class="flex items-center gap-1.5 cursor-pointer hover:text-gray-700">
                <input type="checkbox" v-model="rememberMe" class="rounded border-gray-300 text-primary-600 focus:ring-primary-500 scale-90" />
                <span>30天免登录</span>
              </label>
              <a href="#" class="text-primary-600 hover:text-primary-700">忘记密码?</a>
            </div>

            <button type="submit" :disabled="loading"
                    class="w-full py-2.5 px-4 bg-primary-600 hover:bg-primary-700 text-white font-semibold rounded-lg shadow-md transition disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 text-sm mt-2">
              <svg v-if="loading" class="animate-spin h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              {{ loading ? '登录中...' : '登 录' }}
            </button>

            <p v-if="error" class="text-red-500 text-xs text-center">{{ error }}</p>
          </form>

          <div class="mt-4 text-center">
            <p class="text-xs text-gray-500">
              还没有账号? 
              <NuxtLink to="/register" class="text-primary-600 font-semibold hover:text-primary-700">注册新账号</NuxtLink>
            </p>
          </div>
        </div>

        <div class="mt-6 text-center">
          <p class="text-[10px] text-gray-400">登录即表示同意我们的</p>
          <div class="flex items-center justify-center gap-1 mt-0.5 text-[10px] text-gray-400">
            <a href="#" class="hover:text-gray-600">服务条款</a>
            <span>和</span>
            <a href="#" class="hover:text-gray-600">隐私政策</a>
          </div>
        </div>
      </div>
    </div>

  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

// 禁用全局 default 布局，让首页全屏显示
definePageMeta({
  layout: false
})

const username = ref('')
const password = ref('')
const rememberMe = ref(false)
const loading = ref(false)
const error = ref('')

useHead({
  title: 'AIWebGen - AI 驱动的网站生成器'
})

// 已登录自动跳转到项目列表
onMounted(() => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('token')
    if (token) {
      navigateTo('/projects')
    }
  }
})

const stages = [
  { num: 1, title: '需求分析', desc: '通过对话解析你的想法，提取结构化需求与功能列表。' },
  { num: 2, title: '技术栈选型', desc: 'AI 根据需求智能推荐最适合的前端框架与组件库。' },
  { num: 3, title: '页面结构', desc: '生成站点地图、路由结构以及基础页面布局框架。' },
  { num: 4, title: '组件布局', desc: '为每个页面设计详细的组件层级与空间排布。' },
  { num: 5, title: '样式配色', desc: '自动生成设计系统，包括主题色、字体与 Tailwind 配置。' },
  { num: 6, title: '交互逻辑', desc: '编写点击、滑动、表单验证等交互事件与动画效果。' },
  { num: 7, title: '部署配置', desc: '一键生成完整代码工程，支持本地预览与云端部署。' },
]

async function handleLogin() {
  if (!username.value || !password.value) return
  
  loading.value = true
  error.value = ''
  
  try {
    const response = await fetch('/api/v1/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: username.value,
        password: password.value,
        remember_me: rememberMe.value
      })
    })

    const data = await response.json()
    
    if (!response.ok) {
      throw new Error(data.detail || '登录失败')
    }

    // 保存 token
    localStorage.setItem('token', data.access_token)
    if (data.user) {
      localStorage.setItem('user', JSON.stringify(data.user))
    }

    // 跳转
    navigateTo('/projects', { replace: true })
  } catch (e: any) {
    error.value = e.message || '网络异常，请重试'
  } finally {
    loading.value = false
  }
}
</script>
