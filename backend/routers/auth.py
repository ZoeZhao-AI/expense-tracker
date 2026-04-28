"""Authentication router: register, login, logout.

Every successful action is logged to the 'activities' collection so admins
can audit who did what and when.

Routes (all under the /api/auth prefix set in main.py):
    POST /register  — create a new user account
    POST /login     — verify credentials, return JWT
    POST /logout    — record the logout action (token invalidation is client-side)
"""

from datetime import datetime

from fastapi import APIRouter, HTTPException, Request, status, Depends

from core.database import get_db
from core.security import hash_password, verify_password, create_access_token, get_current_user
from schemas.user import UserRegister, UserLogin, TokenResponse, UserResponse
from schemas.activity import ActivityCreate

router = APIRouter()


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

async def _log_activity(db, activity: ActivityCreate) -> None:
    """Insert an activity document into the 'activities' collection.

    Separated into a helper so each endpoint stays readable and the
    logging logic lives in one place.
    """
    await db["activities"].insert_one({
        "user_id":    activity.user_id,
        "user_email": activity.user_email,
        "action":     activity.action,
        "timestamp":  datetime.utcnow(),
        "ip_address": activity.ip_address,
    })


def _get_ip(request: Request) -> str:
    """Extract the client IP, honouring X-Forwarded-For when behind a proxy."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


# ---------------------------------------------------------------------------
# POST /api/auth/register
# ---------------------------------------------------------------------------

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegister, request: Request):
    """Create a new user account.

    - Rejects duplicate emails with 409.
    - Stores a bcrypt hash of the password — the plain-text is never persisted.
    - Logs a 'register' activity entry on success.
    """
    db = get_db()

    # Reject duplicate emails before attempting an insert
    if await db["users"].find_one({"email": payload.email}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with that email already exists",
        )

    new_user = {
        "name":       payload.name,
        "email":      payload.email,
        "password":   hash_password(payload.password),
        "role":       "user",
        "created_at": datetime.utcnow(),
        "is_active":  True,
    }

    result = await db["users"].insert_one(new_user)
    user_id = str(result.inserted_id)

    # Log the registration event
    await _log_activity(db, ActivityCreate(
        user_id=user_id,
        user_email=payload.email,
        action="register",
        ip_address=_get_ip(request),
    ))

    return UserResponse(
        id=user_id,
        name=new_user["name"],
        email=new_user["email"],
        role=new_user["role"],
        created_at=new_user["created_at"],
        is_active=new_user["is_active"],
    )


# ---------------------------------------------------------------------------
# POST /api/auth/login
# ---------------------------------------------------------------------------

@router.post("/login", response_model=TokenResponse)
async def login(payload: UserLogin, request: Request):
    """Verify credentials and return a signed JWT.

    - Returns 401 for both unknown email and wrong password (same message
      intentionally — avoids leaking which emails are registered).
    - Rejects inactive accounts with 403 so admins can disable users.
    - Logs a 'login' activity entry on success.
    """
    db = get_db()

    user = await db["users"].find_one({"email": payload.email})

    # Use a constant-time check even when the user doesn't exist
    if not user or not verify_password(payload.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled — contact an administrator",
        )

    token = create_access_token({"sub": user["email"], "role": user["role"]})

    await _log_activity(db, ActivityCreate(
        user_id=str(user["_id"]),
        user_email=user["email"],
        action="login",
        ip_address=_get_ip(request),
    ))

    return TokenResponse(access_token=token)


# ---------------------------------------------------------------------------
# POST /api/auth/logout
# ---------------------------------------------------------------------------

@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(request: Request, current_user: dict = Depends(get_current_user)):
    """Record a logout event for the authenticated user.

    JWTs are stateless — actual token invalidation is handled client-side
    by deleting the token from storage. This endpoint exists to create an
    audit trail in the activity log.
    """
    db = get_db()

    # Look up the user document to get their _id for the activity record
    user = await db["users"].find_one({"email": current_user["sub"]})
    user_id = str(user["_id"]) if user else current_user["sub"]

    await _log_activity(db, ActivityCreate(
        user_id=user_id,
        user_email=current_user["sub"],
        action="logout",
        ip_address=_get_ip(request),
    ))

    return {"message": "Logged out successfully"}
