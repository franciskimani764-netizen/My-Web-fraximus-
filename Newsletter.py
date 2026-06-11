from fastapi import APIRouter, Request, Depends, BackgroundTasks, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import secrets, smtplib, logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from app.schemas import NewsletterRequest, NewsletterResponse
from app.database import get_db, NewsletterSubscriber
from app.cache import cache_increment
from app.config import settings
from app.main import limiter

router = APIRouter()
logger = logging.getLogger("fraximus.newsletter")

def send_welcome_email(email, name, confirm_token):
if not settings.SMTP_PASSWORD:
return
try:
msg = MIMEMultipart("alternative")
msg["Subject"] = "Welcome to Fraximus Tech ✦"
msg["From"] = settings.EMAIL_FROM
msg["To"] = email
confirm_url = f"https://fraximus.tech/api/newsletter/confirm/ {
  confirm_token
}"
html = f"""
        <div style="font-family:sans-serif;max-width:600px;background:#000;color:#fff;padding:40px;border-radius:16px;">
          <h1>Fraximus <span style="color:#b47fff;">✦</span> Tech</h1>
          <p>Welcome, {
  name or 'Friend'
}!</p>
          <a href=" {
  confirm_url
}" style="display:inline-block;margin-top:28px;padding:14px 32px;background:#7c3aed;color:#fff;border-radius:50px;text-decoration:none;">
            CONFIRM SUBSCRIPTION →
          </a>
        </div>"""
msg.attach(MIMEText(html, "html"))
with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
server.starttls()
server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
server.send_message(msg)
except Exception as e:
logger.error(f"Welcome email failed: {
  e
}")

@router.post("/newsletter/subscribe", response_model = NewsletterResponse)
@limiter.limit(settings.RATE_LIMIT_NEWSLETTER)
async def subscribe(
  request: Request, data: NewsletterRequest,
  background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db),
):
result = await db.execute(select(NewsletterSubscriber).where(NewsletterSubscriber.email == data.email))
existing = result.scalar_one_or_none()

if existing:
if existing.is_active:
return NewsletterResponse(success = True, message = "Already subscribed!", already_subscribed = True)
existing.is_active = True
return NewsletterResponse(success = True, message = "Welcome back! Subscription reactivated.")

token = secrets.token_urlsafe(32)
subscriber = NewsletterSubscriber(email = data.email, name = data.name, ip_address = request.client.host, confirm_token = token)
db.add(subscriber)
await db.flush()
background_tasks.add_task(send_welcome_email, data.email, data.name or "", token)
await cache_increment("stats:newsletter_total")
return NewsletterResponse(success = True, message = "Subscribed! Check your email to confirm.")

@router.get("/newsletter/confirm/{token}")
async def confirm_subscription(token: str, db: AsyncSession = Depends(get_db)):
result = await db.execute(select(NewsletterSubscriber).where(NewsletterSubscriber.confirm_token == token))
sub = result.scalar_one_or_none()
if not sub:
raise HTTPException(status_code = 404, detail = "Invalid confirmation link")
sub.confirmed = True
sub.confirm_token = None
return {
  "success": True, "message": "Email confirmed! Welcome to Fraximus Tech."
}

@router.get("/newsletter/unsubscribe/{email}")
async def unsubscribe(email: str, db: AsyncSession = Depends(get_db)):
result = await db.execute(select(NewsletterSubscriber).where(NewsletterSubscriber.email == email))
sub = result.scalar_one_or_none()
if sub:
sub.is_active = False
return {
  "success": True, "message": "You have been unsubscribed."
}