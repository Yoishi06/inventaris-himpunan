"""FastAPI application factory."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from .config import get_settings
from .database import init_db, dispose_engine
from .routers import auth, categories, items, loans, members

settings = get_settings()

# ---------------------------------------------------------------------------
# Rate limiter
# ---------------------------------------------------------------------------
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables only in local development. Production uses Alembic
    # migrations; running create_all() on every cold start would cause
    # unintended schema changes on Supabase.
    if settings.app_env == "local":
        await init_db()
    yield
    # Release connection pool (important for serverless/Vercel cold starts).
    await dispose_engine()


app = FastAPI(
    title="HMTI Inventory API",
    version="1.0.0",
    lifespan=lifespan,
)

# Attach limiter and exception handler
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routes (all under /api/v1 to match the Laravel contract)
# ---------------------------------------------------------------------------
app.include_router(auth.router, prefix="/api/v1")
app.include_router(categories.router, prefix="/api/v1")
app.include_router(items.router, prefix="/api/v1")
app.include_router(loans.router, prefix="/api/v1")
app.include_router(members.router, prefix="/api/v1")


# ---------------------------------------------------------------------------
# Health check (Laravel /up equivalent)
# ---------------------------------------------------------------------------
@app.get("/up")
async def health():
    return {"status": "ok"}


@app.get("/")
async def root():
    return {"message": "HMTI Inventory API", "docs": "/docs"}
