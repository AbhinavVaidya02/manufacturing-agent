import { Bar, BarChart, CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

// Turn a query result into a chart when it is "one label and one number".
export function chartFromTable({ title, columns, rows }) {
  if (rows.length < 2 || rows.length > 40) return null
  const numeric = columns.map((_, c) => rows.every((row) => typeof row[c] === 'number'))
  const numberColumns = columns.map((_, c) => c).filter((c) => numeric[c])
  if (numeric[0] || numberColumns.length !== 1) return null

  const y = numberColumns[0]
  const isTime = /^\d{4}-\d{2}-\d{2}/.test(String(rows[0][0]))
  const points = rows.map((row) => ({ x: String(row[0]), y: row[y] }))
  if (isTime) points.sort((a, b) => a.x.localeCompare(b.x))
  // Repeated labels would mean several series: leave those as a table.
  if (new Set(points.map((p) => p.x)).size !== points.length) return null

  return { title: `${title}: ${columns[y].replaceAll('_', ' ')}`, points, kind: isTime ? 'line' : 'bar' }
}

export default function Chart({ title, points, unit = '', limit = null, kind = 'line' }) {
  const Frame = kind === 'bar' ? BarChart : LineChart
  const short = (x) => (/^\d{4}-/.test(x) ? x.slice(5) : x)

  return (
    <figure className="chart">
      <figcaption>
        {title.replaceAll('_', ' ')}{unit && ` (${unit})`}
        {limit !== null && <span className="muted"> · dashed line: warning limit {limit}</span>}
      </figcaption>
      <ResponsiveContainer width="100%" height={200}>
        <Frame data={points} margin={{ top: 8, right: 12, bottom: 0, left: -8 }}>
          <CartesianGrid stroke="var(--grid)" vertical={false} />
          <XAxis dataKey="x" tickFormatter={short} tick={{ fill: 'var(--muted)', fontSize: 12 }} stroke="var(--grid)" />
          <YAxis
            tick={{ fill: 'var(--muted)', fontSize: 12 }}
            stroke="var(--grid)"
            // Bars start at zero; lines zoom to the data but always include the limit.
            domain={kind === 'bar' ? [0, 'auto'] : [
              (min) => Math.floor(Math.min(min, limit ?? min) * 0.95),
              (max) => Math.ceil(Math.max(max, limit ?? max) * 1.05),
            ]}
          />
          <Tooltip contentStyle={{ background: 'var(--panel)', border: '1px solid var(--grid)', color: 'var(--ink)' }} />
          {limit !== null && <ReferenceLine y={limit} stroke="var(--limit)" strokeDasharray="6 4" />}
          {kind === 'bar'
            ? <Bar dataKey="y" name="value" fill="var(--series)" radius={[4, 4, 0, 0]} maxBarSize={40} isAnimationActive={false} />
            : <Line dataKey="y" name="value" stroke="var(--series)" strokeWidth={2} dot={false} isAnimationActive={false} />}
        </Frame>
      </ResponsiveContainer>
    </figure>
  )
}
