import { useEffect, useRef, useState } from 'react'
import { askQuestion } from './api.js'
import Answer from './components/Answer.jsx'

const EXAMPLES = [
  'Why is CNC-02 vibrating?',
  'Which machines raised the most alarms last week?',
  'How do I set up the HX-450?',
  'Has the oil temperature fault on IMM-01 happened before? What fixed it?',
]

const EMPTY_ANSWER = { role: 'assistant', text: '', steps: [], tables: [], charts: [], sources: [], loading: true }

// Returns the new version of the answer after one live update.
function applyEvent(answer, event) {
  switch (event.type) {
    case 'step': return { ...answer, steps: [...answer.steps, event] }
    case 'token': return { ...answer, text: answer.text + event.text }
    case 'reset': return { ...answer, text: '' }
    case 'table': return { ...answer, tables: [...answer.tables, event] }
    case 'chart': return { ...answer, charts: [...answer.charts, event] }
    case 'sources': return { ...answer, sources: event.sources }
    case 'warning': return { ...answer, warning: event.text }
    case 'error': return { ...answer, error: event.text }
    case 'done': return { ...answer, loading: false, requestId: event.request_id }
    default: return answer
  }
}

export default function App() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const bottom = useRef(null)

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages])

  const updateLast = (change) =>
    setMessages((all) => [...all.slice(0, -1), change(all[all.length - 1])])

  async function ask(question) {
    if (!question.trim() || busy) return
    const history = messages.filter((m) => m.text).slice(-6).map(({ role, text }) => ({ role, text }))
    setMessages((all) => [...all, { role: 'user', text: question }, EMPTY_ANSWER])
    setInput('')
    setBusy(true)
    try {
      await askQuestion(question, history, (event) => updateLast((a) => applyEvent(a, event)))
    } catch (error) {
      updateLast((a) => ({ ...a, loading: false, error: error.message }))
    }
    setBusy(false)
  }

  return (
    <div className="app">
      <header>
        <h1>Plant Knowledge Assistant</h1>
        <p>Ask about machines, alarms, maintenance and manuals. Sample data, current as of 13 Dec 2026.</p>
      </header>

      <main>
        {messages.length === 0 && (
          <div className="examples">
            {EXAMPLES.map((example) => (
              <button key={example} onClick={() => ask(example)}>{example}</button>
            ))}
          </div>
        )}
        {messages.map((message, i) =>
          message.role === 'user'
            ? <div key={i} className="question">{message.text}</div>
            : <Answer key={i} answer={message} />,
        )}
        <div ref={bottom} />
      </main>

      <form onSubmit={(e) => { e.preventDefault(); ask(input) }}>
        <input
          aria-label="Your question"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question about the plant"
          maxLength={1000}
        />
        <button disabled={busy || !input.trim()}>{busy ? 'Working...' : 'Ask'}</button>
      </form>
    </div>
  )
}
