/**
 * Zustand store for authentication state.
 * Persists tokens in localStorage for session resumption.
 */
import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { jwtDecode } from 'jwt-decode'

// Simple JWT decode without verification (server validates)
function decodeToken(token) {
  try {
    return jwtDecode(token)
  } catch {
    return null
  }
}

export const useAuthStore = create(
  persist(
    (set, get) => ({
      accessToken: null,
      refreshToken: null,
      user: null,

      setTokens: (access, refresh) => {
        const decoded = decodeToken(access)
        set({
          accessToken: access,
          refreshToken: refresh,
          user: decoded
            ? {
                id: decoded.user_id,
                emp_id: decoded.emp_id,
                name: decoded.name,
                email: decoded.email,
                role: decoded.role,
                plant: decoded.plant,
              }
            : null,
        })
      },

      logout: () => {
        set({ accessToken: null, refreshToken: null, user: null })
      },

      isAuthenticated: () => {
        const { accessToken } = get()
        if (!accessToken) return false
        const decoded = decodeToken(accessToken)
        if (!decoded) return false
        return decoded.exp * 1000 > Date.now()
      },

      getRole: () => get().user?.role ?? null,
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
      }),
    }
  )
)
