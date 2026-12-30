/**
 * 认证工具函数
 */

export function getToken(): string | null {
  if (import.meta.client) {
    return localStorage.getItem('token')
  }
  return null
}

export function getUser(): any {
  if (import.meta.client) {
    const userStr = localStorage.getItem('user')
    if (userStr) {
      try {
        return JSON.parse(userStr)
      } catch {
        return null
      }
    }
  }
  return null
}

export function logout() {
  if (import.meta.client) {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }
}

/**
 * 带认证的 fetch 封装
 * 自动附加 Authorization 头，401 自动清除 token 并跳转登录
 */
export async function authFetch(url: string, options: RequestInit = {}): Promise<Response> {
  const token = getToken()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> || {}),
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const response = await fetch(url, {
    ...options,
    headers,
  })

  // 401 表示 token 过期或无效，自动登出
  if (response.status === 401 && import.meta.client) {
    logout()
    window.location.href = '/login'
  }

  return response
}
