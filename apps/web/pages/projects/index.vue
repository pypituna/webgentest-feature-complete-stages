<template>
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
    <!-- 页面标题 -->
    <div class="md:flex md:items-center md:justify-between">
      <div class="flex-1 min-w-0">
        <h2 class="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
          我的项目
        </h2>
      </div>
      <div class="mt-4 flex md:mt-0 md:ml-4 items-center gap-3">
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
        <button
          type="button"
          class="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500"
          @click="showCreateModal = true"
        >
          <svg class="-ml-1 mr-2 h-5 w-5" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
            <path fill-rule="evenodd" d="M10 3a1 1 0 011 1v5h5a1 1 0 110 2h-5v5a1 1 0 11-2 0v-5H4a1 1 0 110-2h5V4a1 1 0 011-1z" clip-rule="evenodd" />
          </svg>
          新建项目
        </button>
      </div>
    </div>

    <!-- 项目列表 -->
    <div class="mt-8">
      <!-- 空状态 -->
      <div v-if="projects.length === 0" class="text-center py-16 bg-white rounded-lg border border-gray-200">
        <svg class="mx-auto h-12 w-12 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
        </svg>
        <h3 class="mt-2 text-sm font-medium text-gray-900">暂无项目</h3>
        <p class="mt-1 text-sm text-gray-500">开始创建你的第一个AI生成网站项目吧</p>
        <div class="mt-6">
          <button
            type="button"
            class="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500"
            @click="showCreateModal = true"
          >
            <svg class="-ml-1 mr-2 h-5 w-5" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
              <path fill-rule="evenodd" d="M10 3a1 1 0 011 1v5h5a1 1 0 110 2h-5v5a1 1 0 11-2 0v-5H4a1 1 0 110-2h5V4a1 1 0 011-1z" clip-rule="evenodd" />
            </svg>
            新建项目
          </button>
        </div>
      </div>

      <!-- 项目卡片列表 -->
      <div v-else class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <div
          v-for="project in projects"
          :key="project.id"
          class="bg-white overflow-hidden shadow rounded-lg hover:shadow-md transition-shadow cursor-pointer group relative"
          @click="navigateToEditor(project.id)"
        >
          <!-- 删除按钮（hover 显示） -->
          <button
            class="absolute top-3 right-3 p-1.5 rounded-full bg-white/80 hover:bg-red-100 text-gray-400 hover:text-red-500 shadow-sm opacity-0 group-hover:opacity-100 transition-all z-10"
            @click.stop="confirmDelete(project)"
            title="删除项目"
          >
            <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
            </svg>
          </button>
          <div class="px-4 py-5 sm:p-6">
            <div class="flex items-center">
              <div class="flex-shrink-0">
                <div class="h-12 w-12 rounded-lg bg-primary-100 flex items-center justify-center">
                  <svg class="h-6 w-6 text-primary-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                  </svg>
                </div>
              </div>
              <div class="ml-4">
                <h3 class="text-lg font-medium text-gray-900">{{ project.name }}</h3>
                <p class="text-sm text-gray-500">{{ project.description || '暂无描述' }}</p>
              </div>
            </div>
            <div class="mt-4">
              <div class="flex items-center justify-between text-sm">
                <span class="text-gray-500">当前阶段: {{ getCurrentStageLabel(project.current_stage) }}</span>
                <span :class="[
                  'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium',
                  project.status === 'active' ? 'bg-green-100 text-green-800' : project.status === 'draft' ? 'bg-yellow-100 text-yellow-800' : 'bg-gray-100 text-gray-800'
                ]">
                  {{ project.status === 'active' ? '进行中' : project.status === 'draft' ? '草稿' : '已归档' }}
                </span>
              </div>
              <p class="mt-2 text-xs text-gray-400">
                创建于 {{ formatDate(project.created_at) }}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 快速开始：热门模板 -->
    <div class="mt-12 pt-8 border-t border-gray-200">
      <div class="flex items-center justify-between mb-6">
        <div>
          <h2 class="text-xl font-bold text-gray-900">热门模板，一键开始</h2>
          <p class="text-sm text-gray-500 mt-1">选择模板快速生成，再按需微调</p>
        </div>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <div v-for="tpl in templates" :key="tpl.id" 
             @click="useTemplate(tpl)"
             class="group bg-white rounded-xl border border-gray-200 hover:border-primary-300 hover:shadow-lg transition-all cursor-pointer overflow-hidden">
          <!-- 模板预览图占位 -->
          <div class="h-32 bg-gradient-to-br from-gray-100 to-gray-200 flex items-center justify-center group-hover:from-primary-50 group-hover:to-primary-100 transition-colors">
            <span class="text-4xl">{{ tpl.icon }}</span>
          </div>
          <!-- 模板信息 -->
          <div class="p-4">
            <h3 class="font-semibold text-gray-900 group-hover:text-primary-600 transition-colors">{{ tpl.name }}</h3>
            <p class="text-xs text-gray-500 mt-1 leading-relaxed">{{ tpl.desc }}</p>
          </div>
        </div>
      </div>
    </div>

    <!-- 创建项目弹窗 -->
    <el-dialog
      v-model="showCreateModal"
      title="新建项目"
      width="500px"
    >
      <el-form :model="newProject" label-position="top">
        <el-form-item label="项目名称">
          <el-input v-model="newProject.name" placeholder="输入项目名称" />
        </el-form-item>
        <el-form-item label="项目描述">
          <el-input
            v-model="newProject.description"
            type="textarea"
            :rows="newProject.description.length > 50 ? 6 : 3"
            placeholder="简要描述你的项目（可选，AI 将据此生成）"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateModal = false">取消</el-button>
        <el-button type="primary" @click="createProject" :loading="creating">
          创建
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getUser, logout, authFetch } from '~/utils/auth'

