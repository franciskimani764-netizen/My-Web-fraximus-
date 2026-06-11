from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, List
from datetime import datetime
import re

class ContactRequest(BaseModel):
name: str = Field(..., min_length = 2, max_length = 100)
email: EmailStr
phone: Optional[str] = Field(None, max_length = 20)
service: Optional[str] = Field(None, max_length = 100)
message: str = Field(..., min_length = 10, max_length = 2000)

@field_validator("name")
@classmethod
def clean_name(cls, v):
v = re.sub(r"<[^>]+>", "", v).strip()
if not v:
raise ValueError("Name cannot be empty")
return v

@field_validator("message")
@classmethod
def clean_message(cls, v):
return re.sub(r"<[^>]+>", "", v).strip()

@field_validator("phone")
@classmethod
def validate_phone(cls, v):
if v:
cleaned = re.sub(r"[\s\-\(\)]", "", v)
if not re.match(r"^\+?[\d]{7,15}$", cleaned):
raise ValueError("Invalid phone number format")
return v

model_config = {
  "str_strip_whitespace": True
}

class ContactResponse(BaseModel):
success: bool
message: str
ticket_id: Optional[int] = None

class NewsletterRequest(BaseModel):
email: EmailStr
name: Optional[str] = Field(None, max_length = 100)
model_config = {
  "str_strip_whitespace": True
}

class NewsletterResponse(BaseModel):
success: bool
message: str
already_subscribed: bool = False

class PageViewRequest(BaseModel):
path: str = Field(..., max_length = 255)
referrer: Optional[str] = Field(None, max_length = 500)

@field_validator("path")
@classmethod
def validate_path(cls, v):
if not v.startswith("/"):
raise ValueError("Path must start with /")
return v

class AnalyticsSummary(BaseModel):
total_views: int
active_visitors: int
top_pages: List[dict]
contact_count: int
subscriber_count: int
last_updated: datetime

class HealthResponse(BaseModel):
status: str
database: str
cache: str
version: str
uptime_seconds: float