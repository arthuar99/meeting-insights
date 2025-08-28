from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List
from app.api.deps import get_db, get_current_user
from app.db import models
from app.schemas.action_item import ActionItemCreate, ActionItemUpdate, ActionItemOut

router = APIRouter(prefix="/action-items", tags=["action-items"])


@router.get("/{action_item_id}", response_model=ActionItemOut)
def get_action_item(
    action_item_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Get details of a specific action item by ID."""
    
    # Get action item with meeting details
    action_item = db.query(models.ActionItem).options(
        joinedload(models.ActionItem.meeting)
    ).filter(models.ActionItem.id == action_item_id).first()
    
    if not action_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Action item not found"
        )
    
    # Check if user has access to this action item
    # User can access if they created the meeting OR if they are assigned to the task
    meeting = action_item.meeting
    if (meeting.created_by != current_user.id and 
        action_item.assigned_to != current_user.name and
        current_user.role != models.Role.admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this action item"
        )
    
    return action_item


@router.patch("/{action_item_id}", response_model=ActionItemOut)
def update_action_item(
    action_item_id: int,
    payload: ActionItemUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Update action item (assigned_to, deadline, description)."""
    
    # Get action item with meeting details
    action_item = db.query(models.ActionItem).options(
        joinedload(models.ActionItem.meeting)
    ).filter(models.ActionItem.id == action_item_id).first()
    
    if not action_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Action item not found"
        )
    
    # Check permissions: only meeting creator or assigned user can update
    meeting = action_item.meeting
    if (meeting.created_by != current_user.id and 
        action_item.assigned_to != current_user.name and
        current_user.role != models.Role.admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this action item"
        )
    
    # Update only provided fields
    update_data = payload.dict(exclude_unset=True)
    
    try:
        for field, value in update_data.items():
            setattr(action_item, field, value)
        
        db.commit()
        db.refresh(action_item)
        
        return action_item
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update action item: {str(e)}"
        )


@router.delete("/{action_item_id}")
def delete_action_item(
    action_item_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Delete a specific action item."""
    
    # Get action item with meeting details
    action_item = db.query(models.ActionItem).options(
        joinedload(models.ActionItem.meeting)
    ).filter(models.ActionItem.id == action_item_id).first()
    
    if not action_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Action item not found"
        )
    
    # Check permissions: only meeting creator or admin can delete
    meeting = action_item.meeting
    if (meeting.created_by != current_user.id and 
        current_user.role != models.Role.admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only meeting creator or admin can delete action items"
        )
    
    try:
        db.delete(action_item)
        db.commit()
        
        return {"message": "Action item deleted successfully"}
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete action item: {str(e)}"
        )


@router.post("/", response_model=ActionItemOut)
def create_action_item(
    payload: ActionItemCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Create a new action item."""
    
    # Check if meeting exists and user has access
    meeting = db.query(models.Meeting).filter(
        models.Meeting.id == payload.meeting_id
    ).first()
    
    if not meeting:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meeting not found"
        )
    
    # Only meeting creator or admin can create action items
    if (meeting.created_by != current_user.id and 
        current_user.role != models.Role.admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only meeting creator or admin can create action items"
        )
    
    try:
        action_item = models.ActionItem(
            description=payload.description,
            assigned_to=payload.assigned_to,
            deadline=payload.deadline,
            meeting_id=payload.meeting_id
        )
        
        db.add(action_item)
        db.commit()
        db.refresh(action_item)
        
        # Load the meeting relationship for the response
        action_item = db.query(models.ActionItem).options(
            joinedload(models.ActionItem.meeting)
        ).filter(models.ActionItem.id == action_item.id).first()
        
        return action_item
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create action item: {str(e)}"
        )
