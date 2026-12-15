import { useState } from 'react'
import Markdown from 'react-markdown'
import { sendFeedback } from '../api.js'
import Chart, { chartFromTable } from './Chart.jsx'
import DataTable from './DataTable.jsx'

// One reply: what the agents are doing, the answer, then the data and sources behind it.
export default function Answer({ answer }) {
  const [feedback, setFeedback] = useState(null)
  const { steps, text, charts, tables, sources, loading, error, warning, requestId } = answer
  const autoCharts = charts.length ? [] : tables.map(chartFromTable).filter(Boolean)

  function rate(helpful) {
    setFeedback(helpful)
    sendFeedback(requestId, helpful)
  }

  return (
    <article className="answer">
      {steps.length > 0 && (
        <ol className="steps">
          {steps.map((step, i) => (
            <li key={i} className={loading && i === steps.length - 1 ? 'active' : ''}>
              <b>{step.agent}</b> {step.text}
            </li>
          ))}
        </ol>
      )}

      {/* Links and images from the model are not shown, so they cannot leak data. */}
      <Markdown disallowedElements={['a', 'img']} unwrapDisallowed>{text}</Markdown>
      {loading && !text && <p className="muted">Working on it...</p>}
      {warning && <p className="warning">{warning}</p>}
      {error && <p className="error" role="alert">{error}</p>}

      {[...charts, ...autoCharts].length > 0 && (
        <div className="charts">
          {[...charts, ...autoCharts].map((chart, i) => <Chart key={i} {...chart} />)}
        </div>
      )}

      {tables.map((table, i) => <DataTable key={i} {...table} />)}

      {sources.length > 0 && (
        <details>
          <summary>Sources ({sources.length})</summary>
          {sources.map((source) => (
            <details key={source.id} className="source">
              <summary>[{source.id}] {source.title}</summary>
              <pre>{source.content}</pre>
            </details>
          ))}
        </details>
      )}

      {!loading && requestId && !error && (
        <div className="feedback">
          {feedback === null ? (
            <>
              <button onClick={() => rate(true)}>Helpful</button>
              <button onClick={() => rate(false)}>Not helpful</button>
            </>
          ) : <span className="muted">Thanks, your feedback was saved.</span>}
        </div>
      )}
    </article>
  )
}
