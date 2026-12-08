/**
 * ChangePasswordPage - Step-based password reset/change flow via Mail OTP.
 */
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Loader2, Mail, Lock, Key, ArrowLeft, Zap } from 'lucide-react'
import { authAPI } from '@/api/endpoints'
import { useAuthStore } from '@/store/authStore'
import { getErrorMessage } from '@/utils/helpers'

export default function ChangePasswordPage() {
  const { user } = useAuthStore()
  const navigate = useNavigate()

  // If user is logged in, prefill and lock their email
  const [email, setEmail] = useState(user?.email || '')
  const [otp, setOtp] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')

  const [step, setStep] = useState(1) // 1: Send OTP, 2: Verify & Reset
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const handleSendOTP = async (e) => {
    e.preventDefault()
    if (!email) {
      setError('Email is required.')
      return
    }

    setLoading(true)
    setError('')
    setSuccess('')

    try {
      await authAPI.sendOTP(email)
      setSuccess('One-Time Password (OTP) sent to your email. Please check your inbox.')
      setStep(2)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  const handleResetPassword = async (e) => {
    e.preventDefault()
    if (!otp || !newPassword || !confirmPassword) {
      setError('All fields are required.')
      return
    }

    if (newPassword !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }

    setLoading(true)
    setError('')
    setSuccess('')

    try {
      await authAPI.resetPassword(email, otp, newPassword)
      setSuccess('Password changed successfully! Redirecting...')
      setTimeout(() => {
        if (user) {
          navigate('/dashboard')
        } else {
          navigate('/login')
        }
      }, 2000)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-logo">
          <div className="logo-icon">
            <Zap size={32} color="white" />
          </div>
          <h1>{user ? 'Change Password' : 'Reset Password'}</h1>
          <p>Verify your email via OTP to set a new password</p>
        </div>

        {error && (
          <div className="alert alert-error" style={{ marginBottom: '1.5rem' }}>
            <span>⚠</span> {error}
          </div>
        )}

        {success && (
          <div className="alert alert-success" style={{ marginBottom: '1.5rem' }}>
            <span>✓</span> {success}
          </div>
        )}

        {step === 1 ? (
          <form onSubmit={handleSendOTP}>
            <div className="form-group">
              <label className="form-label" htmlFor="email">
                <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Mail size={14} /> Email Address
                </span>
              </label>
              <input
                id="email"
                type="email"
                className="form-input"
                placeholder="you@company.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                disabled={loading || !!user}
                required
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary w-full btn-lg"
              disabled={loading}
              style={{ marginTop: '8px' }}
            >
              {loading ? (
                <>
                  <Loader2 size={16} className="spinner" />
                  Sending OTP…
                </>
              ) : (
                'Send OTP'
              )}
            </button>
          </form>
        ) : (
          <form onSubmit={handleResetPassword}>
            <div className="form-group">
              <label className="form-label" htmlFor="otp">
                <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Key size={14} /> Enter 6-digit OTP
                </span>
              </label>
              <input
                id="otp"
                type="text"
                maxLength="6"
                className="form-input"
                placeholder="123456"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                disabled={loading}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="new-password">
                <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Lock size={14} /> New Password
                </span>
              </label>
              <input
                id="new-password"
                type="password"
                className="form-input"
                placeholder="••••••••"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                disabled={loading}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="confirm-password">
                <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Lock size={14} /> Confirm New Password
                </span>
              </label>
              <input
                id="confirm-password"
                type="password"
                className="form-input"
                placeholder="••••••••"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                disabled={loading}
                required
              />
            </div>

            <div className="modal-actions" style={{ display: 'flex', gap: '10px', marginTop: '1rem' }}>
              <button
                type="button"
                className="btn btn-ghost"
                onClick={() => setStep(1)}
                disabled={loading}
                style={{ flex: 1 }}
              >
                Back
              </button>
              <button
                type="submit"
                className="btn btn-primary"
                disabled={loading}
                style={{ flex: 2 }}
              >
                {loading ? (
                  <>
                    <Loader2 size={16} className="spinner" />
                    Resetting…
                  </>
                ) : (
                  'Reset Password'
                )}
              </button>
            </div>
          </form>
        )}

        <div style={{ textAlign: 'center', marginTop: '1.5rem' }}>
          <Link
            to={user ? '/dashboard' : '/login'}
            style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', fontSize: '0.875rem' }}
          >
            <ArrowLeft size={14} /> Back to {user ? 'Dashboard' : 'Login'}
          </Link>
        </div>
      </div>
    </div>
  )
}
