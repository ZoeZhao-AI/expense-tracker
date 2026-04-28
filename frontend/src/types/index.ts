/**
 * Shared TypeScript types for the Expense Tracker frontend.
 *
 * Response types mirror the Pydantic schemas returned by the FastAPI backend.
 * Request types mirror the accepted request bodies.
 * The teammate's expense-related types should be added to this file as well.
 */

// ---------------------------------------------------------------------------
// Shared primitives
// ---------------------------------------------------------------------------

/** The two roles a user can hold. */
export type UserRole = "user" | "admin"

/** The three auth actions that are recorded in the activity log. */
export type ActivityAction = "register" | "login" | "logout"

// ---------------------------------------------------------------------------
// User types
// ---------------------------------------------------------------------------

/**
 * A user record as returned by the API (password is never included).
 * Matches the backend's UserResponse schema.
 */
export interface User {
  id: string
  name: string
  email: string
  role: UserRole
  /** ISO-8601 datetime string from the server. */
  created_at: string
  is_active: boolean
}

/**
 * Payload sent to POST /api/auth/register.
 * Matches the backend's UserRegister schema.
 */
export interface UserRegisterRequest {
  name: string
  email: string
  password: string
}

/**
 * Payload sent to POST /api/auth/login.
 * Matches the backend's UserLogin schema.
 */
export interface UserLoginRequest {
  email: string
  password: string
}

/**
 * Payload sent to PATCH /api/users/{user_id} (admin only).
 * All fields are optional — only supplied fields are updated.
 * Matches the backend's UserUpdate schema.
 */
export interface UserUpdateRequest {
  name?: string
  role?: UserRole
  is_active?: boolean
}

// ---------------------------------------------------------------------------
// Auth types
// ---------------------------------------------------------------------------

/**
 * Response from POST /api/auth/login.
 * Matches the backend's TokenResponse schema.
 */
export interface TokenResponse {
  access_token: string
  token_type: string
}

/**
 * Claims decoded from the JWT payload.
 * sub holds the user's email; role drives client-side access control.
 */
export interface JwtPayload {
  sub: string       // user email
  role: UserRole
  exp: number       // Unix timestamp (seconds)
}

// ---------------------------------------------------------------------------
// Activity types
// ---------------------------------------------------------------------------

/**
 * An activity log record as returned by the API.
 * Matches the backend's ActivityResponse schema.
 */
export interface Activity {
  id: string
  user_id: string
  user_email: string
  action: ActivityAction
  /** ISO-8601 datetime string from the server. */
  timestamp: string
  ip_address: string
}

/**
 * Query parameters accepted by GET /api/activities.
 * All fields are optional.
 */
export interface ActivityQuery {
  user_email?: string
  action?: ActivityAction
  skip?: number
  limit?: number
}
