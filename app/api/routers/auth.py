from fastapi import APIRouter, Depends, HTTPException, status, Form, Response, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session, load_only
from app.schemas.auth import Token, LoginRequest
from app.schemas.user import UserOut, UserCreate
from app.core.security import verify_password, create_access_token
from app.api.deps import get_db, get_current_user
from app.db import models
from app.core.security import get_password_hash

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, tags=["auth"])
def register(payload: UserCreate, db: Session = Depends(get_db)):
   
    if db.query(models.User).filter(models.User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = models.User(
        name=payload.name,
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        role=payload.role.value,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@router.post("/login")
def login_for_access_token(
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Login endpoint that accepts form data and sets cookies"""
    user = (
        db.query(models.User)
        .options(load_only("id", "email", "hashed_password", "role", "name"))
        .filter(models.User.email == form_data.username)
        .first()
    )
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = create_access_token(subject=user.email)
    
    # Set HTTP-only cookie for web frontend
    response.set_cookie(
        key="access_token",
        value=f"Bearer {access_token}",
        httponly=True,
        max_age=1800,  # 30 minutes
        expires=1800,
        samesite="lax",
        secure=False  # Set to True in production with HTTPS
    )
    
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/login-json", response_model=Token)
def login_json(data: LoginRequest, db: Session = Depends(get_db)):
    """JSON login endpoint for API clients"""
    user = (
        db.query(models.User)
        .options(load_only("id", "email", "hashed_password", "role", "name"))
        .filter(models.User.email == data.email)
        .first()
    )
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    return Token(access_token=create_access_token(subject=user.email))


@router.post("/logout")
def logout(response: Response):
    """Logout endpoint that clears cookies"""
    response.delete_cookie(key="access_token")
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserOut)
def get_current_user_info(
    current_user: models.User = Depends(get_current_user)
):
    """Get current user information"""
    return current_user