definePageMeta({
  title: '我的项目 - AIWebGen'
})

const currentUser = ref(getUser())

const handleLogout = () => {
  logout()
  window.location.href = '/login'
}

const projects = ref([])
const loading = ref(false)

// 创建项目弹窗
const showCreateModal = ref(false)
const creating = ref(false)
const newProject = reactive({
  name: '',
  description: ''
})

const stageMap = ['需求分析', '技术栈选型', '页面结构', '组件选择', '样式生成', '交互逻辑', '部署配置']

const getCurrentStageLabel = (currentStage) => {
  // current_stage 范围 0-7；7 表示已完成 Stage 7，显示最后一个阶段
  const index = Math.min(currentStage, stageMap.length - 1)
  return stageMap[index] || '未知阶段'
}

// 加载项目列表
const loadProjects = async () => {
  loading.value = true
  try {
    const res = await authFetch('/api/v1/projects/')
    if (!res.ok) throw new Error('获取项目列表失败')
    projects.value = await res.json()
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

// 格式化日期
const formatDate = (date) => {
  return new Date(date).toLocaleDateString('zh-CN')
}

// 创建项目
const createProject = async () => {
  if (!newProject.name.trim()) {
    ElMessage.warning('请输入项目名称')
    return
  }

  creating.value = true
  try {
    const res = await authFetch('/api/v1/projects/', {
      method: 'POST',
      body: JSON.stringify({
        name: newProject.name,
        description: newProject.description
      })
    })

    if (!res.ok) throw new Error('创建失败')
    const project = await res.json()

    ElMessage.success('项目创建成功')
    showCreateModal.value = false
    newProject.name = ''
    newProject.description = ''

    // 刷新列表并跳转
    await loadProjects()
    navigateToEditor(project.id)
  } catch (error) {
    ElMessage.error('创建失败: ' + error.message)
  } finally {
    creating.value = false
  }
}

// 模板数据
const templates = [
  { id: 'blog', name: '个人博客', icon: '✍️', desc: '文章列表、详情页、关于我、极简阅读体验', prompt: '生成一个现代极简风格的个人博客网站，包含首页文章列表、文章详情页（支持 Markdown 排版）、关于我页面。设计干净清爽，以内容阅读为主。' },
  { id: 'corporate', name: '企业官网', icon: '🏢', desc: '产品展示、服务介绍、团队风采、联系我们', prompt: '生成一个专业的企业官网，包含首页 Banner 展示、核心业务介绍、产品/服务展示、客户案例、团队介绍和联系表单。风格商务大气，稳重可信赖。' },
  { id: 'portfolio', name: '作品集', icon: '🎨', desc: '作品网格展示、详情弹窗、个人简介', prompt: '生成一个创意作品集网站，使用瀑布流或网格布局展示设计作品，点击可查看大图详情，包含个人简介和联系方式。风格时尚前卫，突出视觉冲击力。' },
  { id: 'ecommerce', name: '电商网站', icon: '🛒', desc: '商品列表、购物车、结算页、分类导航', prompt: '生成一个电商网站前台，包含商品分类导航、商品列表页、商品详情弹窗、购物车侧边栏和简单的结算页。风格现代电商标准，清晰引导购买。' },
]

// 使用模板
const useTemplate = (tpl) => {
  newProject.name = tpl.name
  // 填入高质量 Prompt 作为项目描述，AI 将据此生成
  newProject.description = tpl.prompt
  showCreateModal.value = true
}

// 跳转到编辑器
const navigateToEditor = (projectId) => {
  navigateTo(`/projects/${projectId}/editor`)
}

// 删除确认
const confirmDelete = async (project) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除项目「${project.name}」吗？此操作不可恢复。`,
      '删除确认',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning',
        confirmButtonClass: 'el-button--danger',
      }
    )
    // 用户确认后执行删除
    await deleteProject(project.id)
  } catch {
    // 用户取消，不做任何操作
  }
}

// 删除项目
const deleting = ref(false)
const deleteProject = async (projectId) => {
  deleting.value = true
  try {
    const res = await authFetch(`/api/v1/projects/${projectId}`, {
      method: 'DELETE'
    })
    if (!res.ok) {
      const data = await res.json()
      throw new Error(data.detail || '删除失败')
    }
    ElMessage.success('项目已删除')
    // 从列表中移除
    projects.value = projects.value.filter(p => p.id !== projectId)
  } catch (error) {
    ElMessage.error('删除失败: ' + error.message)
  } finally {
    deleting.value = false
  }
}

onMounted(() => {
  loadProjects()
})
</script>
