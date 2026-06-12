/**
 * Audit Logs page — IT Admin only.
 * Filterable table with CSV export.
 */
import { useState, useEffect } from 'react'
import { Search, Download, Filter, Calendar } from 'lucide-react'
import { auditAPI } from '@/api/endpoints'
import { formatDate, getErrorMessage, downloadBlob } from '@/utils/helpers'

export default function AuditLogsPage() {
  const [logs, setLogs] = useState([])
  const [count, setCount] = useState(0)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [exporting, setExporting] = useState(false)
  const [filters, setFilters] = useState({
    date_from: '',
    date_to: '',
    action: '',
    user_id: '',
  })

  const fetchLogs = async () => {
    setLoading(true)
    try {
      const params = { page, ...Object.fromEntries(Object.entries(filters).filter(([, v]) => v)) }
      const { data } = await auditAPI.list(params)
      setLogs(data.results ?? data)
      setCount(data.count ?? data.length)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchLogs() }, [page, filters])

  const handleExport = async () => {
    setExporting(true)
    try {
      const params = Object.fromEntries(Object.entries(filters).filter(([, v]) => v))
      const { data } = await auditAPI.exportCSV(params)
      downloadBlob(data, `audit_logs_${new Date().toISOString().slice(0, 10)}.csv`)
    } catch (e) {
      alert(getErrorMessage(e))
    } finally {
      setExporting(false)
    }
  }

  const totalPages = Math.ceil(count / 20)

  return (
    <div className="page-container">
      <div className="page-header">
        <div className="flex items-center justify-between">
          <div>
            <h1>Audit Logs</h1>
            <p>Track all system activity and state changes</p>
          </div>
          <button
            className="btn btn-ghost"
            onClick={handleExport}
            disabled={exporting}
            id="export-csv-btn"
          >
            <Download size={16} /> {exporting ? 'Exporting…' : 'Export CSV'}
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="card" style={{ marginBottom: '1.5rem' }}>
        <p className="chart-title"><Filter size={16} /> Filters</p>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: '1rem' }}>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">From Date</label>
            <input
              type="date"
              className="form-input"
              value={filters.date_from}
              onChange={e => { setFilters(p => ({ ...p, date_from: e.target.value })); setPage(1) }}
              id="filter-date-from"
            />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">To Date</label>
            <input
              type="date"
              className="form-input"
              value={filters.date_to}
              onChange={e => { setFilters(p => ({ ...p, date_to: e.target.value })); setPage(1) }}
              id="filter-date-to"
            />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">Action</label>
            <input
              className="form-input"
              placeholder="e.g. CREATE_USER"
              value={filters.action}
              onChange={e => { setFilters(p => ({ ...p, action: e.target.value })); setPage(1) }}
              id="filter-action"
            />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">User ID</label>
            <input
              type="number"
              className="form-input"
              placeholder="User ID number"
              value={filters.user_id}
              onChange={e => { setFilters(p => ({ ...p, user_id: e.target.value })); setPage(1) }}
              id="filter-user-id"
            />
          </div>
        </div>
      </div>

      {/* Table */}
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Activity Log <span className="text-muted text-sm">({count} entries)</span></h2>
        </div>
        {loading ? (
          <div className="loading-center" style={{ minHeight: '200px' }}>
            <div className="spinner" />
          </div>
        ) : (
          <>
            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th>Timestamp</th>
                    <th>User</th>
                    <th>Emp ID</th>
                    <th>Action</th>
                    <th>Resource</th>
                    <th>ID</th>
                    <th>IP Address</th>
                  </tr>
                </thead>
                <tbody>
                  {logs.map(log => (
                    <tr key={log.id}>
                      <td style={{ whiteSpace: 'nowrap' }}>{formatDate(log.timestamp)}</td>
                      <td>{log.user_name ?? '—'}</td>
                      <td><code style={{ color: 'var(--color-accent)' }}>{log.user_emp_id ?? '—'}</code></td>
                      <td>
                        <span style={{
                          fontSize: '0.7rem', fontWeight: 600, fontFamily: 'monospace',
                          color: log.action.startsWith('DELETE') ? 'var(--color-danger)' :
                                 log.action.startsWith('CREATE') ? 'var(--color-success)' : 'var(--color-warning)',
                        }}>
                          {log.action}
                        </span>
                      </td>
                      <td>{log.resource_type}</td>
                      <td>{log.resource_id || '—'}</td>
                      <td>{log.ip_address ?? '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="pagination">
                <button className="page-btn" onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}>←</button>
                {Array.from({ length: Math.min(7, totalPages) }, (_, i) => {
                  const p = i + 1
                  return (
                    <button key={p} className={`page-btn ${p === page ? 'active' : ''}`} onClick={() => setPage(p)}>{p}</button>
                  )
                })}
                <button className="page-btn" onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages}>→</button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
