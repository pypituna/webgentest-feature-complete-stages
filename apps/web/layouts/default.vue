<template>
  <div class="min-h-screen bg-gray-50">
    <!-- 顶部导航 -->
    <header class="bg-white border-b border-gray-200">
      <div class="px-4 sm:px-6 lg:px-8">
        <div class="flex justify-between h-16">
          <!-- Logo -->
          <div class="flex items-center">
            <NuxtLink to="/" class="flex items-center gap-2">
              <div class="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center">
                <span class="text-white font-bold text-sm">AI</span>
              </div>
              <span class="text-xl font-semibold text-gray-900">WebGen</span>
            </NuxtLink>
          </div>
          
          <!-- 右侧导航 -->
          <div class="flex items-center gap-4">
            <NuxtLink 
              to="/projects" 
              class="text-gray-600 hover:text-gray-900 px-3 py-2 rounded-md text-sm font-medium"
              active-class="text-primary-600 bg-primary-50"
            >
              项目
            </NuxtLink>
            <NuxtLink 
              to="/settings" 
              class="text-gray-600 hover:text-gray-900 px-3 py-2 rounded-md text-sm font-medium"
              active-class="text-primary-600 bg-primary-50"
            >
              设置
            </NuxtLink>
          </div>
        </div>
      </div>
    </header>
    
    <!-- 主内容区 -->
    <main>
      <slot />
    </main>
  </div>
</template>
