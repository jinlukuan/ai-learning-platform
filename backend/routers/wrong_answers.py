from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db
from models import WrongAnswer, User, Question
from auth import get_current_user

router = APIRouter(prefix="/api/wrong-answers", tags=["wrong-answers"])


@router.get("")
def list_wrong_answers(
    grade_subject_id: int = Query(None, description="按年级科目筛选"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get wrong answers for the current user, optionally filtered by grade_subject."""
    query = db.query(WrongAnswer).filter(WrongAnswer.user_id == current_user.id)

    # If grade_subject_id is provided, filter through question -> grade_subject
    if grade_subject_id:
        query = (
            query.join(Question, WrongAnswer.question_id == Question.id)
            .filter(Question.grade_subject_id == grade_subject_id)
        )

    wrong_answers = query.order_by(WrongAnswer.created_at.desc()).all()

    return [
        {
            "id": wa.id,
            "question_id": wa.question_id,
            "question": wa.question.question if wa.question else "",
            "type": wa.question.type if wa.question else "",
            "user_answer": wa.user_answer,
            "correct_answer": wa.question.answer if wa.question else "",
            "explanation": wa.question.explanation if wa.question else "",
            "created_at": wa.created_at.isoformat() if wa.created_at else None,
            "grade_subject_id": wa.question.grade_subject_id if wa.question else None,
        }
        for wa in wrong_answers
    ]


@router.delete("/{wrong_answer_id}")
def delete_wrong_answer(
    wrong_answer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a specific wrong answer."""
    wa = db.query(WrongAnswer).filter(WrongAnswer.id == wrong_answer_id).first()
    if not wa:
        raise HTTPException(status_code=404, detail="错题记录不存在")
    if wa.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权删除此记录")

    db.delete(wa)
    db.commit()

    return {"message": "错题记录已删除"}
