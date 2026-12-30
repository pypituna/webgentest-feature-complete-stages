/**
 * Auth middleware - 保护需要登录的页面
 * 注：全局认证由 auth.global.ts 统一处理，此处仅作为备用
 */
export default defineNuxtRouteMiddleware((to, from) => {
  if (process.client) {
    const token = localStorage.getItem('token')
    if (!token) {
      return navigateTo('/login')
    }
  }
})
