"""FastAPI application entrypoint with CORS, rate limiting, and lifecycle hooks."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.router import api_router
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.limiter import limiter
from app.services.seed_service import seed_initial_data


settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure storage directories exist
    for sub in ("images", "gradcam", "reports"):
        (settings.storage_path / sub).mkdir(parents=True, exist_ok=True)
    # Create tables if running in dev/standalone without pre-migrated DB, then seed
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "Academic Research Prototype: Deep Learning Medical Image Analysis (Chest X-Ray + Grad-CAM) "
        "integrated with Blockchain-Secured Electronic Health Records."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "healthy", "service": settings.APP_NAME}
