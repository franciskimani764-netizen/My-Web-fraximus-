Fraximus Tech — Production Backend
FastAPI + async PostgreSQL + Redis caching + Rate limiting
Designed to handle 100,000+ concurrent users


from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import logging
import time

from app.routers import contact, newsletter, analytics, health
from app.database import init_db, close_db
from app.cache import init_cache, close_cache
from app.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
logger = logging.getLogger("fraximus")

limiter = Limiter(key_func=get_remote_address)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Starting Fraximus Tech backend...")
    await init_db()
    await init_cache()
    logger.info("✅ Database & cache ready")
    yield
    logger.info("🛑 Shutting down...")
    await close_db()
    await close_cache()

app = FastAPI(
    title="Fraximus Tech API",
    description="Production-grade backend for 100,000+ users",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration = (time.perf_counter() - start) * 1000
    logger.info(f"{request.method} {request.url.path} → {response.status_code} ({duration:.1f}ms)")
    response.headers["X-Response-Time"] = f"{duration:.1f}ms"
    response.headers["X-Powered-By"] = "Fraximus Tech"
    return response

app.include_router(health.router,     prefix="/api", tags=["Health"])
app.include_router(contact.router,    prefix="/api", tags=["Contact"])
app.include_router(newsletter.router, prefix="/api", tags=["Newsletter"])
app.include_router(analytics.router,  prefix="/api", tags=["Analytics"])

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    with open("static/index.html", "r") as f:
        return HTMLResponse(content=f.read())

@app.exception_handler(404)
async def not_found(request: Request, exc):
    return JSONResponse(status_code=404, content={"error": "Route not found"})

@app.exception_handler(500)
async def server_error(request: Request, exc):
    logger.error(f"Internal error: {exc}")
    return JSONResponse(status_code=500, content={"error": "Internal server
    error"})