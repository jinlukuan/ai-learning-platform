from datetime import date, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db
from models import StudyRecord, Subject, GradeSubject, User
from auth import get_current_user

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/summary")
def get_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get study summary statistics for the current user."""
    records = db.query(StudyRecord).filter(StudyRecord.user_id == current_user.id).all()

    total_minutes = sum(r.duration_minutes for r in records)
    total_questions = sum(r.questions_done for r in records)
    total_correct = sum(r.questions_correct for r in records)
    accuracy = round(total_correct / total_questions * 100, 1) if total_questions > 0 else 0

    # Calculate streak days
    streak_days = _calculate_streak(records)

    return {
        "total_study_minutes": total_minutes,
        "total_questions": total_questions,
        "accuracy": accuracy,
        "streak_days": streak_days,
    }


@router.get("/daily")
def get_daily_report(
    days: int = Query(7, ge=1, le=90, description="查询最近N天"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get daily study records for the last N days."""
    start_date = date.today() - timedelta(days=days - 1)

    records = (
        db.query(StudyRecord)
        .filter(
            StudyRecord.user_id == current_user.id,
            StudyRecord.date >= start_date,
        )
        .order_by(StudyRecord.date)
        .all()
    )

    # Group by date
    daily_map = {}
    for r in records:
        d = r.date.isoformat() if r.date else ""
        if d not in daily_map:
            daily_map[d] = {"duration": 0, "questions_done": 0, "questions_correct": 0}
        daily_map[d]["duration"] += r.duration_minutes
        daily_map[d]["questions_done"] += r.questions_done
        daily_map[d]["questions_correct"] += r.questions_correct

    # Fill in all dates
    result = []
    for i in range(days):
        d = (start_date + timedelta(days=i)).isoformat()
        if d in daily_map:
            entry = daily_map[d]
            accuracy = round(entry["questions_correct"] / entry["questions_done"] * 100, 1) if entry["questions_done"] > 0 else 0
            result.append({
                "date": d,
                "duration": entry["duration"],
                "questions_done": entry["questions_done"],
                "accuracy": accuracy,
            })
        else:
            result.append({
                "date": d,
                "duration": 0,
                "questions_done": 0,
                "accuracy": 0,
            })

    return result


@router.get("/subject")
def get_subject_report(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get study statistics grouped by subject."""
    records = (
        db.query(
            Subject.name,
            func.sum(StudyRecord.questions_done).label("questions_done"),
            func.sum(StudyRecord.questions_correct).label("questions_correct"),
        )
        .select_from(StudyRecord)
        .join(GradeSubject, StudyRecord.grade_subject_id == GradeSubject.id)
        .join(Subject, GradeSubject.subject_id == Subject.id)
        .filter(StudyRecord.user_id == current_user.id)
        .group_by(Subject.name)
        .all()
    )

    return [
        {
            "subject_name": r.name,
            "questions_done": int(r.questions_done or 0),
            "accuracy": round(
                int(r.questions_correct or 0) / int(r.questions_done or 1) * 100, 1
            ) if int(r.questions_done or 0) > 0 else 0,
        }
        for r in records
    ]


def _calculate_streak(records: list) -> int:
    """Calculate consecutive study days."""
    if not records:
        return 0

    # Get unique dates sorted descending
    study_dates = sorted(set(r.date for r in records if r.date), reverse=True)

    if not study_dates:
        return 0

    # Check if studied today or yesterday
    today = date.today()
    if study_dates[0] != today and study_dates[0] != today - timedelta(days=1):
        return 0

    streak = 1
    for i in range(len(study_dates) - 1):
        diff = (study_dates[i] - study_dates[i + 1]).days
        if diff == 1:
            streak += 1
        else:
            break

    return streak
