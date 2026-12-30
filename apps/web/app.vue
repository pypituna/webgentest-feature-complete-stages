<template>
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
</template>

<script setup>
// 全局认证检查（客户端 hydrate 后执行）
onMounted(() => {
  if (typeof window === 'undefined') return
  
  const token = localStorage.getItem('token')
  const path = window.location.pathname
  const publicPages = ['/', '/login', '/register']
  
  if (publicPages.includes(path)) return
  
  if (!token) {
    window.location.replace('/login')
  }
})
</script>
