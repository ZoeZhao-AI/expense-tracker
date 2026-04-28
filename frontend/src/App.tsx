import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom"
import Login from "@/pages/Login"
import Admin from "@/pages/Admin"
import { useAuth } from "@/hooks/useAuth"

/** Redirects unauthenticated users to /login. */
function PrivateRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated } = useAuth()
  return isAuthenticated ? <>{children}</> : <Navigate to="/login" replace />
}

/** Redirects non-admin users away from admin-only pages. */
function AdminRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isAdmin } = useAuth()
  if (!isAuthenticated) return <Navigate to="/login" replace />
  if (!isAdmin) return <Navigate to="/" replace />
  return <>{children}</>
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />

        {/* Teammate's routes — placeholders so the router doesn't 404 */}
        <Route path="/" element={<PrivateRoute><div>Dashboard</div></PrivateRoute>} />
        <Route path="/expenses" element={<PrivateRoute><div>Expenses</div></PrivateRoute>} />
        <Route path="/analytics" element={<PrivateRoute><div>Analytics</div></PrivateRoute>} />

        {/* Admin-only routes */}
        <Route path="/admin" element={<AdminRoute><Admin /></AdminRoute>} />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
