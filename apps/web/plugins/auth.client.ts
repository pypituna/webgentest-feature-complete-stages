/**
 * 全局认证插件 - 客户端路由拦截
 * 作用：替代 auth.global.ts 全局中间件（Nuxt 3 某些版本下 .global.ts 不可靠）
 */
export default defineNuxtPlugin(() => {
  const router = useRouter()

  const publicPages = ['/', '/login', '/register']

  const checkAuth = (path: string) => {
    const token = localStorage.getItem('token')
    const isPublicPage = publicPages.includes(path)

    // 已登录用户访问登录页，跳转到项目页
    if (token && path === '/login') {
      window.location.replace('/projects')
      return false
    }

    // 公开页面放行
    if (isPublicPage) {
      return true
    }

    // 非公开页面需要认证
    if (!token) {
      window.location.replace('/login')
      return false
    }

    return true
  }

  // 初始检查（直接访问 URL 时，强制页面刷新导航）
  const currentPath = window.location.pathname
  checkAuth(currentPath)

  // 路由变化检查（单页应用内导航时）
  router.beforeEach((to, _from, next) => {
    const token = localStorage.getItem('token')
    const isPublicPage = publicPages.includes(to.path)

    if (isPublicPage) {
      if (token && to.path === '/login') {
        return next('/projects')
      }
      return next()
    }

    if (!token) {
      return next('/login')
    }

    next()
  })
})
