/**
 * Root application component with role-based routing.
 */
import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from '@/store/authStore'
import ProtectedRoute from '@/components/ProtectedRoute'
import Sidebar from '@/components/Sidebar'

// Pages
import LoginPage from '@/pages/LoginPage'
import AdminDashboard from '@/pages/AdminDashboard'
import HODDashboard from '@/pages/HODDashboard'
import ITHelpDashboard from '@/pages/ITHelpDashboard'
import UserDashboard from '@/pages/UserDashboard'
import AuditLogsPage from '@/pages/AuditLogsPage'
import SoftwareAnalyticsPage from '@/pages/SoftwareAnalyticsPage'
import ChangePasswordPage from '@/pages/ChangePasswordPage'
import ManageSoftwarePage from '@/pages/ManageSoftwarePage'

/** Role → dashboard component mapping */
const ROLE_DASHBOARD = {
  IT_ADMIN: AdminDashboard,
  HOD: HODDashboard,
  IT_HELP: ITHelpDashboard,
  END_USER: UserDashboard,
}

function DashboardRedirect() {
  const { user } = useAuthStore()
  const DashboardComponent = user ? ROLE_DASHBOARD[user.role] : null
  if (!DashboardComponent) return <Navigate to="/login" replace />
  return <DashboardComponent />
}

function AuthLayout({ children }) {
  return (
    <div className="app-layout">
      <Sidebar />
      <main className="main-content">
        {children}
      </main>
    </div>
  )
}

export default function App() {
  const { isAuthenticated } = useAuthStore()

  return (
    <Routes>
      {/* Public */}
      <Route
        path="/login"
        element={isAuthenticated() ? <Navigate to="/dashboard" replace /> : <LoginPage />}
      />

      <Route
        path="/change-password"
        element={<ChangePasswordPage />}
      />


      {/* Authenticated routes */}
      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <AuthLayout>
              <DashboardRedirect />
            </AuthLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/users"
        element={
          <ProtectedRoute role="IT_ADMIN">
            <AuthLayout>
              <AdminDashboard />
            </AuthLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/audit-logs"
        element={
          <ProtectedRoute role="IT_ADMIN">
            <AuthLayout>
              <AuditLogsPage />
            </AuthLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/software-analytics"
        element={
          <ProtectedRoute role="IT_ADMIN">
            <AuthLayout>
              <SoftwareAnalyticsPage />
            </AuthLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/manage-software"
        element={
          <ProtectedRoute role="IT_ADMIN">
            <AuthLayout>
              <ManageSoftwarePage />
            </AuthLayout>
          </ProtectedRoute>
        }
      />


      <Route
        path="/approvals"
        element={
          <ProtectedRoute role="HOD">
            <AuthLayout>
              <HODDashboard />
            </AuthLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/installations"
        element={
          <ProtectedRoute role="IT_HELP">
            <AuthLayout>
              <ITHelpDashboard />
            </AuthLayout>
          </ProtectedRoute>
        }
      />

      {/* Fallback */}
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}
