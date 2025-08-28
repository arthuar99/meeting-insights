from fastapi import FastAPI, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from app.api.routers import auth, users, meetings, insights, action_items
from app.db.init_db import init_db
from app.core.config import settings

app = FastAPI(title="meeting-insights-api")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

# DEVELOPMENT ONLY: Disable JWT authentication when ENV=dev
# This override allows development without requiring JWT tokens
# WARNING: This must NEVER be enabled in production!
if settings.ENV == "dev":
    from sqlalchemy.orm import Session
    from app.api import deps
    from app.db.session import SessionLocal
    from app.db import models
    from app.core.security import get_password_hash

    def _dev_current_user():
        """Return a user from DB without JWT. Create Dev Admin if none exist."""
        db: Session = SessionLocal()
        try:
            user = db.query(models.User).first()
            if not user:
                user = models.User(
                    name="Dev Admin",
                    email="dev@example.com",
                    hashed_password=get_password_hash("dev"),
                    role=models.Role.admin,
                )
                db.add(user)
                db.commit()
                db.refresh(user)
            return user
        finally:
            db.close()

    app.dependency_overrides[deps.get_current_user] = _dev_current_user

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Frontend Routes
from app.api.deps import get_current_user_optional
from app.db.session import SessionLocal
from sqlalchemy import text

@app.get("/")
def home(request: Request, current_user = Depends(get_current_user_optional)):
    return templates.TemplateResponse("dashboard.html", {
        "request": request, 
        "current_user": current_user
    })

@app.get("/login")
def login_page(request: Request, current_user = Depends(get_current_user_optional)):
    return templates.TemplateResponse("login.html", {
        "request": request, 
        "current_user": current_user
    })

@app.get("/register")
def register_page(request: Request, current_user = Depends(get_current_user_optional)):
    return templates.TemplateResponse("register.html", {
        "request": request, 
        "current_user": current_user
    })

@app.get("/dashboard")
def dashboard_page(request: Request, current_user = Depends(get_current_user_optional)):
    return templates.TemplateResponse("dashboard.html", {
        "request": request, 
        "current_user": current_user
    })

@app.get("/meeting/{meeting_id}")
def meeting_page(request: Request, meeting_id: int, current_user = Depends(get_current_user_optional)):
    return templates.TemplateResponse("meeting.html", {
        "request": request, 
        "meeting_id": meeting_id,
        "current_user": current_user
    })

@app.get("/tasks")
def tasks_page(request: Request, current_user = Depends(get_current_user_optional)):
    return templates.TemplateResponse("my_tasks.html", {
        "request": request, 
        "current_user": current_user
    })

# API Status endpoint
@app.get("/api/status")
def api_status():
    return {"status": "ok"}


@app.get("/health")
def health():
    """Lightweight health check. Returns app env and database connectivity."""
    db_ok = False
    try:
        db = SessionLocal()
        # simple lightweight probe
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    finally:
        try:
            db.close()
        except Exception:
            pass

    return {"status": "ok", "env": settings.ENV, "db": db_ok}



# Routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(meetings.router)
app.include_router(insights.router)
app.include_router(action_items.router)
