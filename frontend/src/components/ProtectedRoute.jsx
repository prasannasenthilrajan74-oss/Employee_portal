/**
 * Protected Route wrapper — redirects to /login if unauthenticated.
 * Optionally restricts to a specific role.
 */
import { Navigate } from 'react-router-dom'
import { useAuthStore } from '@/store/authStore'

export default function ProtectedRoute({ children, role }) {
  const { isAuthenticated, user } = useAuthStore()

  if (!isAuthenticated()) {
    return <Navigate to="/login" replace />
  }

  if (role) {
    const roles = Array.isArray(role) ? role : [role]
    if (!roles.includes(user?.role)) {
      return <Navigate to="/dashboard" replace />
    }
  }

  return children
}

