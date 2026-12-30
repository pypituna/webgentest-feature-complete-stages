<template>
  <div></div>
</template>

<script setup lang="ts">
// 登录功能已迁移至首页右侧，此处直接重定向
onMounted(() => {
  navigateTo('/', { replace: true })
})
</script>
