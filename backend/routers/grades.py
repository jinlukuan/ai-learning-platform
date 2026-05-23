from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Grade, Subject, GradeSubject, KnowledgePoint

router = APIRouter(prefix="/api", tags=["grades"])


@router.get("/grades")
def list_grades(db: Session = Depends(get_db)):
    """Get all grades ordered by level."""
    grades = db.query(Grade).order_by(Grade.level).all()
    return [
        {"id": g.id, "name": g.name, "level": g.level, "type": g.type}
        for g in grades
    ]


@router.get("/grades/{grade_id}/subjects")
def get_grade_subjects(grade_id: int, db: Session = Depends(get_db)):
    """Get subjects for a specific grade."""
    grade = db.query(Grade).filter(Grade.id == grade_id).first()
    if not grade:
        raise HTTPException(status_code=404, detail="年级不存在")

    gs_list = (
        db.query(GradeSubject)
        .filter(GradeSubject.grade_id == grade_id)
        .all()
    )
    return [
        {
            "id": gs.subject.id,
            "name": gs.subject.name,
            "icon": gs.subject.icon,
        }
        for gs in gs_list
    ]


@router.get("/grade-subjects")
def list_grade_subjects(db: Session = Depends(get_db)):
    """Get all grade-subject associations."""
    gs_list = db.query(GradeSubject).all()
    return [
        {
            "id": gs.id,
            "grade_name": gs.grade.name,
            "subject_name": gs.subject.name,
            "icon": gs.subject.icon,
            "type": gs.grade.type,
        }
        for gs in gs_list
    ]


@router.get("/grade-subjects/{grade_subject_id}/knowledge-points")
def get_knowledge_points(grade_subject_id: int, db: Session = Depends(get_db)):
    """Get knowledge points for a grade-subject as a tree structure."""
    gs = db.query(GradeSubject).filter(GradeSubject.id == grade_subject_id).first()
    if not gs:
        raise HTTPException(status_code=404, detail="年级科目关联不存在")

    kps = (
        db.query(KnowledgePoint)
        .filter(KnowledgePoint.grade_subject_id == grade_subject_id)
        .order_by(KnowledgePoint.order)
        .all()
    )

    # Build tree structure
    kp_map = {}
    tree = []

    for kp in kps:
        node = {
            "id": kp.id,
            "name": kp.name,
            "content": kp.content,
            "parent_id": kp.parent_id,
            "order": kp.order,
            "children": [],
        }
        kp_map[kp.id] = node

    for kp in kps:
        node = kp_map[kp.id]
        if kp.parent_id and kp.parent_id in kp_map:
            kp_map[kp.parent_id]["children"].append(node)
        else:
            tree.append(node)

    return tree
