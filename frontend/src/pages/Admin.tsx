/**
 * Admin Dashboard — two tabs:
 *   1. User Management  — view, edit role/status, delete users
 *   2. Activity Log     — view auth events, filter by email and action type
 *
 * All API calls go through apiClient (JWT attached automatically).
 * Only users with role="admin" can reach this page (enforced by AdminRoute in App.tsx).
 */

import { useEffect, useState, useCallback, useRef } from "react"
import { toast } from "sonner"
import { Toaster } from "@/components/ui/sonner"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select"
import apiClient from "@/api/client"
import { useAuth } from "@/hooks/useAuth"
import type { User, Activity, ActivityAction, UserRole } from "@/types"

// ---------------------------------------------------------------------------
// Shared helpers
// ---------------------------------------------------------------------------

/** Format an ISO-8601 datetime string for display in the user's locale. */
function formatDate(iso: string): string {
  return new Date(iso).toLocaleString()
}

/** Map each activity action to a Badge variant for visual distinction. */
function actionVariant(action: ActivityAction): "default" | "secondary" | "outline" {
  const map: Record<ActivityAction, "default" | "secondary" | "outline"> = {
    register: "default",
    login:    "secondary",
    logout:   "outline",
  }
  return map[action]
}

// ---------------------------------------------------------------------------
// User Management tab
// ---------------------------------------------------------------------------

interface UserManagementTabProps {
  /** Email of the currently logged-in admin — used to lock self-edit controls. */
  currentEmail: string | null
}

