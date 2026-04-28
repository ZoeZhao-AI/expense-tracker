/**
 * Simple auth hook — reads the JWT from localStorage and parses the payload
 * to expose the current user's role without an extra API round-trip.
 */
import { useMemo } from "react"

interface TokenPayload {
  sub: string    // user email
  role: string
  exp: number
}

function parseJwt(token: string): TokenPayload | null {
  try {
    const base64 = token.split(".")[1]
    return JSON.parse(atob(base64)) as TokenPayload
  } catch {
    return null
  }
}

export function useAuth() {
  const token = localStorage.getItem("access_token")

  const payload = useMemo(() => {
    if (!token) return null
    return parseJwt(token)
  }, [token])

  const isAuthenticated = !!payload && payload.exp * 1000 > Date.now()
  const isAdmin = isAuthenticated && payload?.role === "admin"

  function logout() {
    localStorage.removeItem("access_token")
    window.location.href = "/login"
  }

  return { isAuthenticated, isAdmin, email: payload?.sub ?? null, logout }
}
