/**
 * IT Help Dashboard — pending installations with complete/software-status actions.
 */
import { useState, useEffect } from 'react'
import { Package, CheckCircle, Loader2 } from 'lucide-react'
import { requestsAPI } from '@/api/endpoints'
import { formatDate, getStatusBadgeClass, getStatusLabel, getErrorMessage } from '@/utils/helpers'

function ApplicationStatusModal({ request, onClose, onDone }) {
  const [statuses, setStatuses] = useState(
    Object.fromEntries(request.software_requests.map(s => [s.id, s.status]))
  )
  const [loading, setLoading] = useState(false)
  const [completing, setCompleting] = useState(false)
  const [error, setError] = useState('')

  const updateStatus = async (swId, newStatus) => {
    setLoading(true)
    try {
      await requestsAPI.updateSoftwareStatus(request.id, swId, newStatus)
      setStatuses(p => ({ ...p, [swId]: newStatus }))
    } catch (e) {
      setError(getErrorMessage(e))
    } finally {
      setLoading(false)
    }
  }

  const completeAll = async () => {
    setCompleting(true)
    try {
      await requestsAPI.completeInstall(request.id)
      onDone()
    } catch (e) {
      setError(getErrorMessage(e))
    } finally {
      setCompleting(false)
    }
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" style={{ maxWidth: '620px' }} onClick={e => e.stopPropagation()}>
        <h2 className="modal-title">Installation: #{request.id}</h2>
        <p style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem', marginBottom: '1.5rem' }}>
          {request.user_name} ({request.user_emp_id}) — {request.user_department}
        </p>

        {error && <div className="alert alert-error" style={{ marginBottom: '1rem' }}>{error}</div>}

        <div style={{
          display: 'flex',
          flexDirection: 'column',
          gap: '0.75rem',
          marginBottom: '1.5rem',
          maxHeight: '400px',
          overflowY: 'auto',
          paddingRight: '0.5rem',
        }}>
          {request.software_requests?.map(sw => (
            <div key={sw.id} style={{
              display: 'flex', alignItems: 'center', justifyContent: 'space-between',
              padding: '0.75rem 1rem', background: 'var(--color-surface-raised)',
              borderRadius: 'var(--radius-md)', border: '1px solid var(--color-border)',
            }}>
              <div>
                <p className="font-600 text-sm">{sw.software_name}</p>
                <p className="text-xs text-muted">{sw.category}</p>
              </div>
              <div className="flex gap-2">
                <button
                  className={`btn btn-sm ${statuses[sw.id] === 'INSTALLED' ? 'btn-success' : 'btn-ghost'}`}
                  onClick={() => updateStatus(sw.id, 'INSTALLED')}
                  disabled={loading}
                  id={`install-sw-${sw.id}`}
                >
                  <CheckCircle size={13} /> Install
                </button>
                <button
                  className={`btn btn-sm ${statuses[sw.id] === 'REJECTED' ? 'btn-danger' : 'btn-ghost'}`}
                  onClick={() => updateStatus(sw.id, 'REJECTED')}
                  disabled={loading}
                >
                  Skip
                </button>
              </div>
            </div>
          ))}
        </div>

        <div className="modal-actions">
          <button className="btn btn-ghost" onClick={onClose}>Close</button>
          <button
            className="btn btn-success"
            onClick={completeAll}
            disabled={completing}
            id={`complete-install-${request.id}`}
          >
            {completing ? <Loader2 size={16} /> : <CheckCircle size={16} />}
            Mark All Complete
          </button>
        </div>
      </div>
    </div>
  )
}

export default function ITHelpDashboard() {
  const [pending, setPending] = useState([])
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState(null)

  const load = async () => {
    setLoading(true)
    try {
      const res = await requestsAPI.pendingInstall()
      setPending(res.data.results ?? res.data)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  const openRequest = async (req) => {
    const { data } = await requestsAPI.getById(req.id)
    setSelected(data)
  }

  useEffect(() => { load() }, [])

  if (loading) return <div className="loading-center"><div className="spinner spinner-lg" /></div>

  return (
    <div className="page-container">
      <div className="page-header">
        <h1>IT Help Dashboard</h1>
        <p>Pending application installation tasks</p>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">
            📦 Pending Installations
            {pending.length > 0 && (
              <span className="badge badge-install" style={{ marginLeft: '0.5rem' }}>{pending.length}</span>
            )}
          </h2>
        </div>

        {pending.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--color-text-muted)' }}>
            <Package size={48} style={{ margin: '0 auto 1rem', opacity: 0.3 }} />
            <p>No pending installations. Great job! 🎉</p>
          </div>
        ) : (
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Employee</th>
                  <th>Department</th>
                  <th>Application Items</th>
                  <th>HOD Approved</th>
                  <th>Submitted</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {pending.map(req => (
                  <tr key={req.id}>
                    <td><code style={{ color: 'var(--color-accent)' }}>#{req.id}</code></td>
                    <td>
                      <div>
                        <p className="font-600">{req.user_name}</p>
                        <p className="text-xs text-muted">{req.user_emp_id}</p>
                      </div>
                    </td>
                    <td>{req.user_department || '—'}</td>
                    <td><span className="badge badge-install">{req.software_count} items</span></td>
                    <td>{formatDate(req.hod_approval_date)}</td>
                    <td>{formatDate(req.created_at)}</td>
                    <td>
                      <button
                        className="btn btn-primary btn-sm"
                        id={`manage-install-${req.id}`}
                        onClick={() => openRequest(req)}
                      >
                        <Package size={13} /> Manage
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {selected && (
        <ApplicationStatusModal
          request={selected}
          onClose={() => setSelected(null)}
          onDone={() => { setSelected(null); load() }}
        />
      )}
    </div>
  )
}
