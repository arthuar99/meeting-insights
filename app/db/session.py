from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

# Engine (بيمثل الاتصال بقاعدة البيانات)
engine = create_engine(
    settings.SQLALCHEMY_DATABASE_URI,
    pool_pre_ping=True
)

# SessionLocal = factory بيرجع جلسة مرتبطة بالـ engine
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)
