from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
APP_NAME: str = "Fraximus Tech"
APP_ENV: str = "development"
DEBUG: bool = False
SECRET_KEY: str = "change-this-in-production"

HOST: str = "0.0.0.0"
PORT: int = 8000
WORKERS: int = 4

DATABASE_URL: str = "postgresql+asyncpg://fraximus:password@localhost:5432/fraximus_db"
DB_POOL_SIZE: int = 20
DB_MAX_OVERFLOW: int = 10
DB_POOL_TIMEOUT: int = 30
DB_POOL_RECYCLE: int = 1800

REDIS_URL: str = "redis://localhost:6379/0"
CACHE_TTL: int = 300
SESSION_TTL: int = 86400

RATE_LIMIT_CONTACT: str = "5/minute"
RATE_LIMIT_NEWSLETTER: str = "3/minute"
RATE_LIMIT_API: str = "100/minute"

SMTP_HOST: str = "smtp.gmail.com"
SMTP_PORT: int = 587
SMTP_USER: str = "franciskimani764@gmail.com"
SMTP_PASSWORD: str = ""
EMAIL_FROM: str = "Fraximus Tech <franciskimani764@gmail.com>"

ALLOWED_ORIGINS: List[str] = [
  "http://localhost:3000",
  "http://localhost:8000",
  "https://fraximus.tech",
  "https://www.fraximus.tech",
]

BCRYPT_ROUNDS: int = 12
ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

class Config:
env_file = ".env"
case_sensitive = True

settings = Settings()