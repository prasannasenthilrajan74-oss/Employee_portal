/**
 * Login page with email + password form.
 * Uses React Hook Form + Zod validation.
 */
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { useNavigate, Link } from 'react-router-dom'
import { Loader2, Mail, Lock, Zap } from 'lucide-react'
import { loginSchema } from '@/utils/schemas'
import { authAPI } from '@/api/endpoints'
import { useAuthStore } from '@/store/authStore'
import { getErrorMessage } from '@/utils/helpers'

export default function LoginPage() {
  const [serverError, setServerError] = useState('')
  const navigate = useNavigate()
  const { setTokens } = useAuthStore()

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({ resolver: zodResolver(loginSchema) })

  const onSubmit = async ({ email, password }) => {
    setServerError('')
    try {
      const { data } = await authAPI.login(email, password)
      setTokens(data.access, data.refresh)
      navigate('/dashboard')
    } catch (err) {
      setServerError(getErrorMessage(err))
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-logo">
          <div className="logo-icon">
            <Zap size={32} color="white" />
          </div>
          <h1>IT Onboarding Portal</h1>
          <p>Sign in to access your workspace</p>
        </div>

        {serverError && (
          <div className="alert alert-error" style={{ marginBottom: '1.5rem' }}>
            <span>⚠</span> {serverError}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} id="login-form">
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
              autoComplete="email"
              {...register('email')}
            />
            {errors.email && (
              <p className="form-error">⚠ {errors.email.message}</p>
            )}
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="password">
              <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Lock size={14} /> Password
              </span>
            </label>
            <input
              id="password"
              type="password"
              className="form-input"
              placeholder="••••••••"
              autoComplete="current-password"
              {...register('password')}
            />
            {errors.password && (
              <p className="form-error">⚠ {errors.password.message}</p>
            )}
          </div>

          <button
            type="submit"
            className="btn btn-primary w-full btn-lg"
            disabled={isSubmitting}
            style={{ marginTop: '8px' }}
          >
            {isSubmitting ? (
              <>
                <Loader2 size={16} className="spinner" style={{ animation: 'spin 0.7s linear infinite' }} />
                Signing in…
              </>
            ) : (
              'Sign In'
            )}
          </button>
          <div style={{ textAlign: 'center', marginTop: '15px' }}>
            <Link to="/change-password" style={{ fontSize: '0.85rem' }}>
              Forgot or Change Password?
            </Link>
          </div>
        </form>

        <p style={{ textAlign: 'center', marginTop: '1.5rem', fontSize: '0.75rem', color: 'var(--color-text-subtle)' }}>
          Credentials are provided by your IT Administrator
        </p>
      </div>
    </div>
  )
}
