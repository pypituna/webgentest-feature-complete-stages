<template>
  <div class="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
    <h1 class="text-2xl font-bold text-gray-900 mb-6">AI配置</h1>
    
    <el-card class="mb-6">
      <template #header>
        <div class="flex items-center">
          <span class="font-medium">大语言模型配置</span>
        </div>
      </template>
      
      <!-- 模式切换 -->
      <div class="mb-6">
        <el-radio-group v-model="configMode" size="large" class="w-full">
          <el-radio-button label="default" class="flex-1">
            <div class="flex items-center gap-2">
              <el-icon><Check /></el-icon>
              <span>使用系统默认</span>
            </div>
          </el-radio-button>
          <el-radio-button label="custom" class="flex-1">
            <div class="flex items-center gap-2">
              <el-icon><Edit /></el-icon>
              <span>自定义配置</span>
            </div>
          </el-radio-button>
        </el-radio-group>
        <p class="text-xs text-gray-500 mt-2">
          {{ configMode === 'default' 
            ? '使用系统管理员预设的 AI 模型，无需额外配置，适合大多数用户' 
            : '自行配置 API 信息，适合有私有 API Key 或需要切换模型的用户' }}
        </p>
      </div>
      
      <!-- 默认模式展示 -->
      <div v-if="configMode === 'default'" class="bg-gray-50 rounded-lg p-4 space-y-3">
        <div class="flex items-center justify-between">
          <span class="text-sm text-gray-500">Provider</span>
          <span class="text-sm font-medium text-gray-900">aiping.cn</span>
        </div>
        <div class="flex items-center justify-between">
          <span class="text-sm text-gray-500">模型</span>
          <span class="text-sm font-medium text-gray-900">Doubao-Seed-2.0-lite</span>
        </div>
        <div class="flex items-center justify-between">
          <span class="text-sm text-gray-500">Base URL</span>
          <span class="text-sm font-medium text-gray-900">https://aiping.cn/api/v1</span>
        </div>
        <div class="flex items-center justify-between">
          <span class="text-sm text-gray-500">Temperature</span>
          <span class="text-sm font-medium text-gray-900">0.7</span>
        </div>
        <el-alert type="info" :closable="false" class="mt-2">
          <template #default>
            <span class="text-xs">系统默认配置由管理员维护，您无需输入 API Key 即可使用</span>
          </template>
        </el-alert>
      </div>
      
      <!-- 自定义模式表单 -->
      <el-form v-else :model="aiConfig" label-position="top">
        <el-form-item label="API Base URL">
          <el-input 
            v-model="aiConfig.base_url" 
            placeholder="https://api.openai.com/v1"
          />
          <p class="text-xs text-gray-500 mt-1">
            支持 OpenAI 官方 API 或任何兼容的 API（如 aiping.cn、硅基流动、OneAPI 等）
          </p>
        </el-form-item>
        
        <el-form-item label="API Key">
          <!-- aiping 端点：使用内置 Key，不显示 -->
          <el-input 
            v-if="aiConfig.base_url.includes('aiping.cn')" 
            value="系统内置" 
            disabled
          />
          <!-- 其他端点：用户自己填 -->
          <el-input 
            v-else
            v-model="aiConfig.api_key" 
            type="password"
            show-password
            placeholder="sk-..."
          />
          <p class="text-xs text-gray-500 mt-1">
            {{ aiConfig.base_url.includes('aiping.cn') 
              ? 'aiping 节点已内置 API Key，无需填写' 
              : '您的 API Key 仅存储在本地浏览器，不会上传到服务器' }}
          </p>
        </el-form-item>
        
        <el-form-item label="模型">
          <el-select v-model="aiConfig.model" placeholder="选择模型" class="w-full">
            <el-option label="Kimi-K2.5" value="Kimi-K2.5" />
            <el-option label="GLM-5.1" value="GLM-5.1" />
            <el-option label="Doubao-Seed-2.0-Code" value="Doubao-Seed-2.0-Code" />
            <el-option label="Qwen3.5-Plus" value="Qwen3.5-Plus" />
            <el-option label="MiniMax-M2.7" value="MiniMax-M2.7" />
          </el-select>
          <p class="text-xs text-gray-500 mt-1">
            复杂页面建议使用 Kimi-K2.5 或 GLM-5.1，生成质量更好
          </p>
        </el-form-item>
        
        <el-form-item label="Temperature">
          <el-slider 
            v-model="aiConfig.temperature" 
            :min="0" 
            :max="2" 
            :step="0.1"
            show-input
          />
          <p class="text-xs text-gray-500 mt-1">
            控制生成内容的随机性，值越低越确定，值越高越有创意
          </p>
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" :loading="testing" @click="testConnection">
            测试连接
          </el-button>
          <el-button type="success" :loading="saving" @click="saveConfig">
            保存配置
          </el-button>
          <el-button link @click="resetCustomConfig">
            重置
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>
    
    <!-- 预设配置 -->
    <el-card v-if="configMode === 'custom'">
      <template #header>
        <div class="flex items-center justify-between">
          <span class="font-medium">快捷预设</span>
          <el-button type="primary" link @click="loadDefaultCustomConfig">
            恢复默认
          </el-button>
        </div>
      </template>
      
      <div class="space-y-4">
        <div 
          v-for="preset in presets" 
          :key="preset.name"
          class="flex items-center justify-between p-4 border rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
          @click="applyPreset(preset)"
        >
          <div>
            <h3 class="font-medium text-gray-900">{{ preset.name }}</h3>
            <p class="text-sm text-gray-500">{{ preset.description }}</p>
          </div>
          <el-button type="primary" link>
            应用
          </el-button>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, onMounted, watch } from 'vue'
