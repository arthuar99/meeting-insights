# app/api/routers/users.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List
from app.schemas.user import UserCreate, UserOut
from app.schemas.action_item import ActionItemOut
from app.core.security import get_password_hash
from app.api.deps import get_db, get_current_user
from app.db import models

router = APIRouter(prefix="/users", tags=["users"])

@router.post("/", response_model=UserOut)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
  
    existing = db.query(models.User).filter(models.User.email == payload.email).first()
    if existing:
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


@router.get("/me/tasks", response_model=List[ActionItemOut])
def get_my_tasks(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Get all action items assigned to the current user (convenience endpoint)."""
    
    # Get all action items assigned to the current user with meeting details
    action_items = db.query(models.ActionItem).options(
        joinedload(models.ActionItem.meeting)
    ).filter(
        models.ActionItem.assigned_to == current_user.name
    ).order_by(models.ActionItem.created_at.desc()).all()
    
    return action_items


@router.get("/{user_id}/tasks", response_model=List[ActionItemOut])
def get_user_tasks(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Get all action items assigned to a specific user."""
    
    # Check if the requested user exists
    target_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Authorization check: users can only see their own tasks, unless they are admin
    if current_user.id != user_id and current_user.role != models.Role.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this user's tasks"
        )
    
    # Get all action items assigned to the user with meeting details
    action_items = db.query(models.ActionItem).options(
        joinedload(models.ActionItem.meeting)
    ).filter(
        models.ActionItem.assigned_to == target_user.name
    ).order_by(models.ActionItem.created_at.desc()).all()
    
    return action_items
