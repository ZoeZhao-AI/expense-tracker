"""Activity MongoDB document model.

Each document records a single auth action (register / login / logout)
performed by a user. Written by the auth router and queried by the
activities router (admin only).
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from bson import ObjectId

from models.user import PyObjectId  # reuse the shared ObjectId helper


class ActivityDocument(BaseModel):
    """Represents an activity document as stored in MongoDB."""

    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    user_id: str        # string form of the user's ObjectId
    user_email: str
    action: str         # "register" | "login" | "logout"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    ip_address: str

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
    }