function UserManagementTab({ currentEmail }: UserManagementTabProps) {
  const [users, setUsers] = useState<User[]>([])
  const [loading, setLoading] = useState(true)
  /** ID of the user pending deletion — drives the AlertDialog open state. */
  const [pendingDeleteId, setPendingDeleteId] = useState<string | null>(null)

  const fetchUsers = useCallback(async () => {
    try {
      const { data } = await apiClient.get<User[]>("/users/")
      setUsers(data)
    } catch {
      toast.error("Failed to load users")
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { fetchUsers() }, [fetchUsers])

  /** Change a user's role immediately on select change. */
  async function handleRoleChange(userId: string, role: UserRole) {
    try {
      const { data } = await apiClient.patch<User>(`/users/${userId}`, { role })
      setUsers(prev => prev.map(u => u.id === userId ? data : u))
      toast.success(`Role updated to "${role}"`)
    } catch {
      toast.error("Failed to update role")
      fetchUsers() // re-sync so the select doesn't show a stale value
    }
  }

  /** Toggle a user's is_active flag. */
  async function handleToggleActive(user: User) {
    try {
      const { data } = await apiClient.patch<User>(`/users/${user.id}`, {
        is_active: !user.is_active,
      })
      setUsers(prev => prev.map(u => u.id === user.id ? data : u))
      toast.success(`User ${data.is_active ? "activated" : "deactivated"}`)
    } catch {
      toast.error("Failed to update status")
    }
  }

  /** Execute the deletion that was confirmed via the AlertDialog. */
  async function handleConfirmDelete() {
    if (!pendingDeleteId) return
    try {
      await apiClient.delete(`/users/${pendingDeleteId}`)
      setUsers(prev => prev.filter(u => u.id !== pendingDeleteId))
      toast.success("User deleted")
    } catch {
      toast.error("Failed to delete user")
    } finally {
      setPendingDeleteId(null)
    }
  }

  /** Returns true when the row belongs to the currently logged-in admin. */
  const isSelf = (user: User) => user.email === currentEmail

  if (loading) {
    return <p className="py-10 text-center text-muted-foreground">Loading users…</p>
  }

  return (
    <>
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Email</TableHead>
              <TableHead>Role</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Joined</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {users.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="py-10 text-center text-muted-foreground">
                  No users found
                </TableCell>
              </TableRow>
            ) : (
              users.map(user => (
                <TableRow key={user.id}>
                  <TableCell className="font-medium">{user.name}</TableCell>
                  <TableCell>{user.email}</TableCell>

                  {/* Role — locked for self to prevent accidental demotion */}
                  <TableCell>
                    {isSelf(user) ? (
                      <Badge>admin</Badge>
                    ) : (
                      <Select
                        value={user.role}
                        onValueChange={(val: string) =>
                          handleRoleChange(user.id, val as UserRole)
                        }
                      >
                        <SelectTrigger size="sm" className="w-24">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="user">user</SelectItem>
                          <SelectItem value="admin">admin</SelectItem>
                        </SelectContent>
                      </Select>
                    )}
                  </TableCell>

                  {/* Status badge */}
                  <TableCell>
                    <Badge variant={user.is_active ? "default" : "destructive"}>
                      {user.is_active ? "active" : "inactive"}
                    </Badge>
                  </TableCell>

                  <TableCell>{formatDate(user.created_at)}</TableCell>

                  {/* Action buttons — hidden for self */}
                  <TableCell className="text-right space-x-2">
                    {!isSelf(user) && (
                      <>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => handleToggleActive(user)}
                        >
                          {user.is_active ? "Deactivate" : "Activate"}
                        </Button>
                        <Button
                          variant="destructive"
                          size="sm"
                          onClick={() => setPendingDeleteId(user.id)}
                        >
                          Delete
                        </Button>
                      </>
                    )}
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {/* Delete confirmation dialog */}
      <AlertDialog
        open={pendingDeleteId !== null}
        onOpenChange={open => { if (!open) setPendingDeleteId(null) }}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete this user?</AlertDialogTitle>
            <AlertDialogDescription>
              This permanently removes the user account and cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleConfirmDelete}>
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  )
}

// ---------------------------------------------------------------------------
// Activity Log tab
// ---------------------------------------------------------------------------

function ActivityLogTab() {
  const [activities, setActivities] = useState<Activity[]>([])
  const [loading, setLoading] = useState(true)
  const [emailInput, setEmailInput] = useState("")
  const [actionInput, setActionInput] = useState<ActivityAction | "">("")

  /**
   * Ref that mirrors actionInput and is updated synchronously inside
   * onValueChange. This guarantees handleApplyFilters always reads the
   * latest selected action, even if @base-ui/react fires onValueChange
   * outside React's normal update cycle (which would leave the state
   * closure stale by the time the Filter button handler runs).
   */
  const actionRef = useRef<ActivityAction | "">("")

  /** Fetch activities, applying any non-empty filter values as query params. */
  const fetchActivities = useCallback(async (email: string, action: string) => {
    setLoading(true)
    try {
      const params: Record<string, string> = {}
      if (email.trim()) params.user_email = email.trim()
      if (action)       params.action     = action
      const { data } = await apiClient.get<Activity[]>("/activities/", { params })
      setActivities(data)
    } catch {
      toast.error("Failed to load activity log")
    } finally {
      setLoading(false)
    }
  }, [])

  // Initial load — no filters
  useEffect(() => { fetchActivities("", "") }, [fetchActivities])

  function handleApplyFilters() {
    // Read action from the ref so we always get the value set by onValueChange,
    // not a potentially stale copy from the render-time closure.
    fetchActivities(emailInput, actionRef.current)
  }

  function handleClearFilters() {
    setEmailInput("")
    setActionInput("")
    actionRef.current = ""
    fetchActivities("", "")
  }

  return (
    <div className="space-y-4">

      {/* Filter bar */}
      <div className="flex flex-wrap items-center gap-3">
        <Input
          placeholder="Filter by email"
          value={emailInput}
          onChange={e => setEmailInput(e.target.value)}
          onKeyDown={e => e.key === "Enter" && handleApplyFilters()}
          className="w-56"
        />

        <Select
          value={actionInput || null}
          onValueChange={(val: string | null) => {
            const v = (val ?? "") as ActivityAction | ""
            actionRef.current = v  // synchronous — safe even outside React's cycle
            setActionInput(v)      // triggers re-render to keep the Select in sync
          }}
        >
          <SelectTrigger className="w-36">
            <SelectValue placeholder="All actions" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="register">register</SelectItem>
            <SelectItem value="login">login</SelectItem>
            <SelectItem value="logout">logout</SelectItem>
          </SelectContent>
        </Select>

        <Button onClick={handleApplyFilters}>Filter</Button>
        <Button variant="outline" onClick={handleClearFilters}>Clear</Button>
      </div>

      {/* Activity table */}
      {loading ? (
        <p className="py-10 text-center text-muted-foreground">Loading activities…</p>
      ) : (
        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>User Email</TableHead>
                <TableHead>Action</TableHead>
                <TableHead>Timestamp</TableHead>
                <TableHead>IP Address</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {activities.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={4} className="py-10 text-center text-muted-foreground">
                    No activity records found
                  </TableCell>
                </TableRow>
              ) : (
                activities.map(activity => (
                  <TableRow key={activity.id}>
                    <TableCell>{activity.user_email}</TableCell>
                    <TableCell>
                      <Badge variant={actionVariant(activity.action)}>
                        {activity.action}
                      </Badge>
                    </TableCell>
                    <TableCell>{formatDate(activity.timestamp)}</TableCell>
                    <TableCell className="font-mono text-sm">
                      {activity.ip_address}
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Page root
// ---------------------------------------------------------------------------

export default function Admin() {
  const { email } = useAuth()

  return (
    <div className="mx-auto max-w-6xl px-6 py-8">
      {/* Toaster is scoped here; move to App root if the whole app needs toasts */}
      <Toaster richColors position="top-right" />

      <h1 className="mb-6 text-2xl font-semibold tracking-tight">Admin Dashboard</h1>

      <Tabs defaultValue="users">
        <TabsList className="mb-4">
          <TabsTrigger value="users">User Management</TabsTrigger>
          <TabsTrigger value="activities">Activity Log</TabsTrigger>
        </TabsList>

        <TabsContent value="users">
          <UserManagementTab currentEmail={email} />
        </TabsContent>

        <TabsContent value="activities">
          <ActivityLogTab />
        </TabsContent>
      </Tabs>
    </div>
  )
}
