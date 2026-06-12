/**
 * Shared utility helpers.
 */
import { format } from 'date-fns'

/**
 * Returns the CSS class for a status badge.
 */
export function getStatusBadgeClass(status) {
  const map = {
    CREATED: 'badge-created',
    PENDING_HOD_APPROVAL: 'badge-pending',
    APPROVED: 'badge-approved',
    PENDING_INSTALL: 'badge-install',
    COMPLETED: 'badge-completed',
    REJECTED: 'badge-rejected',
    PENDING: 'badge-pending',
    INSTALLED: 'badge-approved',
  }
  return `badge ${map[status] ?? 'badge-created'}`
}

/**
 * Human-readable label for status codes.
 */
export function getStatusLabel(status) {
  const map = {
    CREATED: 'Created',
    PENDING_HOD_APPROVAL: 'Awaiting HOD',
    APPROVED: 'Approved',
    PENDING_INSTALL: 'Pending Install',
    COMPLETED: 'Completed',
    REJECTED: 'Rejected',
    PENDING: 'Pending',
    INSTALLED: 'Installed',
  }
  return map[status] ?? status
}

/**
 * Format ISO date string for display.
 */
export function formatDate(iso) {
  if (!iso) return '—'
  try {
    return format(new Date(iso), 'dd MMM yyyy, HH:mm')
  } catch {
    return iso
  }
}

/**
 * Get initials from a full name.
 */
export function getInitials(name = '') {
  return name
    .split(' ')
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase() ?? '')
    .join('')
}

/**
 * Extract user-friendly error message from Axios error.
 */
export function getErrorMessage(error) {
  if (!error.response) return 'Network error. Please check your connection.'
  const data = error.response.data
  if (typeof data === 'string') return data
  if (data.detail) return data.detail
  if (data.error) return data.error
  if (data.non_field_errors) return data.non_field_errors[0]
  const firstKey = Object.keys(data)[0]
  if (firstKey) {
    const msg = Array.isArray(data[firstKey]) ? data[firstKey][0] : data[firstKey]
    return `${firstKey}: ${msg}`
  }
  return 'An unexpected error occurred.'
}

/**
 * Download a Blob as a file.
 */
export function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}
