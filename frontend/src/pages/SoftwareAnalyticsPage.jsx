/**
 * Application Analytics page — BarChart + PieChart with Recharts.
 */
import { useState, useEffect } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from 'recharts'
import { dashboardAPI } from '@/api/endpoints'

const COLORS = ['#6366f1', '#06b6d4', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899']

const STATUS_LABELS = {
  CREATED: 'Created',
  PENDING_HOD_APPROVAL: 'Awaiting HOD',
  APPROVED: 'Approved',
  PENDING_INSTALL: 'Pending Install',
  COMPLETED: 'Completed',
  REJECTED: 'Rejected',
}

export default function SoftwareAnalyticsPage() {
  const [usageData, setUsageData] = useState([])
  const [statusData, setStatusData] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([dashboardAPI.softwareUsage(), dashboardAPI.requestStatus()])
      .then(([u, s]) => {
        setUsageData(u.data)
        setStatusData(s.data.map(d => ({ ...d, name: STATUS_LABELS[d.status] ?? d.status })))
      })
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="loading-center"><div className="spinner spinner-lg" /></div>

  return (
    <div className="page-container">
      <div className="page-header">
        <h1>Application Analytics</h1>
        <p>Insights into application adoption and onboarding pipeline</p>
      </div>

      {/* Bar chart */}
      <div className="chart-section" style={{ marginBottom: '2rem' }}>
        <p className="chart-title">📊 Application Usage — Active Assignments</p>
        <p style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem', marginBottom: '1.5rem' }}>
          Number of users currently assigned each application
        </p>
        {usageData.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--color-text-muted)' }}>
            No application usage data yet. Complete some installations to see analytics.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={340}>
            <BarChart data={usageData} margin={{ top: 10, right: 30, left: 0, bottom: 80 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis
                dataKey="software"
                tick={{ fontSize: 11, fill: '#94a3b8' }}
                angle={-40}
                textAnchor="end"
                height={80}
              />
              <YAxis tick={{ fontSize: 11, fill: '#94a3b8' }} allowDecimals={false} />
              <Tooltip
                contentStyle={{
                  background: '#1a1a2e',
                  border: '1px solid rgba(255,255,255,0.1)',
                  borderRadius: '8px',
                  color: '#e2e8f0',
                }}
                formatter={(value) => [`${value} users`, 'Assigned']}
              />
              <Bar dataKey="count" radius={[6, 6, 0, 0]} name="Users">
                {usageData.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Pie chart */}
      <div className="chart-section">
        <p className="chart-title">🥧 Onboarding Request Status Distribution</p>
        <p style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem', marginBottom: '1.5rem' }}>
          Current breakdown of all onboarding requests by status
        </p>
        {statusData.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--color-text-muted)' }}>
            No requests yet.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={360}>
            <PieChart>
              <Pie
                data={statusData}
                dataKey="count"
                nameKey="name"
                cx="50%"
                cy="50%"
                outerRadius={130}
                innerRadius={60}
                paddingAngle={3}
                label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
                labelLine={{ stroke: 'rgba(255,255,255,0.2)' }}
              >
                {statusData.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{
                  background: '#1a1a2e',
                  border: '1px solid rgba(255,255,255,0.1)',
                  borderRadius: '8px',
                }}
                formatter={(value, name) => [`${value} requests`, name]}
              />
              <Legend
                wrapperStyle={{ paddingTop: '1rem', fontSize: '0.875rem', color: '#94a3b8' }}
              />
            </PieChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  )
}
