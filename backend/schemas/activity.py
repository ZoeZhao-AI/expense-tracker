"""Request/response schemas for activity-related API endpoints.

ActivityResponse is used when the admin queries the activity log.
ActivityCreate is used internally by the auth router to insert a new record —
it is never sent directly by a client.
"""

from pydantic import BaseModel
from datetime import datetime


class ActivityCreate(BaseModel):
    """Internal schema used by the auth router to log an action.

    Not exposed as a request body — the router constructs this itself
    from the authenticated user context and the incoming request.
    """

    user_id: str
    user_email: str
    action: str         # "register" | "login" | "logout"
    ip_address: str


class ActivityResponse(BaseModel):
    """Activity data returned in API responses."""

    id: str
    user_id: str
    user_email: str
    action: str
    timestamp: datetime
    ip_address: str
