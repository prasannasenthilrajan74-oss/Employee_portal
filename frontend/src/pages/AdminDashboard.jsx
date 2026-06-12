/**
 * IT Admin Dashboard:
 * - Stats cards
 * - Software usage bar chart
 * - Request status pie chart
 * - User table with create/delete
 */
import { useState, useEffect } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from 'recharts'
import { Plus, Trash2, Users, FileText, CheckCircle, AlertCircle, Loader2 } from 'lucide-react'
import { dashboardAPI, usersAPI } from '@/api/endpoints'
import { getErrorMessage, formatDate } from '@/utils/helpers'

const COLORS = ['#6366f1', '#06b6d4', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6']

function StatCard({ label, value, color, icon: Icon }) {
  return (
    <div className="stat-card" style={{ '--stat-color': color, '--stat-bg': `${color}22` }}>
      <div className="stat-icon">
        <Icon size={20} color={color} />
      </div>
      <div className="stat-value">{value ?? '—'}</div>
      <div className="stat-label">{label}</div>
    </div>
  )
}

function CreateUserModal({ users = [], onClose, onCreated }) {
  const [form, setForm] = useState({ name: '', email: '', role: 'END_USER', department: '', hod: '' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  const hodUsers = users.filter(u => u.role === 'HOD' && u.is_active)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const payload = { ...form }
      if (payload.role !== 'END_USER' || !payload.hod) {
        delete payload.hod
      }
      const { data } = await usersAPI.create(payload)
      setResult(data)
      onCreated()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h2 className="modal-title">Create New User</h2>
        <p style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem', marginBottom: '1.5rem' }}>
          An account will be created and credentials emailed automatically.
        </p>

        {result ? (
          <div>
            <div className="alert alert-success" style={{ marginBottom: '1rem' }}>
              ✓ User <strong>{result.name}</strong> created successfully!
            </div>
            <div className="card" style={{ background: 'var(--color-surface-raised)', marginBottom: '1rem' }}>
              <p className="text-sm"><strong>Employee ID:</strong> {result.emp_id}</p>
              <p className="text-sm" style={{ marginTop: '4px' }}><strong>Temp Password:</strong> {result.plaintext_password}</p>
              <p className="text-xs text-muted" style={{ marginTop: '8px' }}>📧 Welcome email sent automatically via MailHog</p>
            </div>
            <div className="modal-actions">
              <button className="btn btn-primary" onClick={onClose}>Close</button>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit} id="create-user-form">
            {error && <div className="alert alert-error" style={{ marginBottom: '1rem' }}>{error}</div>}
            <div className="grid-2">
              <div className="form-group">
                <label className="form-label">Full Name</label>
                <input className="form-input" placeholder="John Smith" value={form.name}
                  onChange={e => setForm(p => ({ ...p, name: e.target.value }))} required />
              </div>
              <div className="form-group">
                <label className="form-label">Email</label>
                <input type="email" className="form-input" placeholder="john@company.com" value={form.email}
                  onChange={e => setForm(p => ({ ...p, email: e.target.value }))} required />
              </div>
            </div>
            <div className="grid-2">
              <div className="form-group">
                <label className="form-label">Role</label>
                <select className="form-select" value={form.role}
                  onChange={e => setForm(p => ({ ...p, role: e.target.value }))}>
                  <option value="END_USER">End User</option>
                  <option value="HOD">HOD</option>
                  <option value="IT_HELP">IT Help</option>
                  <option value="IT_ADMIN">IT Admin</option>
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Department</label>
                <input className="form-input" placeholder="Engineering" value={form.department}
                  onChange={e => setForm(p => ({ ...p, department: e.target.value }))} required />
              </div>
            </div>
            {form.role === 'END_USER' && (
              <div className="form-group" style={{ marginTop: '1rem' }}>
                <label className="form-label">Head of Department (HOD)</label>
                <select className="form-select" value={form.hod}
                  onChange={e => setForm(p => ({ ...p, hod: e.target.value }))} required>
                  <option value="">-- Select HOD --</option>
                  {hodUsers.map(hod => (
                    <option key={hod.id} value={hod.id}>{hod.name} ({hod.department})</option>
                  ))}
                </select>
              </div>
            )}
            <div className="modal-actions" style={{ marginTop: '1.5rem' }}>
              <button type="button" className="btn btn-ghost" onClick={onClose}>Cancel</button>
              <button type="submit" className="btn btn-primary" disabled={loading}>
                {loading ? <Loader2 size={16} /> : <Plus size={16} />}
                Create User
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  )
}

export default function AdminDashboard() {
  const [stats, setStats] = useState(null)
  const [usageData, setUsageData] = useState([])
  const [statusData, setStatusData] = useState([])
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [showCreateModal, setShowCreateModal] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const [s, u, st, userRes] = await Promise.all([
        dashboardAPI.stats(),
        dashboardAPI.softwareUsage(),
        dashboardAPI.requestStatus(),
        usersAPI.list(),
      ])
      setStats(s.data)
      setUsageData(u.data)
      setStatusData(st.data)
      setUsers(userRes.data.results ?? userRes.data)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const handleDelete = async (id, name) => {
    if (!confirm(`Deactivate user "${name}"?`)) return
    try {
      await usersAPI.delete(id)
      load()
    } catch (e) {
      alert(getErrorMessage(e))
    }
  }

  if (loading) return (
    <div className="loading-center">
      <div className="spinner spinner-lg" />
    </div>
  )

  return (
    <div className="page-container">
      <div className="page-header">
        <h1>IT Admin Dashboard</h1>
        <p>Overview of onboarding activity and system health</p>
      </div>

      {/* Stats */}
      <div className="stats-grid">
        <StatCard label="Active Users" value={stats?.total_users} color="#6366f1" icon={Users} />
        <StatCard label="Total Requests" value={stats?.total_requests} color="#06b6d4" icon={FileText} />
        <StatCard label="Awaiting HOD" value={stats?.pending_hod_approval} color="#f59e0b" icon={AlertCircle} />
        <StatCard label="Pending Install" value={stats?.pending_install} color="#8b5cf6" icon={AlertCircle} />
        <StatCard label="Completed" value={stats?.completed} color="#10b981" icon={CheckCircle} />
        <StatCard label="Rejected" value={stats?.rejected} color="#ef4444" icon={AlertCircle} />
      </div>

      {/* Charts row */}
      <div className="grid-2" style={{ marginBottom: '2rem' }}>
        <div className="chart-section">
          <p className="chart-title">📊 Software Usage (Top 10)</p>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={usageData.slice(0, 10)}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="software" tick={{ fontSize: 11, fill: '#94a3b8' }} angle={-35} textAnchor="end" height={60} />
              <YAxis tick={{ fontSize: 11, fill: '#94a3b8' }} allowDecimals={false} />
              <Tooltip contentStyle={{ background: '#1a1a2e', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px' }} />
              <Bar dataKey="count" fill="url(#barGrad)" radius={[4, 4, 0, 0]} name="Users" />
              <defs>
                <linearGradient id="barGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#6366f1" />
                  <stop offset="100%" stopColor="#4f46e5" />
                </linearGradient>
              </defs>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-section">
          <p className="chart-title">🥧 Request Status Distribution</p>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie data={statusData} dataKey="count" nameKey="status" cx="50%" cy="50%" outerRadius={90} label={({ status, percent }) => `${status} ${(percent * 100).toFixed(0)}%`}>
                {statusData.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ background: '#1a1a2e', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px' }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* User table */}
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">User Management</h2>
          <button className="btn btn-primary btn-sm" onClick={() => setShowCreateModal(true)} id="create-user-btn">
            <Plus size={15} /> Add User
          </button>
        </div>
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Emp ID</th>
                <th>Name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Department</th>
                <th>Status</th>
                <th>Created</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.map(u => (
                <tr key={u.id}>
                  <td><code style={{ color: 'var(--color-accent)' }}>{u.emp_id}</code></td>
                  <td>{u.name}</td>
                  <td>{u.email}</td>
                  <td><span className="badge badge-created">{u.role.replace('_', ' ')}</span></td>
                  <td>{u.department || '—'}</td>
                  <td>
                    {u.is_active
                      ? <span className="badge badge-approved">Active</span>
                      : <span className="badge badge-rejected">Inactive</span>}
                  </td>
                  <td>{formatDate(u.created_at)}</td>
                  <td>
                    {u.is_active && (
                      <button
                        className="btn btn-danger btn-sm"
                        onClick={() => handleDelete(u.id, u.name)}
                        title="Deactivate user"
                      >
                        <Trash2 size={13} />
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {showCreateModal && (
        <CreateUserModal
          users={users}
          onClose={() => setShowCreateModal(false)}
          onCreated={() => { setShowCreateModal(false); load() }}
        />
      )}
    </div>
  )
}
