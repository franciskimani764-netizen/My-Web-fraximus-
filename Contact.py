from fastapi import APIRouter, Request, Depends, BackgroundTasks, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
import hashlib, smtplib, logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from app.schemas import ContactRequest, ContactResponse
from app.database import get_db, ContactMessage
from app.cache import is_duplicate, cache_increment
from app.config import settings
from app.main import limiter

router = APIRouter()
logger = logging.getLogger("fraximus.contact")

def send_email_notification(name, email, message, service):
if not settings.SMTP_PASSWORD:
return
try:
msg = MIMEMultipart("alternative")
msg["Subject"] = f"New Contact: {
  service or 'General'
} from {
  name
}"
msg["From"] = settings.EMAIL_FROM
msg["To"] = settings.SMTP_USER
html = f"""
        <div style="font-family:sans-serif;max-width:600px;background:#0f0f0f;color:#fff;padding:32px;border-radius:12px;">
          <h2 style="color:#b47fff;">New Contact Message</h2>
          <p><strong>Name:</strong> {
  name
}</p>
          <p><strong>Email:</strong> {
  email
}</p>
          <p><strong>Service:</strong> {
  service or 'Not specified'
}</p>
          <div style="margin-top:16px;padding:16px;background:#1a1a1a;border-radius:8px;">
            <p style="color:#ccc;"> {
  message
}</p>
          </div>
        </div>"""
msg.attach(MIMEText(html, "html"))
with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
server.starttls()
server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
server.send_message(msg)
except Exception as e:
logger.error(f"Email send failed: {
  e
}")

@router.post("/contact", response_model = ContactResponse)
@limiter.limit(settings.RATE_LIMIT_CONTACT)
async def submit_contact(
  request: Request,
  data: ContactRequest,
  background_tasks: BackgroundTasks,
  db: AsyncSession = Depends(get_db),
):
client_ip = request.client.host
fingerprint = hashlib.sha256(f" {
  data.email
}: {
  client_ip
}".encode()).hexdigest()
if await is_duplicate(fingerprint, ttl = 60):
raise HTTPException(status_code = 429, detail = "Please wait before submitting again.")

contact = ContactMessage(
  name = data.name, email = data.email, phone = data.phone,
  service = data.service, message = data.message, ip_address = client_ip,
)
db.add(contact)
await db.flush()
ticket_id = contact.id

background_tasks.add_task(send_email_notification, data.name, data.email, data.message, data.service)
await cache_increment("stats:contact_total")

return ContactResponse(success = True, message = "Message received. We'll respond within 24 hours.", ticket_id = ticket_id)

@router.get("/contact/count")
async def contact_count(db: AsyncSession = Depends(get_db)):
result = await db.execute(select(func.count()).select_from(ContactMessage))
return {
  "total_contacts": result.scalar()}