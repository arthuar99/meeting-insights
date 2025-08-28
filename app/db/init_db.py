from app.db.session import engine
from app.db.base import Base
from app.db import models  # noqa: F401  (ده بيضمن تحميل كل الموديلات)

def init_db():
    Base.metadata.create_all(bind=engine)
