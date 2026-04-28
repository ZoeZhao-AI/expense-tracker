"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.database import connect_db, close_db
from routers import auth, users, activities

app = FastAPI(title="Expense Tracker API", version="1.0.0")

# ---------------------------------------------------------------------------
# CORS — allow the Vite dev server (port 5173) to reach the API
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Database lifecycle
# ---------------------------------------------------------------------------
@app.on_event("startup")
async def startup():
    await connect_db()

@app.on_event("shutdown")
async def shutdown():
    await close_db()

# ---------------------------------------------------------------------------
# Routers — all routes share the /api prefix
# ---------------------------------------------------------------------------
app.include_router(auth.router,       prefix="/api/auth",       tags=["auth"])
app.include_router(users.router,      prefix="/api/users",      tags=["users"])
app.include_router(activities.router, prefix="/api/activities", tags=["activities"])


@app.get("/api/health")
async def health():
    return {"status": "ok"}
