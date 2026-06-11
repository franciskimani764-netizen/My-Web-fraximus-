from fastapi import APIRouter, Request, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
import hashlib, logging
from datetime import datetime
from app.schemas import PageViewRequest, AnalyticsSummary
from app.database import get_db, PageView, ContactMessage, NewsletterSubscriber
from app.cache import cache_get, cache_set, cache_increment, track_active_visitor, get_active_visitor_count

router = APIRouter()
logger = logging.getLogger("fraximus.analytics")
SUMMARY_CACHE_KEY = "analytics:summary"
SUMMARY_TTL = 60

@router.post("/analytics/pageview")
async def track_pageview(request: Request, data: PageViewRequest, db: AsyncSession = Depends(get_db)):
ip = request.client.host
ip_hash = hashlib.sha256(ip.encode()).hexdigest()[:16]
await track_active_visitor(ip_hash)
await cache_increment(f"pageviews: {
  data.path
}", ttl = 86400)
await cache_increment("stats:total_views")
view = PageView(
  path = data.path, referrer = data.referrer,
  user_agent = request.headers.get("user-agent", "")[:500], ip_hash = ip_hash,
)
db.add(view)
return {
  "recorded": True
}

@router.get("/analytics/summary", response_model = AnalyticsSummary)
async def get_summary(db: AsyncSession = Depends(get_db)):
cached = await cache_get(SUMMARY_CACHE_KEY)
if cached:
return AnalyticsSummary(**cached)

total_views = (await db.execute(select(func.count()).select_from(PageView))).scalar() or 0
contact_count = (await db.execute(select(func.count()).select_from(ContactMessage))).scalar() or 0
subscriber_count = (await db.execute(
  select(func.count()).select_from(NewsletterSubscriber).where(NewsletterSubscriber.is_active == True)
)).scalar() or 0

top_pages_result = await db.execute(
  select(PageView.path, func.count(PageView.id).label("views"))
  .group_by(PageView.path).order_by(func.count(PageView.id).desc()).limit(5)
)
top_pages = [{
  "path": r.path, "views": r.views
} for r in top_pages_result]
active_visitors = await get_active_visitor_count()

summary = {
  "total_views": total_views, "active_visitors": active_visitors,
  "top_pages": top_pages, "contact_count": contact_count,
  "subscriber_count": subscriber_count, "last_updated": datetime.utcnow().isoformat(),
}
await cache_set(SUMMARY_CACHE_KEY, summary, ttl = SUMMARY_TTL)
return AnalyticsSummary(**summary)

@router.get("/analytics/active")
async def active_visitors():
return {
  "active_visitors": await get_active_visitor_count()}