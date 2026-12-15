export default function DataTable({ title, columns, rows, sql }) {
  return (
    <details>
      <summary>{title} ({rows.length} {rows.length === 1 ? 'row' : 'rows'})</summary>
      <div className="scroll">
        <table>
          <thead>
            <tr>{columns.map((column) => <th key={column}>{column.replaceAll('_', ' ')}</th>)}</tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={i}>{row.map((value, c) => <td key={c}>{value ?? '-'}</td>)}</tr>
            ))}
          </tbody>
        </table>
      </div>
      <details className="source">
        <summary>SQL used</summary>
        <pre>{sql}</pre>
      </details>
    </details>
  )
}
