/**
 * Centralised API endpoint functions.
 */
import api from './axios'

// ─── Auth ──────────────────────────────────────────────────────────────────
export const authAPI = {
  login: (email, password) => api.post('/auth/login/', { email, password }),
  logout: (refresh) => api.post('/auth/logout/', { refresh }),
  me: () => api.get('/auth/me/'),
}

// ─── Users (IT Admin) ──────────────────────────────────────────────────────
export const usersAPI = {
  list: (params) => api.get('/users/', { params }),
  create: (data) => api.post('/users/', data),
  delete: (id) => api.delete(`/users/${id}/`),
}

// ─── Software Catalog ──────────────────────────────────────────────────────
export const catalogAPI = {
  list: () => api.get('/software/catalog/'),
}

// ─── Onboarding Requests ───────────────────────────────────────────────────
export const requestsAPI = {
  // End User
  submit: (data) => api.post('/requests/', data),
  myRequest: () => api.get('/requests/my-request/'),
  getById: (id) => api.get(`/requests/${id}/`),

  // HOD
  pendingApproval: () => api.get('/requests/pending-approval/'),
  approve: (id, notes) => api.post(`/requests/${id}/approve/`, { notes }),
  reject: (id, notes) => api.post(`/requests/${id}/reject/`, { notes }),
  history: () => api.get('/requests/history/'),

  // IT Help
  pendingInstall: () => api.get('/requests/pending-install/'),
  completeInstall: (id) => api.post(`/requests/${id}/complete-install/`),
  updateSoftwareStatus: (id, software_request_id, status) =>
    api.post(`/requests/${id}/update-software-status/`, { software_request_id, status }),
}

// ─── Dashboard (IT Admin) ─────────────────────────────────────────────────
export const dashboardAPI = {
  stats: () => api.get('/dashboard/stats/'),
  softwareUsage: () => api.get('/dashboard/software-usage/'),
  requestStatus: () => api.get('/dashboard/request-status/'),
}

// ─── Audit Logs (IT Admin) ────────────────────────────────────────────────
export const auditAPI = {
  list: (params) => api.get('/audit-logs/', { params }),
  exportCSV: (params) => api.get('/audit-logs/export/', { params, responseType: 'blob' }),
}
