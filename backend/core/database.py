"""MongoDB connection management using Motor (async driver).

Exposes a single `get_db()` helper that returns the active database handle.
The connection is opened once on application startup and closed on shutdown
via the lifecycle hooks registered in main.py.
"""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from core.config import MONGODB_URI, DATABASE_NAME

# Module-level client — initialised in connect_db(), torn down in close_db()
_client: AsyncIOMotorClient | None = None


async def connect_db() -> None:
    """Open the MongoDB connection. Called by FastAPI's startup event."""
    global _client
    _client = AsyncIOMotorClient(MONGODB_URI)
    # Ping the deployment to surface connection errors early
    await _client.admin.command("ping")
    print(f"[DB] Connected to MongoDB — database: '{DATABASE_NAME}'")


async def close_db() -> None:
    """Close the MongoDB connection. Called by FastAPI's shutdown event."""
    global _client
    if _client is not None:
        _client.close()
        _client = None
        print("[DB] MongoDB connection closed")


def get_db() -> AsyncIOMotorDatabase:
    """Return the active database handle.

    Raises RuntimeError if called before connect_db() has succeeded,
    which prevents silent failures from uninitialized connections.
    """
    if _client is None:
        raise RuntimeError("Database client is not initialised. Call connect_db() first.")
    return _client[DATABASE_NAME]
