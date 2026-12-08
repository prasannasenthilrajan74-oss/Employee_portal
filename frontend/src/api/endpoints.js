/**
 * Centralised API endpoint functions.
 */
import api from './axios'

// ─── Auth ──────────────────────────────────────────────────────────────────
export const authAPI = {
  login: (email, password) => api.post('/auth/login/', { email, password }),
  logout: (refresh) => api.post('/auth/logout/', { refresh }),
  me: () => api.get('/auth/me/'),
  sendOTP: (email) => api.post('/auth/otp/send/', { email }),
  resetPassword: (email, otp, newPassword) =>
    api.post('/auth/otp/reset-password/', { email, otp, new_password: newPassword }),
}

// ─── Users (IT Admin) ──────────────────────────────────────────────────────
export const usersAPI = {
  list: (params) => api.get('/users/', { params }),
  create: (data) => api.post('/users/', data),
  delete: (id) => api.delete(`/users/${id}/`),
  update: (id, data) => api.patch(`/users/${id}/`, data),
  exportExcel: (params) => api.get('/users/export/', { params, responseType: 'blob' }),
}

// ─── Software Catalog ──────────────────────────────────────────────────────
export const catalogAPI = {
  list: (params) => api.get('/software/catalog/', { params }),
  create: (data) => api.post('/software/catalog/', data),
  update: (id, data) => api.patch(`/software/catalog/${id}/`, data),
  delete: (id) => api.delete(`/software/catalog/${id}/`),
}

// ─── Onboarding Requests ───────────────────────────────────────────────────
export const requestsAPI = {
  // End User
  submit: (data) => api.post('/requests/', data),
  myRequest: () => api.get('/requests/my-request/'),
  myRequests: () => api.get('/requests/my-requests/'),
  userSoftwareStatus: () => api.get('/requests/user-software-status/'),
  getById: (id) => api.get(`/requests/${id}/`),

  // HOD
  pendingApproval: () => api.get('/requests/pending-approval/'),
  approve: (id, notes, rejected_software_ids) => api.post(`/requests/${id}/approve/`, { notes, rejected_software_ids }),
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
