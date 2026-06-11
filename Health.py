from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import time, logging
from app.schemas import HealthResponse
from app.database import get_db
from app.cache import get_cache

router = APIRouter()
logger = logging.getLogger("fraximus.health")
START_TIME = time.time()

@router.get("/health", response_model = HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)):
db_status = "ok"
try:
await db.execute(text("SELECT 1"))
except Exception as e:
db_status = f"error: {
  e
}"

cache_status = "ok"
try:
await get_cache().ping()
except Exception as e:
cache_status = f"error: {
  e
}"

overall = "healthy" if db_status == "ok" and cache_status == "ok" else "degraded"
return HealthResponse(
  status = overall, database = db_status, cache = cache_status,
  version = "1.0.0", uptime_seconds = round(time.time() - START_TIME, 1),
)

@router.get("/ping")
async def ping():
return {
  "pong": True, "ts": time.time()}