/**
 * useAuth - 全局认证状态
 */
import { ref, computed } from 'vue'

interface AuthUser {
  id: string
  username: string
  email?: string
}

const _user = ref<AuthUser | null>(null)
const _token = ref<string | null>(null)

// 初始化（客户端）
if (process.client) {
  const stored = localStorage.getItem('token')
  const storedUser = localStorage.getItem('user')
  if (stored) {
    _token.value = stored
    _user.value = storedUser ? JSON.parse(storedUser) : null
  }
}

export function useAuth() {
  const isLoggedIn = computed(() => !!_token.value)

  const login = (token: string, user: AuthUser) => {
    _token.value = token
    _user.value = user
    localStorage.setItem('token', token)
    localStorage.setItem('user', JSON.stringify(user))
  }

  const logout = () => {
    _token.value = null
    _user.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  const getToken = () => _token.value

  return {
    user: _user,
    isLoggedIn,
    login,
    logout,
    getToken,
  }
}
