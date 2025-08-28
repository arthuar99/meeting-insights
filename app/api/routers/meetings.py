from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List
import os, re, tempfile

from app.api.deps import get_db, get_current_user
from app.db import models
from app.schemas.meeting import MeetingCreate, MeetingOut

# تحويلات الأنواع
from striprtf.striprtf import rtf_to_text
import docx2txt
from docx import Document

router = APIRouter(prefix="/meetings", tags=["meetings"])

MAX_BYTES = 10 * 1024 * 1024  # 10MB
ALLOWED_EXT = {".txt", ".rtf", ".doc", ".docx"}
ALLOWED_CT = {
    "text/plain",
    "application/rtf",
    "text/rtf",
    "application/msword",  # .doc
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",  # .docx
}


@router.get("/", response_model=List[MeetingOut])
def get_meetings(
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """Get all meetings for the current user."""
    meetings = (
        db.query(models.Meeting)
        .filter(models.Meeting.created_by == user.id)
        .order_by(models.Meeting.date.desc())
        .all()
    )
    return meetings


@router.get("/{meeting_id}", response_model=MeetingOut)
def get_meeting(
    meeting_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """Get a specific meeting by ID."""
    meeting = (
        db.query(models.Meeting)
        .filter(models.Meeting.id == meeting_id, models.Meeting.created_by == user.id)
        .first()
    )
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return meeting


@router.post("/", response_model=MeetingOut)
def create_meeting(
    payload: MeetingCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    meeting = models.Meeting(
        title=payload.title,
        team=payload.team,
        date=datetime.now(),
        created_by=user.id,
    )
    db.add(meeting)
    db.commit()
    db.refresh(meeting)
    return meeting


# -------- Helpers for text extraction --------
def _clean_text(s: str) -> str:
    s = s.replace("\r", "\n")
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def _from_txt(raw: bytes) -> str:
    return raw.decode("utf-8", errors="ignore")


def _from_rtf(raw: bytes) -> str:
    # حاول تحويل RTF حقيقيًا؛ لو فشل استخدم fallback regex
    try:
        return rtf_to_text(raw.decode("utf-8", errors="ignore"))
    except Exception:
        t = raw.decode("utf-8", errors="ignore")
        t = re.sub(r"\\[a-zA-Z]+\d* ?|{\\.*?}|}|{", "", t)
        return t


def _from_docx(raw: bytes) -> str:
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=True) as tmp:
        tmp.write(raw)
        tmp.flush()
        try:
            text = docx2txt.process(tmp.name) or ""
        except Exception:
            # fallback
            d = Document(tmp.name)
            text = "\n".join(p.text for p in d.paragraphs)
    return text


def _from_doc(raw: bytes) -> str:
    # يتطلب textract + antiword
    try:
        import textract  # noqa: WPS433
    except Exception:
        raise HTTPException(
            status_code=415,
            detail="DOC is supported but requires 'textract' (+ antiword) on the server.",
        )
    with tempfile.NamedTemporaryFile(suffix=".doc", delete=True) as tmp:
        tmp.write(raw)
        tmp.flush()
        return textract.process(tmp.name).decode("utf-8", errors="ignore")


@router.post("/{meeting_id}/upload")
async def upload_transcript(
    meeting_id: int,
    file: UploadFile = File(...),
    overwrite: bool = Query(True, description="Update existing transcript if present"),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """
    Upload a transcript file. Supports TXT, RTF, DOC, DOCX (<=10MB).
    - Validates meeting ownership: meeting.created_by == current user OR user is admin.
    - If overwrite=false and transcript exists -> 400.
    """
    # تحقق من الاجتماع + الملكية
    meeting = db.query(models.Meeting).filter(models.Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    if meeting.created_by != user.id and user.role != models.Role.admin:
        raise HTTPException(status_code=403, detail="Not authorized to modify this meeting")

    # فحص الاسم/الحجم/النوع
    filename = (file.filename or "").strip()
    if not filename:
        raise HTTPException(status_code=400, detail="No file provided")

    _, ext = os.path.splitext(filename)
    ext = ext.lower()

    if ext not in ALLOWED_EXT:
        raise HTTPException(
            status_code=415, detail="Unsupported file type. Allowed: TXT, RTF, DOC, DOCX"
        )

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File too large. Max is 10MB")

    # content-type تحقّق ليّن (بعض المتصفحات ترسله غلط)
    ct = (file.content_type or "").lower()
    if ct and ct not in ALLOWED_CT:
        # نسمح لو الامتداد من قائمة المسموح
        pass

    # حوّل للنص حسب الامتداد
    try:
        if ext == ".txt":
            text = _from_txt(data)
        elif ext == ".rtf":
            text = _from_rtf(data)
        elif ext == ".docx":
            text = _from_docx(data)
        elif ext == ".doc":
            text = _from_doc(data)
        else:
            raise HTTPException(status_code=415, detail="Unsupported file type")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {type(e).__name__}: {e}")

    text = _clean_text(text)
    if len(text) < 10:
        raise HTTPException(
            status_code=400, detail="File content is too short or contains no readable text"
        )

    # موجود Transcript إدارة
    existing = (
        db.query(models.Transcript)
        .filter(models.Transcript.meeting_id == meeting_id)
        .first()
    )

    try:
        if existing:
            if not overwrite:
                raise HTTPException(
                    status_code=400, detail="Transcript already exists for this meeting"
                )
            # Model `Transcript` uses `content` column
            existing.content = text
        else:
            # Persist using `content` field
            db.add(models.Transcript(meeting_id=meeting_id, content=text))

        db.commit()

        # أعِد بعض الميتاداتا
        payload = {
            "message": "Transcript uploaded" if not existing else "Transcript updated",
            "meeting_id": meeting_id,
            "content_length": len(text),
            "ext": ext,
        }
        # أرجع id لو موجود
        tr = (
            existing
            or db.query(models.Transcript)
            .filter(models.Transcript.meeting_id == meeting_id)
            .first()
        )
        if tr:
            payload["transcript_id"] = tr.id
        return payload

    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to save transcript: {e}")


@router.delete("/{meeting_id}")
def delete_meeting(
    meeting_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """Delete a meeting and all associated data."""
    meeting = (
        db.query(models.Meeting)
        .filter(models.Meeting.id == meeting_id, models.Meeting.created_by == user.id)
        .first()
    )
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    try:
        # بسبب قيود FK ممكن نستخدم cascade=delete-orphan في الموديل،
        # لكن للاطمئنان نمسح يدويًا.
        db.query(models.ActionItem).filter(models.ActionItem.meeting_id == meeting_id).delete()
        db.query(models.Insights).filter(models.Insights.meeting_id == meeting_id).delete()
        db.query(models.Transcript).filter(models.Transcript.meeting_id == meeting_id).delete()
        db.delete(meeting)
        db.commit()
        return {"message": "Meeting deleted successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete meeting: {e}")
