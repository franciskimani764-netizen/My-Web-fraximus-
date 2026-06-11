import redis.asyncio as aioredis
import json
import hashlib
import logging
from typing import Any, Optional
from app.config import settings

logger = logging.getLogger("fraximus.cache")
redis_client: Optional[aioredis.Redis] = None

async def init_cache():
global redis_client
redis_client = aioredis.from_url(
  settings.REDIS_URL,
  encoding = "utf-8",
  decode_responses = True,
  max_connections = 50,
  socket_connect_timeout = 5,
  socket_timeout = 5,
  retry_on_timeout = True,
)
await redis_client.ping()
logger.info("✅ Redis cache connected")

async def close_cache():
if redis_client:
await redis_client.aclose()

def get_cache() -> aioredis.Redis:
return redis_client

async def cache_get(key: str) -> Optional[Any]:
try:
value = await redis_client.get(key)
if value:
return json.loads(value)
return None
except Exception as e:
logger.warning(f"Cache GET failed: {
  e
}")
return None

async def cache_set(key: str, value: Any, ttl: int = settings.CACHE_TTL):
try:
await redis_client.setex(key, ttl, json.dumps(value))
except Exception as e:
logger.warning(f"Cache SET failed: {
  e
}")

async def cache_delete(key: str):
try:
await redis_client.delete(key)
except Exception as e:
logger.warning(f"Cache DELETE failed: {
  e
}")

async def cache_increment(key: str, ttl: int = 3600) -> int:
try:
pipe = redis_client.pipeline()
await pipe.incr(key)
await pipe.expire(key, ttl)
results = await pipe.execute()
return results[0]
except Exception as e:
logger.warning(f"Cache INCREMENT failed: {
  e
}")
return 0

async def is_duplicate(fingerprint: str, ttl: int = 60) -> bool:
key = f"dedup: {
  fingerprint
}"
result = await redis_client.set(key, "1", ex = ttl, nx = True)
return result is None

async def track_active_visitor(ip_hash: str):
key = f"active_visitors: {
  ip_hash
}"
await redis_client.setex(key, 300, "1")

async def get_active_visitor_count() -> int:
try:
keys = await redis_client.keys("active_visitors:*")
return len(keys)
except Exception:
return 0