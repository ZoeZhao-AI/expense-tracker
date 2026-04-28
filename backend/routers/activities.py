"""Activity log router — admin only.

Provides a read-only view of the activity collection so admins can audit
authentication events (register / login / logout).

Routes (all under the /api/activities prefix set in main.py):
    GET /   — paginated list with optional filters for user_email and action
    GET /{activity_id} — single activity record by ID
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from bson import ObjectId
from bson.errors import InvalidId
from typing import Optional

from core.database import get_db
from core.security import require_admin
from schemas.activity import ActivityResponse

router = APIRouter()


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _format_activity(doc: dict) -> ActivityResponse:
    """Convert a raw MongoDB activity document into an ActivityResponse."""
    return ActivityResponse(
        id=str(doc["_id"]),
        user_id=doc["user_id"],
        user_email=doc["user_email"],
        action=doc["action"],
        timestamp=doc["timestamp"],
        ip_address=doc["ip_address"],
    )


def _object_id(activity_id: str) -> ObjectId:
    """Parse *activity_id* into an ObjectId, raising 404 on malformed input."""
    try:
        return ObjectId(activity_id)
    except (InvalidId, Exception):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Activity not found",
        )


# ---------------------------------------------------------------------------
# GET /api/activities
# ---------------------------------------------------------------------------

@router.get("/", response_model=list[ActivityResponse])
async def list_activities(
    user_email: Optional[str] = Query(default=None, description="Filter by exact user email"),
    action:     Optional[str] = Query(default=None, description="Filter by action: register | login | logout"),
    skip:       int           = Query(default=0,    ge=0,   description="Number of records to skip"),
    limit:      int           = Query(default=50,   ge=1,   le=500, description="Max records to return (1–500)"),
    _admin: dict = Depends(require_admin),
):
    """Return activity records, newest first.

    All query parameters are optional:
    - **user_email** — exact match on the user_email field
    - **action**     — one of 'register', 'login', 'logout'
    - **skip/limit** — standard pagination (default: first 50 records)

    Validates *action* against the known set to avoid silent no-result
    queries from typos.
    """
    VALID_ACTIONS = {"register", "login", "logout"}
    if action is not None and action not in VALID_ACTIONS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"action must be one of: {', '.join(sorted(VALID_ACTIONS))}",
        )

    db = get_db()

    # Build filter document from whichever query params were supplied
    query: dict = {}
    if user_email:
        query["user_email"] = user_email
    if action:
        query["action"] = action

    cursor = db["activities"].find(query).sort("timestamp", -1).skip(skip).limit(limit)
    return [_format_activity(doc) async for doc in cursor]


# ---------------------------------------------------------------------------
# GET /api/activities/{activity_id}
# ---------------------------------------------------------------------------

@router.get("/{activity_id}", response_model=ActivityResponse)
async def get_activity(activity_id: str, _admin: dict = Depends(require_admin)):
    """Return a single activity record by its MongoDB ObjectId."""
    db = get_db()
    doc = await db["activities"].find_one({"_id": _object_id(activity_id)})
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Activity not found",
        )
    return _format_activity(doc)
