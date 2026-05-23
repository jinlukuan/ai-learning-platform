from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models import Conversation, GradeSubject, Message, User
from auth import get_current_user
from services.ai_service import get_ai_response

router = APIRouter(prefix="/api/chat", tags=["chat"])


class CreateConversationRequest(BaseModel):
    grade_subject_id: int
    title: str = "新对话"


class SendMessageRequest(BaseModel):
    content: str


@router.post("/conversations")
def create_conversation(
    req: CreateConversationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new conversation."""
    conv = Conversation(
        user_id=current_user.id,
        grade_subject_id=req.grade_subject_id,
        title=req.title,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return {
        "id": conv.id,
        "user_id": conv.user_id,
        "grade_subject_id": conv.grade_subject_id,
        "title": conv.title,
        "created_at": conv.created_at.isoformat() if conv.created_at else None,
        "updated_at": conv.updated_at.isoformat() if conv.updated_at else None,
    }


@router.get("/conversations")
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all conversations for the current user."""
    convs = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )
    return [
        {
            "id": c.id,
            "title": c.title,
            "grade_subject_id": c.grade_subject_id,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        }
        for c in convs
    ]


@router.get("/conversations/{conversation_id}/messages")
def get_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all messages in a conversation."""
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在")
    if conv.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权查看此对话")

    messages = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
        .all()
    )
    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in messages
    ]


@router.post("/conversations/{conversation_id}/messages")
async def send_message(
    conversation_id: int,
    req: SendMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Send a message in a conversation and get AI response."""
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在")
    if conv.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权操作此对话")

    # Save user message
    user_msg = Message(
        conversation_id=conversation_id,
        role="user",
        content=req.content,
    )
    db.add(user_msg)

    # Get AI response
    history = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
        .all()
    )
    history_list = [{"role": m.role, "content": m.content} for m in history]

    # Resolve subject name & grade for personalized AI teacher
    gs = db.query(GradeSubject).filter(GradeSubject.id == conv.grade_subject_id).first()
    subject_name = gs.subject.name if gs and gs.subject else None
    grade_name = gs.grade.name if gs and gs.grade else None

    # AI teacher searches the web for authoritative knowledge
    search_context = ""
    try:
        from services.search_service import search_subject_knowledge
        search_context = search_subject_knowledge(subject_name or "", grade_name or "")
        if search_context and "没有找到" not in search_context and "搜索服务暂时" not in search_context:
            # Truncate to avoid token limits
            if len(search_context) > 2000:
                search_context = search_context[:2000] + "..."
    except Exception:
        search_context = ""

    ai_content = await get_ai_response(
        message=req.content,
        conversation_history=history_list,
        subject_name=subject_name,
        search_context=search_context,
    )

    # Save AI response
    ai_msg = Message(
        conversation_id=conversation_id,
        role="assistant",
        content=ai_content,
    )
    db.add(ai_msg)

    # Update conversation timestamp
    conv.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(user_msg)
    db.refresh(ai_msg)

    return {
        "id": ai_msg.id,
        "role": ai_msg.role,
        "content": ai_content,
        "created_at": ai_msg.created_at.isoformat() if ai_msg.created_at else None,
    }


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a conversation and all its messages."""
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在")
    if conv.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权删除此对话")

    # Delete all messages first
    db.query(Message).filter(Message.conversation_id == conversation_id).delete()
    db.delete(conv)
    db.commit()

    return {"message": "对话已删除"}
