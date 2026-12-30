// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  devtools: { enabled: true },
  
  modules: [
    '@nuxtjs/tailwindcss',
    '@element-plus/nuxt',
    '@pinia/nuxt'
  ],
  
  css: ['~/assets/css/main.css'],
  
  devServer: {
    port: 3000
  },
  
  // 开发代理配置 - 使用 Vite server.proxy 转发 /api/v1 到后端
  vite: {
    server: {
      proxy: {
        '/api/v1': {
          target: 'http://127.0.0.1:8000',
          changeOrigin: true,
        }
      }
    }
  },

  runtimeConfig: {
    // 客户端可访问的公开配置
    public: {
      apiBase: '/api'
    }
  }
})
