/**
 * Sidebar navigation — renders role-specific links.
 */
import { NavLink, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard, Users, FileText, BarChart2,
  Shield, CheckCircle, Package, LogOut,
} from 'lucide-react'
import { useAuthStore } from '@/store/authStore'
import { authAPI } from '@/api/endpoints'
import { getInitials } from '@/utils/helpers'

const NAV_BY_ROLE = {
  IT_ADMIN: [
    { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
    { to: '/users', icon: Users, label: 'Users' },
    { to: '/manage-software', icon: Package, label: 'Manage Application' },
    { to: '/audit-logs', icon: Shield, label: 'Audit Logs' },
    { to: '/software-analytics', icon: BarChart2, label: 'Analytics' },
  ],
  HOD: [
    { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
    { to: '/approvals', icon: CheckCircle, label: 'Approvals' },
  ],
  IT_HELP: [
    { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
    { to: '/installations', icon: Package, label: 'Installations' },
  ],
  END_USER: [
    { to: '/dashboard', icon: LayoutDashboard, label: 'My Onboarding' },
  ],
}

export default function Sidebar() {
  const { user, logout, refreshToken } = useAuthStore()
  const navigate = useNavigate()
  const navItems = NAV_BY_ROLE[user?.role] ?? []

  const handleLogout = async () => {
    try {
      if (refreshToken) await authAPI.logout(refreshToken)
    } catch { /* ignore */ }
    logout()
    navigate('/login')
  }

  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <h1>⚡ IT Portal</h1>
        <p>Onboarding Management</p>
      </div>

      <nav className="sidebar-nav">
        <p className="nav-section-label">Navigation</p>
        {navItems.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
          >
            <Icon size={18} />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-footer">
        <div className="user-badge" style={{ marginBottom: '12px' }}>
          <div className="user-avatar">{getInitials(user?.name)}</div>
          <div className="user-info">
            <p>{user?.name ?? 'Unknown'}</p>
            <span>{user?.role?.replace('_', ' ')} {user?.plant ? `(${user.plant})` : ''}</span>
          </div>
        </div>
        <button className="nav-item" onClick={handleLogout} style={{ color: '#ef4444' }}>
          <LogOut size={18} />
          Logout
        </button>
      </div>
    </aside>
  )
}
