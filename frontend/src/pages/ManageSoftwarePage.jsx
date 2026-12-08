/**
 * ManageSoftwarePage - Full CRUD catalog management for IT Admins and HODs.
 */
import { useState, useEffect } from 'react'
import { Plus, Edit2, Trash2, Power, Loader2 } from 'lucide-react'
import { catalogAPI } from '@/api/endpoints'
import { getErrorMessage } from '@/utils/helpers'

function ApplicationModal({ software, onClose, onSaved }) {
  const [form, setForm] = useState(
    software || { name: '', category: '', vendor: '', license_type: 'FREEWARE', is_active: true }
  )
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const isEdit = !!software

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      if (isEdit) {
        await catalogAPI.update(software.id, form)
      } else {
        await catalogAPI.create(form)
      }
      onSaved()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h2 className="modal-title">{isEdit ? 'Edit Application Item' : 'Add New Application'}</h2>
        <p style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem', marginBottom: '1.5rem' }}>
          {isEdit ? 'Update details for this application catalog entry.' : 'Introduce a new application item to the catalog.'}
        </p>

        <form onSubmit={handleSubmit} id="application-form">
          {error && <div className="alert alert-error" style={{ marginBottom: '1rem' }}>{error}</div>}

          <div className="form-group">
            <label className="form-label">Application Name</label>
            <input
              className="form-input"
              placeholder="e.g. Work Permit"
              value={form.name}
              onChange={(e) => setForm((p) => ({ ...p, name: e.target.value }))}
              required
            />
          </div>

          <div className="grid-2">
            <div className="form-group">
              <label className="form-label">Category</label>
              <input
                className="form-input"
                placeholder="e.g. Core Applications"
                value={form.category}
                onChange={(e) => setForm((p) => ({ ...p, category: e.target.value }))}
                required
              />
            </div>
            <div className="form-group">
              <label className="form-label">Vendor</label>
              <input
                className="form-input"
                placeholder="e.g. Internal"
                value={form.vendor}
                onChange={(e) => setForm((p) => ({ ...p, vendor: e.target.value }))}
              />
            </div>
          </div>

          <div className="grid-2">
            <div className="form-group">
              <label className="form-label">License Type</label>
              <select
                className="form-select"
                value={form.license_type}
                onChange={(e) => setForm((p) => ({ ...p, license_type: e.target.value }))}
              >
                <option value="FREEWARE">Freeware</option>
                <option value="OPEN_SOURCE">Open Source</option>
                <option value="COMMERCIAL">Commercial</option>
                <option value="ENTERPRISE">Enterprise</option>
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Status</label>
              <select
                className="form-select"
                value={form.is_active ? 'true' : 'false'}
                onChange={(e) => setForm((p) => ({ ...p, is_active: e.target.value === 'true' }))}
              >
                <option value="true">Active</option>
                <option value="false">Inactive</option>
              </select>
            </div>
          </div>

          <div className="modal-actions" style={{ marginTop: '1.5rem' }}>
            <button type="button" className="btn btn-ghost" onClick={onClose} disabled={loading}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? <Loader2 size={16} className="spinner" /> : <Plus size={16} />}
              {isEdit ? 'Save Changes' : 'Add Application'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default function ManageSoftwarePage() {
  const [catalog, setCatalog] = useState([])
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [editingSoftware, setEditingSoftware] = useState(null)

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await catalogAPI.list({ all: true })
      setCatalog(data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const handleToggleActive = async (sw) => {
    try {
      await catalogAPI.update(sw.id, { is_active: !sw.is_active })
      load()
    } catch (err) {
      alert(getErrorMessage(err))
    }
  }

  const handleDelete = async (sw) => {
    if (!confirm(`Are you sure you want to deactivate "${sw.name}"?`)) return
    try {
      await catalogAPI.delete(sw.id)
      load()
    } catch (err) {
      alert(getErrorMessage(err))
    }
  }

  if (loading) {
    return (
      <div className="loading-center">
        <div className="spinner spinner-lg" />
      </div>
    )
  }

  return (
    <div className="page-container">
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1>Application Catalog Management</h1>
          <p>Create, update, or deactivate catalog items for the onboarding checklist</p>
        </div>
        <button className="btn btn-primary" onClick={() => { setEditingSoftware(null); setModalOpen(true) }}>
          <Plus size={16} /> Add Application
        </button>
      </div>

      <div className="card">
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Category</th>
                <th>Vendor</th>
                <th>License Type</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {catalog.length === 0 ? (
                <tr>
                  <td colSpan="6" style={{ textAlign: 'center', padding: '2rem', color: 'var(--color-text-muted)' }}>
                    No application items found. Click "Add Application" to create one.
                  </td>
                </tr>
              ) : (
                catalog.map((sw) => (
                  <tr key={sw.id}>
                    <td>
                      <strong style={{ color: 'var(--color-text)' }}>{sw.name}</strong>
                    </td>
                    <td>
                      <span className="badge badge-created">{sw.category}</span>
                    </td>
                    <td>{sw.vendor || '—'}</td>
                    <td>
                      <code style={{ fontSize: '0.75rem' }}>{sw.license_type}</code>
                    </td>
                    <td>
                      {sw.is_active ? (
                        <span className="badge badge-approved">Active</span>
                      ) : (
                        <span className="badge badge-rejected">Inactive</span>
                      )}
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: '8px' }}>
                        <button
                          className="btn btn-ghost btn-sm"
                          onClick={() => {
                            setEditingSoftware(sw)
                            setModalOpen(true)
                          }}
                          title="Edit Application"
                        >
                          <Edit2 size={13} />
                        </button>
                        <button
                          className={`btn btn-sm ${sw.is_active ? 'btn-danger' : 'btn-success'}`}
                          onClick={() => handleToggleActive(sw)}
                          title={sw.is_active ? 'Deactivate' : 'Activate'}
                        >
                          <Power size={13} />
                        </button>
                        {sw.is_active && (
                          <button
                            className="btn btn-danger btn-sm"
                            onClick={() => handleDelete(sw)}
                            title="Soft delete (Deactivate)"
                          >
                            <Trash2 size={13} />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {modalOpen && (
        <ApplicationModal
          software={editingSoftware}
          onClose={() => {
            setModalOpen(false)
            setEditingSoftware(null)
          }}
          onSaved={() => {
            setModalOpen(false)
            setEditingSoftware(null)
            load()
          }}
        />
      )}
    </div>
  )
}
