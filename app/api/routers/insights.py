from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import get_db, get_current_user
from app.db import models
from app.schemas.insights import InsightsOut
from app.services.nlp import summarize, sentiment, extract_action_items
from app.core.config import settings

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("/meetings/{meeting_id}", response_model=InsightsOut)
def get_meeting_insights(
    meeting_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """Get insights for a meeting by analyzing its transcript."""
    
    # Check if meeting exists
    meeting = db.query(models.Meeting).filter(models.Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    
    # Get the transcript
    transcript = db.query(models.Transcript).filter(
        models.Transcript.meeting_id == meeting_id
    ).first()
    
    if not transcript or not transcript.content:
        raise HTTPException(
            status_code=404, 
            detail="No transcript found for this meeting"
        )
    
    # Check if insights already exist in database
    existing_insights = db.query(models.Insights).filter(
        models.Insights.meeting_id == meeting_id
    ).first()
    
    if existing_insights:
        # Return cached insights
        action_items_records = db.query(models.ActionItem).filter(
            models.ActionItem.meeting_id == meeting_id
        ).all()
        
        action_items = [
            {"description": item.description}
            for item in action_items_records
        ]
        
        return InsightsOut(
            summary=existing_insights.summary,
            sentiment=existing_insights.sentiment,
            action_items=action_items
        )
    
    # Analyze the transcript using NLP services
    try:
        # Generate summary
        summary_text = summarize(transcript.content, settings.SUMMARIZER_MODEL)
        
        # Analyze sentiment
        sentiment_result = sentiment(transcript.content, settings.SENTIMENT_MODEL)
        
        # Extract action items
        action_items_data = extract_action_items(transcript.content)
        
        # Save insights to database
        insights = models.Insights(
            meeting_id=meeting_id,
            summary=summary_text,
            sentiment=sentiment_result
        )
        db.add(insights)
        db.commit()
        db.refresh(insights)
        
        # Save action items to database
        for item_data in action_items_data:
            action_item = models.ActionItem(
                meeting_id=meeting_id,
                description=item_data["description"]
            )
            db.add(action_item)
        
        db.commit()
        
        return InsightsOut(
            summary=summary_text,
            sentiment=sentiment_result,
            action_items=action_items_data
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error analyzing transcript: {str(e)}"
        )