import { Check, Edit } from '@element-plus/icons-vue'

definePageMeta({
  middleware: 'auth',
})

useHead({
  title: 'AI配置 - AIWebGen'
})

// 系统默认配置（只读）
const SYSTEM_DEFAULT = {
  base_url: 'https://aiping.cn/api/v1',
  api_key: '',
  model: 'Doubao-Seed-2.0-lite',
  temperature: 0.3
}

// 自定义配置的默认值
const CUSTOM_DEFAULT = {
  base_url: 'https://aiping.cn/api/v1',
  api_key: '',
  model: 'Kimi-K2.5',
  temperature: 0.3
}

// 模式: default | custom
const configMode = ref('default')

// 自定义配置
const aiConfig = reactive({ ...CUSTOM_DEFAULT })

// 状态
const testing = ref(false)
const saving = ref(false)

// 模式切换时自动保存
watch(configMode, async (newMode) => {
  saving.value = true
  try {
    await authFetch('/api/v1/settings/ai-config/', {
      method: 'PUT',
      body: JSON.stringify({
        mode: newMode,
        base_url: aiConfig.base_url,
        api_key: aiConfig.api_key,
        model: aiConfig.model,
        temperature: aiConfig.temperature
      })
    })
  } catch (e) {
    console.error('自动保存模式失败', e)
  } finally {
    saving.value = false
  }
})

// 预设配置
const presets = [
  {
    name: 'aiping.cn 默认',
    description: '使用 aiping.cn Doubao-Seed-2.0-lite 模型，性价比高',
      config: {
        base_url: 'https://aiping.cn/api/v1',
        model: 'Kimi-K2.5'
      }
  },
  {
    name: 'OpenAI 官方',
    description: '使用 OpenAI 官方 API',
    config: {
      base_url: 'https://api.openai.com/v1',
      model: 'gpt-4o'
    }
  },
  {
    name: '硅基流动',
    description: '使用硅基流动 API（国内访问更快）',
    config: {
      base_url: 'https://api.siliconflow.cn/v1',
      model: 'Qwen/Qwen2.5-72B-Instruct'
    }
  },
  {
    name: '本地 Ollama',
    description: '使用本地部署的 Ollama',
    config: {
      base_url: 'http://localhost:11434/v1',
      model: 'llama3.2'
    }
  }
]

// 页面加载时从后端读取配置 + 兼容 localStorage 回退
onMounted(async () => {
  // 1. 从后端读取配置（优先）
  try {
    const res = await authFetch('/api/v1/settings/ai-config/')
    if (res.ok) {
      const data = await res.json()
      // 明确设置模式
      configMode.value = (data.mode === 'custom') ? 'custom' : 'default'
      if (data.base_url) aiConfig.base_url = data.base_url
      if (data.model) aiConfig.model = data.model
      if (data.temperature !== undefined) aiConfig.temperature = data.temperature
      return // 后端有数据，直接返回
    }
  } catch (e) {
    console.error('加载 AI 配置失败', e)
  }

  // 2. 后端无数据或失败，回退到 localStorage
  const savedMode = localStorage.getItem('aiwebgen_ai_mode')
  if (savedMode === 'custom') {
    configMode.value = 'custom'
  }
  
  const savedCustom = localStorage.getItem('aiwebgen_ai_custom')
  if (savedCustom) {
    try {
      Object.assign(aiConfig, JSON.parse(savedCustom))
    } catch {}
  }
})

// 测试连接
const testConnection = async () => {
  testing.value = true
  try {
    const res = await authFetch('/api/v1/settings/ai-config/test', {
      method: 'POST',
      body: JSON.stringify({
        mode: configMode.value,
        base_url: aiConfig.base_url,
        api_key: aiConfig.api_key,
        model: aiConfig.model,
      })
    })
    if (!res.ok) {
      const data = await res.json()
      throw new Error(data.detail || '连接失败')
    }
    ElMessage.success('连接成功')
  } catch (error: any) {
    ElMessage.error(error.message)
  } finally {
    testing.value = false
  }
}

// 保存配置
const saveConfig = async () => {
  saving.value = true
  try {
    const res = await authFetch('/api/v1/settings/ai-config/', {
      method: 'PUT',
      body: JSON.stringify({
        mode: configMode.value,
        base_url: aiConfig.base_url,
        api_key: aiConfig.api_key,
        model: aiConfig.model,
        temperature: aiConfig.temperature
      })
    })
    if (!res.ok) throw new Error('保存失败')
    ElMessage.success('配置已保存到服务器')
  } catch (error) {
    ElMessage.error('保存失败: ' + error.message)
  } finally {
    saving.value = false
  }
}

// 应用预设
const applyPreset = (preset) => {
  aiConfig.base_url = preset.config.base_url
  aiConfig.model = preset.config.model
  ElMessage.success(`已应用预设: ${preset.name}`)
}

// 恢复自定义默认值
const loadDefaultCustomConfig = () => {
  Object.assign(aiConfig, CUSTOM_DEFAULT)
  ElMessage.success('已恢复默认自定义配置')
}

// 重置自定义配置
const resetCustomConfig = () => {
  Object.assign(aiConfig, CUSTOM_DEFAULT)
  ElMessage.success('已恢复默认配置')
}
</script>
