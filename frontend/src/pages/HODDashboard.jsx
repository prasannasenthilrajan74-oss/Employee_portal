/**
 * HOD Dashboard — pending approvals with approve/reject actions.
 */
import { useState, useEffect } from 'react'
import { CheckCircle, XCircle, ChevronDown, Loader2 } from 'lucide-react'
import { requestsAPI } from '@/api/endpoints'
import { formatDate, getStatusBadgeClass, getStatusLabel, getErrorMessage } from '@/utils/helpers'

function ApproveRejectModal({ request, action, onClose, onDone }) {
  const [notes, setNotes] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const submit = async () => {
    setLoading(true)
    try {
      if (action === 'approve') {
        await requestsAPI.approve(request.id, notes)
      } else {
        await requestsAPI.reject(request.id, notes)
      }
      onDone()
    } catch (e) {
      setError(getErrorMessage(e))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={e => e.stopPropagation()}>
        <h2 className="modal-title">
          {action === 'approve' ? '✅ Approve Request' : '❌ Reject Request'}
        </h2>
        <p style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem', marginBottom: '1rem' }}>
          Request #{request.id} — <strong>{request.user_name}</strong> ({request.user_emp_id})
        </p>
        {error && <div className="alert alert-error" style={{ marginBottom: '1rem' }}>{error}</div>}
        <div className="form-group">
          <label className="form-label">Notes (optional)</label>
          <textarea
            className="form-input"
            rows={3}
            placeholder="Add any notes for the team..."
            value={notes}
            onChange={e => setNotes(e.target.value)}
          />
        </div>
        <div className="modal-actions">
          <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
          <button
            className={`btn ${action === 'approve' ? 'btn-success' : 'btn-danger'}`}
            onClick={submit}
            disabled={loading}
          >
            {loading ? <Loader2 size={16} /> : action === 'approve' ? <CheckCircle size={16} /> : <XCircle size={16} />}
            {action === 'approve' ? 'Approve' : 'Reject'}
          </button>
        </div>
      </div>
    </div>
  )
}

export default function HODDashboard() {
  const [pending, setPending] = useState([])
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)
  const [modal, setModal] = useState(null) // { request, action }

  const load = async () => {
    setLoading(true)
    try {
      const [p, h] = await Promise.all([requestsAPI.pendingApproval(), requestsAPI.history()])
      setPending(p.data.results ?? p.data)
      setHistory(h.data.results ?? h.data)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  if (loading) return <div className="loading-center"><div className="spinner spinner-lg" /></div>

  return (
    <div className="page-container">
      <div className="page-header">
        <h1>HOD Dashboard</h1>
        <p>Review and approve onboarding software requests from your team</p>
      </div>

      {/* Pending */}
      <div className="card" style={{ marginBottom: '2rem' }}>
        <div className="card-header">
          <h2 className="card-title">
            ⏳ Pending Approvals
            {pending.length > 0 && (
              <span className="badge badge-pending" style={{ marginLeft: '0.5rem' }}>{pending.length}</span>
            )}
          </h2>
        </div>

        {pending.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--color-text-muted)' }}>
            <CheckCircle size={48} style={{ margin: '0 auto 1rem', opacity: 0.3 }} />
            <p>No pending approvals — you're all caught up!</p>
          </div>
        ) : (
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Employee</th>
                  <th>Department</th>
                  <th>Software</th>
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
                    <td>
                      <span className="badge badge-install">{req.software_count} items</span>
                    </td>
                    <td>{formatDate(req.created_at)}</td>
                    <td>
                      <div className="flex gap-2">
                        <button
                          className="btn btn-success btn-sm"
                          id={`approve-btn-${req.id}`}
                          onClick={() => setModal({ request: req, action: 'approve' })}
                        >
                          <CheckCircle size={13} /> Approve
                        </button>
                        <button
                          className="btn btn-danger btn-sm"
                          id={`reject-btn-${req.id}`}
                          onClick={() => setModal({ request: req, action: 'reject' })}
                        >
                          <XCircle size={13} /> Reject
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* History */}
      <div className="card">
        <h2 className="card-title" style={{ marginBottom: '1rem' }}>📋 Approval History</h2>
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th>Employee</th>
                <th>Status</th>
                <th>Submitted</th>
                <th>HOD Action</th>
              </tr>
            </thead>
            <tbody>
              {history.map(req => (
                <tr key={req.id}>
                  <td><code style={{ color: 'var(--color-accent)' }}>#{req.id}</code></td>
                  <td>{req.user_name}</td>
                  <td><span className={getStatusBadgeClass(req.status)}>{getStatusLabel(req.status)}</span></td>
                  <td>{formatDate(req.created_at)}</td>
                  <td>{formatDate(req.hod_approval_date)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {modal && (
        <ApproveRejectModal
          request={modal.request}
          action={modal.action}
          onClose={() => setModal(null)}
          onDone={() => { setModal(null); load() }}
        />
      )}
    </div>
  )
}
