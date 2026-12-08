/**
 * End User Dashboard — status timeline + application request form.
 */
import { useState, useEffect } from 'react'
import { Loader2, CheckCircle, Send, Plus, ChevronRight } from 'lucide-react'
import { requestsAPI, catalogAPI } from '@/api/endpoints'
import { getStatusLabel, getStatusBadgeClass, getErrorMessage, formatDate } from '@/utils/helpers'

// Timeline steps in order
const TIMELINE_STEPS = [
  { key: 'CREATED', label: 'Account Created', desc: 'IT Admin created your account' },
  { key: 'PENDING_HOD_APPROVAL', label: 'Awaiting HOD Approval', desc: 'Your manager is reviewing your request' },
  { key: 'PENDING_INSTALL', label: 'IT Installation Pending', desc: 'IT Help is setting up your applications' },
  { key: 'COMPLETED', label: 'Setup Complete', desc: 'Your workstation is ready!' },
]

const STATUS_ORDER = ['CREATED', 'PENDING_HOD_APPROVAL', 'PENDING_INSTALL', 'COMPLETED']

function StatusTimeline({ request }) {
  const currentIdx = STATUS_ORDER.indexOf(request.status)
  const isRejected = request.status === 'REJECTED'

  return (
    <div className="card" style={{ marginBottom: '2rem' }}>
      <h2 className="card-title" style={{ marginBottom: '1.5rem' }}>
        📋 Onboarding Status
      </h2>

      {isRejected && (
        <div className="alert alert-error" style={{ marginBottom: '1.5rem' }}>
          ❌ Your request was rejected by your HOD. Please contact HR or your manager.
        </div>
      )}

      <div className="timeline">
        {TIMELINE_STEPS.map((step, idx) => {
          const isDone = !isRejected && currentIdx > idx
          const isActive = !isRejected && currentIdx === idx
          return (
            <div key={step.key} className="timeline-item">
              <div className={`timeline-dot ${isDone ? 'done' : isActive ? 'active' : ''}`}>
                {isDone && <CheckCircle size={12} color="white" />}
              </div>
              <div className="timeline-content">
                <h3 style={{ color: isDone ? 'var(--color-success)' : isActive ? 'var(--color-primary-light)' : 'var(--color-text-muted)' }}>
                  {step.label}
                </h3>
                <p>{step.desc}</p>
              </div>
            </div>
          )
        })}
      </div>

      {/* Applications list */}
      {request.software_requests?.length > 0 && (
        <div style={{ marginTop: '1.5rem', paddingTop: '1.5rem', borderTop: '1px solid var(--color-border)' }}>
          <p className="font-600 text-sm" style={{ marginBottom: '0.75rem' }}>Requested Applications:</p>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
            {request.software_requests.map(sw => (
              <span key={sw.id} className={`badge ${sw.status === 'INSTALLED' ? 'badge-approved' : sw.status === 'REJECTED' ? 'badge-rejected' : 'badge-pending'}`}>
                {sw.status === 'INSTALLED' && '✓ '}
                {sw.status === 'REJECTED' && '✗ '}
                {sw.software_name}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function ApplicationRequestForm({ installedIds = [], pendingIds = [], onSubmitted }) {
  const [catalog, setCatalog] = useState([])
  const [selected, setSelected] = useState(new Set())
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    setLoading(true)
    catalogAPI.list()
      .then(res => setCatalog(res.data.results ?? res.data))
      .catch(e => setError(getErrorMessage(e)))
      .finally(() => setLoading(false))
  }, [])

  const toggle = (id) => {
    setSelected(prev => {
      const next = new Set(prev)
      next.has(id) ? next.delete(id) : next.add(id)
      return next
    })
  }

  const submit = async () => {
    if (selected.size === 0) { setError('Please select at least one application item.'); return }
    setSubmitting(true)
    setError('')
    try {
      await requestsAPI.submit({ software_ids: Array.from(selected) })
      onSubmitted()
    } catch (e) {
      setError(getErrorMessage(e))
    } finally {
      setSubmitting(false)
    }
  }

  // Group by category
  const byCategory = catalog.reduce((acc, sw) => {
    acc[sw.category] = acc[sw.category] ?? []
    acc[sw.category].push(sw)
    return acc
  }, {})

  if (loading) return <div className="loading-center"><div className="spinner" /></div>

  return (
    <div className="card">
      <div className="card-header">
        <h2 className="card-title">🖥️ Select Required Applications</h2>
        <span className="badge badge-pending">{selected.size} selected</span>
      </div>
      <p style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem', marginBottom: '1.5rem' }}>
        Select the applications you need for your role. Your HOD will approve the request.
      </p>

      {error && <div className="alert alert-error" style={{ marginBottom: '1rem' }}>{error}</div>}

      {Object.entries(byCategory).map(([category, items]) => (
        <div key={category} style={{ marginBottom: '1.5rem' }}>
          <p className="nav-section-label" style={{ marginBottom: '0.75rem' }}>{category}</p>
          <div className="checkbox-grid">
            {items.map(sw => {
              const isInstalled = installedIds.includes(sw.id)
              const isPending = pendingIds.includes(sw.id)
              const isDisabled = isInstalled || isPending

              return (
                <label
                  key={sw.id}
                  className={`checkbox-item ${selected.has(sw.id) ? 'selected' : ''} ${isDisabled ? 'disabled' : ''}`}
                  htmlFor={`sw-${sw.id}`}
                  style={{ display: 'flex', position: 'relative' }}
                >
                  <input
                    type="checkbox"
                    id={`sw-${sw.id}`}
                    checked={selected.has(sw.id)}
                    onChange={() => {
                      if (!isDisabled) {
                        toggle(sw.id)
                      }
                    }}
                    disabled={isDisabled}
                  />
                  <div className="checkbox-item-info" style={{ flexGrow: 1 }}>
                    <div style={{ display: 'flex', justifycontent: 'space-between', alignItems: 'center', width: '100%' }}>
                      <strong>{sw.name}</strong>
                      {isInstalled && <span className="badge badge-approved" style={{ fontSize: '0.7rem', padding: '2px 6px' }}>Installed</span>}
                      {isPending && <span className="badge badge-pending" style={{ fontSize: '0.7rem', padding: '2px 6px' }}>Requested</span>}
                    </div>
                    <span>{sw.license_type} · {sw.vendor || 'N/A'}</span>
                  </div>
                </label>
              )
            })}
          </div>
        </div>
      ))}

      <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '1.5rem' }}>
        <button
          className="btn btn-primary btn-lg"
          onClick={submit}
          disabled={submitting || selected.size === 0}
          id="submit-application-request"
        >
          {submitting ? <Loader2 size={18} /> : <Send size={18} />}
          Submit Request ({selected.size} items)
        </button>
      </div>
    </div>
  )
}

export default function UserDashboard() {
  const [requests, setRequests] = useState([])
  const [selectedRequest, setSelectedRequest] = useState(null)
  const [loading, setLoading] = useState(true)
  const [fetchingDetail, setFetchingDetail] = useState(false)
  const [showForm, setShowForm] = useState(false)
  const [userStatus, setUserStatus] = useState({ installed: [], pending: [] })

  const loadRequests = async (selectLatest = true) => {
    setLoading(true)
    try {
      const { data } = await requestsAPI.myRequests()
      const reqList = data.results ?? data
      setRequests(reqList)
      
      if (reqList.length > 0) {
        if (selectLatest) {
          await selectRequest(reqList[0].id)
        }
      } else {
        setShowForm(true)
      }

      // Fetch user application status in parallel
      const statusRes = await requestsAPI.userSoftwareStatus()
      setUserStatus(statusRes.data)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  const selectRequest = async (id) => {
    setFetchingDetail(true)
    try {
      const res = await requestsAPI.getById(id)
      setSelectedRequest(res.data)
      setShowForm(false)
    } catch (e) {
      console.error(e)
    } finally {
      setFetchingDetail(false)
    }
  }

  useEffect(() => {
    loadRequests()
  }, [])

  if (loading) return <div className="loading-center"><div className="spinner spinner-lg" /></div>

  return (
    <div className="page-container">
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1>Welcome to IT Onboarding</h1>
          <p>Track your onboarding progress and request applications below</p>
        </div>
        {requests.length > 0 && (
          <button
            className={`btn ${showForm ? 'btn-ghost' : 'btn-primary'}`}
            onClick={() => setShowForm(!showForm)}
            style={{ display: 'flex', alignItems: 'center', gap: '8px' }}
          >
            {showForm ? 'Cancel' : <Plus size={16} />}
            {showForm ? 'View My Requests' : 'New Request'}
          </button>
        )}
      </div>

      {/* Requests History List */}
      {requests.length > 0 && !showForm && (
        <div className="card" style={{ marginBottom: '2rem' }}>
          <div className="card-header">
            <h2 className="card-title">📋 Your Onboarding Requests</h2>
          </div>

          <div className="table-container" style={{ marginTop: '1rem' }}>
            <table>
              <thead>
                <tr>
                  <th>Request ID</th>
                  <th>Submitted Date</th>
                  <th>Application Count</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {requests.map(req => {
                  const isSelected = selectedRequest?.id === req.id
                  return (
                    <tr key={req.id} style={{ background: isSelected ? 'rgba(59, 130, 246, 0.05)' : '' }}>
                      <td><code style={{ color: 'var(--color-accent)' }}>#{req.id}</code></td>
                      <td>{formatDate(req.created_at)}</td>
                      <td>{req.software_count} items</td>
                      <td>
                        <span className={getStatusBadgeClass(req.status)}>{getStatusLabel(req.status)}</span>
                      </td>
                      <td>
                        <button
                          className={`btn btn-sm ${isSelected ? 'btn-primary' : 'btn-ghost'}`}
                          onClick={() => selectRequest(req.id)}
                          style={{ display: 'flex', alignItems: 'center', gap: '4px' }}
                        >
                          View Progress <ChevronRight size={12} />
                        </button>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Assigned Applications Card */}
      {!showForm && userStatus.installed && userStatus.installed.length > 0 && (
        <div className="card" style={{ marginBottom: '2rem' }}>
          <div className="card-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h2 className="card-title">🛡️ Assigned Applications</h2>
            <span className="badge badge-approved" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
              <CheckCircle size={12} /> {userStatus.installed.length} Active
            </span>
          </div>
          <p style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem', marginBottom: '1.25rem' }}>
            The following applications are assigned and active on your system:
          </p>
          <div className="checkbox-grid">
            {userStatus.installed.map(sw => (
              <div
                key={sw.id}
                className="checkbox-item"
                style={{
                  cursor: 'default',
                  borderColor: 'rgba(34, 197, 94, 0.2)',
                  background: 'rgba(34, 197, 94, 0.03)',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '12px'
                }}
              >
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    width: '24px',
                    height: '24px',
                    borderRadius: '50%',
                    backgroundColor: 'rgba(34, 197, 94, 0.1)',
                    color: 'var(--color-success)',
                    flexShrink: 0
                  }}
                >
                  ✓
                </div>
                <div className="checkbox-item-info">
                  <strong>{sw.name}</strong>
                  <span>{sw.category}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Selected Request Detail */}
      {selectedRequest && !showForm && (
        <>
          {fetchingDetail ? (
            <div className="loading-center"><div className="spinner" /></div>
          ) : (
            <StatusTimeline request={selectedRequest} />
          )}
        </>
      )}

      {/* Form to submit new request */}
      {showForm && (
        <ApplicationRequestForm
          installedIds={userStatus.installed.map(sw => sw.id)}
          pendingIds={userStatus.pending}
          onSubmitted={async () => {
            await loadRequests(true)
            setShowForm(false)
          }}
        />
      )}
    </div>
  )
}
