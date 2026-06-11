from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, Index
from sqlalchemy.sql import func
import logging
from app.config import settings

logger = logging.getLogger("fraximus.db")

engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_timeout=settings.DB_POOL_TIMEOUT,
    pool_recycle=settings.DB_POOL_RECYCLE,
    pool_pre_ping=True,
    echo=settings.DEBUG,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

class Base(DeclarativeBase):
    pass

class ContactMessage(Base):
    __tablename__ = "contact_messages"
    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String(100), nullable=False)
    email      = Column(String(255), nullable=False, index=True)
    phone      = Column(String(20), nullable=True)
    service    = Column(String(100), nullable=True)
    message    = Column(Text, nullable=False)
    ip_address = Column(String(45), nullable=True)
    is_read    = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (Index("ix_contact_created_at", "created_at"),)

class NewsletterSubscriber(Base):
    __tablename__ = "newsletter_subscribers"
    id              = Column(Integer, primary_key=True, index=True)
    email           = Column(String(255), unique=True, nullable=False, index=True)
    name            = Column(String(100), nullable=True)
    is_active       = Column(Boolean, default=True)
    ip_address      = Column(String(45), nullable=True)
    confirmed       = Column(Boolean, default=False)
    confirm_token   = Column(String(64), nullable=True)
    subscribed_at   = Column(DateTime(timezone=True), server_default=func.now())
    unsubscribed_at = Column(DateTime(timezone=True), nullable=True)

class PageView(Base):
    __tablename__ = "page_views"
    id         = Column(Integer, primary_key=True, index=True)
    path       = Column(String(255), nullable=False, index=True)
    referrer   = Column(String(500), nullable=True)
    user_agent = Column(String(500), nullable=True)
    country    = Column(String(2), nullable=True)
    ip_hash    = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ Database tables ready")

async def close_db():
    await engine.dispose()

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()