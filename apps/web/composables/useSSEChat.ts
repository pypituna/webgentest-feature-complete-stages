/**
 * useSSEChat - SSE 流式聊天 composable
 *
 * 使用方式：
 *   const { send, messages, loading, error, abort } = useSSEChat(projectId, stage)
 *   send('你好')
 */

import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getToken } from '~/utils/auth'

export function useSSEChat(projectId: string, stage: number) {
  const messages = ref<Array<{ role: string; content: string }>>([])
  const loading = ref(false)
  const error = ref<string | null>(null)
  let abortController: AbortController | null = null

  const send = async (message: string, imageBase64?: string | null) => {
    if (!message.trim() && !imageBase64) {
      ElMessage.warning('请输入内容')
      return
    }

    loading.value = true
    error.value = null
    abortController = new AbortController()

    // 立即把用户消息加到消息列表
    messages.value.push({ role: 'user', content: message })

    // 创建一个空的 AI 回复占位，后续流式追加
    const aiMsgIndex = messages.value.length
    messages.value.push({ role: 'assistant', content: '' })

    try {
      const token = getToken()
      const res = await fetch(
        `/api/v1/sse/chat?project_id=${projectId}&stage=${stage}`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
          },
          body: JSON.stringify({
            message: message || '请分析这张图片',
            image_base64: imageBase64 || null,
          }),
          signal: abortController.signal,
        }
      )

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}))
        throw new Error(errData.detail || `HTTP ${res.status}`)
      }

      const reader = res.body!.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })

        // 按行分割 SSE 事件
        const lines = buffer.split('\n')
        buffer = lines.pop() || '' // 保留最后一行（可能不完整）

        let currentEvent = 'token'
        for (const line of lines) {
          if (line.startsWith('event:')) {
            currentEvent = line.slice(6).trim()
          } else if (line.startsWith('data:')) {
            const dataStr = line.slice(5).trim()
            if (!dataStr) continue

            try {
              const data = JSON.parse(dataStr)

              if (currentEvent === 'token') {
                // 追加 token 到 AI 回复
                messages.value[aiMsgIndex].content += data.content
              } else if (currentEvent === 'done') {
                // 流式完成，替换为完整消息列表
                messages.value = data.messages || messages.value
              } else if (currentEvent === 'error') {
                error.value = data.detail || '未知错误'
              }
            } catch {
              // JSON 解析失败，忽略
            }
          }
        }
      }
    } catch (e: any) {
      if (e.name === 'AbortError') return
      error.value = e.message || '请求失败'
      ElMessage.error('流式聊天失败: ' + error.value)
      // 移除失败的 AI 消息
      if (messages.value[aiMsgIndex]?.role === 'assistant' && !messages.value[aiMsgIndex].content) {
        messages.value.splice(aiMsgIndex, 1)
      }
    } finally {
      loading.value = false
      abortController = null
    }
  }

  const abort = () => {
    abortController?.abort()
  }

  return { send, messages, loading, error, abort }
}
