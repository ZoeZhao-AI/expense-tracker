"""User management router — admin only.

All endpoints require a valid JWT with role == 'admin', enforced via the
require_admin dependency. Regular users receive a 403 before any logic runs.

Routes (all under the /api/users prefix set in main.py):
    GET    /           — list all users
    GET    /{user_id}  — get a single user by ID
    PATCH  /{user_id}  — update name, role, or is_active
    DELETE /{user_id}  — permanently delete a user
"""

from fastapi import APIRouter, HTTPException, Depends, status
from bson import ObjectId
from bson.errors import InvalidId

from core.database import get_db
from core.security import require_admin
from schemas.user import UserResponse, UserUpdate

router = APIRouter()


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _format_user(doc: dict) -> UserResponse:
    """Convert a raw MongoDB user document into a UserResponse.

    Keeps the serialisation logic in one place rather than repeating it
    in every endpoint.
    """
    return UserResponse(
        id=str(doc["_id"]),
        name=doc["name"],
        email=doc["email"],
        role=doc["role"],
        created_at=doc["created_at"],
        is_active=doc["is_active"],
    )


def _object_id(user_id: str) -> ObjectId:
    """Parse *user_id* into an ObjectId, raising 404 on malformed input.

    A malformed ID should look the same to the caller as a missing user —
    returning 422 would leak that the ID format is wrong.
    """
    try:
        return ObjectId(user_id)
    except (InvalidId, Exception):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )


# ---------------------------------------------------------------------------
# GET /api/users
# ---------------------------------------------------------------------------

@router.get("/", response_model=list[UserResponse])
async def list_users(_admin: dict = Depends(require_admin)):
    """Return all users, newest first.

    Password hashes are never included — _format_user() only picks safe fields.
    """
    db = get_db()
    cursor = db["users"].find().sort("created_at", -1)
    return [_format_user(doc) async for doc in cursor]


# ---------------------------------------------------------------------------
# GET /api/users/{user_id}
# ---------------------------------------------------------------------------

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: str, _admin: dict = Depends(require_admin)):
    """Return a single user by their MongoDB ObjectId."""
    db = get_db()
    doc = await db["users"].find_one({"_id": _object_id(user_id)})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return _format_user(doc)


# ---------------------------------------------------------------------------
# PATCH /api/users/{user_id}
# ---------------------------------------------------------------------------

@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    payload: UserUpdate,
    admin: dict = Depends(require_admin),
):
    """Update a user's name, role, or is_active status.

    Only fields explicitly provided in the request body are changed —
    omitted fields are left untouched (partial update / PATCH semantics).

    Guards:
    - Admins cannot demote or deactivate their own account, preventing
      accidental lock-out.
    - 'role' is validated to be either 'user' or 'admin'.
    """
    db = get_db()
    oid = _object_id(user_id)

    doc = await db["users"].find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Prevent an admin from locking themselves out
    if doc["email"] == admin["sub"]:
        if payload.role == "user" or payload.is_active is False:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Admins cannot demote or deactivate their own account",
            )

    # Validate role value if provided
    if payload.role is not None and payload.role not in ("user", "admin"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="role must be 'user' or 'admin'",
        )

    # Build the update from only the supplied fields
    changes = payload.model_dump(exclude_none=True)
    if not changes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided to update",
        )

    await db["users"].update_one({"_id": oid}, {"$set": changes})

    updated = await db["users"].find_one({"_id": oid})
    return _format_user(updated)


# ---------------------------------------------------------------------------
# DELETE /api/users/{user_id}
# ---------------------------------------------------------------------------

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: str, admin: dict = Depends(require_admin)):
    """Permanently delete a user by ID.

    Guard: admins cannot delete their own account.
    """
    db = get_db()
    oid = _object_id(user_id)

    doc = await db["users"].find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Prevent self-deletion
    if doc["email"] == admin["sub"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admins cannot delete their own account",
        )

    await db["users"].delete_one({"_id": oid})
