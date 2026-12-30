/**
 * sseChat - SSE 流式聊天辅助函数
 *
 * 用法:
 *   await sseChat({
 *     projectId, stage, message, imageBase64,
 *     messagesRef: chatHistory,
 *     onToken: (token) => { // 打字机效果
 *   })
 */

import { getToken } from './auth'

export interface SSEChatOptions {
  projectId: string
  stage: number
  message: string
  imageBase64?: string | null
  messagesRef: { value: Array<{ role: string; content: any }> }
  onToken?: (token: string) => void
  onDone?: (messages: Array<{ role: string; content: any }>) => void
  onError?: (error: string) => void
  signal?: AbortSignal
}

export async function sseChat(options: SSEChatOptions): Promise<void> {
  const { projectId, stage, message, imageBase64, messagesRef, onToken, onDone, onError } = options

  // 先把用户消息加进去
  messagesRef.value.push({ role: 'user', content: message })

  // 创建空的 AI 回复占位
  const aiMsgIndex = messagesRef.value.length
  messagesRef.value.push({ role: 'assistant', content: '' })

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
      signal: options.signal,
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

    const lines = buffer.split('\n')
    buffer = lines.pop() || ''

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
            messagesRef.value[aiMsgIndex].content += data.content
            onToken?.(data.content)
          } else if (currentEvent === 'done') {
            messagesRef.value = data.messages || messagesRef.value
            onDone?.(messagesRef.value)
          } else if (currentEvent === 'error') {
            onError?.(data.detail || '未知错误')
          }
        } catch {
          // JSON 解析失败，忽略
        }
      }
    }
  }
}
