/**
 * End User Dashboard — status timeline + software request form.
 */
import { useState, useEffect } from 'react'
import { Loader2, CheckCircle, Circle, XCircle, Send } from 'lucide-react'
import { requestsAPI, catalogAPI } from '@/api/endpoints'
import { getStatusLabel, getErrorMessage, formatDate } from '@/utils/helpers'

// Timeline steps in order
const TIMELINE_STEPS = [
  { key: 'CREATED', label: 'Account Created', desc: 'IT Admin created your account' },
  { key: 'PENDING_HOD_APPROVAL', label: 'Awaiting HOD Approval', desc: 'Your manager is reviewing your request' },
  { key: 'PENDING_INSTALL', label: 'IT Installation Pending', desc: 'IT Help is setting up your software' },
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

      {/* Software list */}
      {request.software_requests?.length > 0 && (
        <div style={{ marginTop: '1.5rem', paddingTop: '1.5rem', borderTop: '1px solid var(--color-border)' }}>
          <p className="font-600 text-sm" style={{ marginBottom: '0.75rem' }}>Requested Software:</p>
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

function SoftwareRequestForm({ onSubmitted }) {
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
    if (selected.size === 0) { setError('Please select at least one software item.'); return }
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
        <h2 className="card-title">🖥️ Select Required Software</h2>
        <span className="badge badge-pending">{selected.size} selected</span>
      </div>
      <p style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem', marginBottom: '1.5rem' }}>
        Select the software you need for your role. Your HOD will approve the request.
      </p>

      {error && <div className="alert alert-error" style={{ marginBottom: '1rem' }}>{error}</div>}

      {Object.entries(byCategory).map(([category, items]) => (
        <div key={category} style={{ marginBottom: '1.5rem' }}>
          <p className="nav-section-label" style={{ marginBottom: '0.75rem' }}>{category}</p>
          <div className="checkbox-grid">
            {items.map(sw => (
              <label
                key={sw.id}
                className={`checkbox-item ${selected.has(sw.id) ? 'selected' : ''}`}
                htmlFor={`sw-${sw.id}`}
              >
                <input
                  type="checkbox"
                  id={`sw-${sw.id}`}
                  checked={selected.has(sw.id)}
                  onChange={() => toggle(sw.id)}
                />
                <div className="checkbox-item-info">
                  <strong>{sw.name}</strong>
                  <span>{sw.license_type} · {sw.vendor || 'N/A'}</span>
                </div>
              </label>
            ))}
          </div>
        </div>
      ))}

      <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '1.5rem' }}>
        <button
          className="btn btn-primary btn-lg"
          onClick={submit}
          disabled={submitting || selected.size === 0}
          id="submit-software-request"
        >
          {submitting ? <Loader2 size={18} /> : <Send size={18} />}
          Submit Request ({selected.size} items)
        </button>
      </div>
    </div>
  )
}

export default function UserDashboard() {
  const [request, setRequest] = useState(undefined) // undefined=loading, null=none, obj=exists
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await requestsAPI.myRequest()
      setRequest(data)
    } catch (e) {
      if (e.response?.status === 404) setRequest(null)
      else console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  if (loading) return <div className="loading-center"><div className="spinner spinner-lg" /></div>

  return (
    <div className="page-container">
      <div className="page-header">
        <h1>Welcome to IT Onboarding</h1>
        <p>Track your onboarding progress and request software below</p>
      </div>

      {request ? (
        <StatusTimeline request={request} />
      ) : (
        <div className="alert alert-info" style={{ marginBottom: '1.5rem' }}>
          👋 You haven't submitted a software request yet. Please fill in the form below!
        </div>
      )}

      {!request && <SoftwareRequestForm onSubmitted={load} />}
    </div>
  )
}
