// Talking to the backend.

// Empty in local development (Vite proxies /api). On Vercel set VITE_API_URL to the Render URL.
const API_URL = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

// Send a question and call onEvent for every live update the agents send.
export async function askQuestion(question, history, onEvent) {
  const response = await fetch(`${API_URL}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, history }),
  })
  if (!response.ok) throw new Error(`The server returned ${response.status}`)

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let finished = false

  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })

    // Messages are separated by a blank line. The last part may be incomplete.
    const parts = buffer.split('\n\n')
    buffer = parts.pop()
    for (const part of parts) {
      if (!part.startsWith('data: ')) continue
      const event = JSON.parse(part.slice(6))
      if (event.type === 'done') finished = true
      onEvent(event)
    }
  }
  if (!finished) throw new Error('The connection closed before the answer was complete')
}

export function sendFeedback(requestId, helpful) {
  return fetch(`${API_URL}/api/feedback`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ request_id: requestId, helpful }),
  })
}
