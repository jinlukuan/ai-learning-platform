"""
管理后台 API
所有接口需要管理员权限（is_admin=True）
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, desc
from typing import Optional

from database import get_db
from models import (
    User, Grade, Subject, GradeSubject, KnowledgePoint,
    Conversation, Message, Question, WrongAnswer, StudyRecord
)
from auth import hash_password, get_current_user, create_access_token

router = APIRouter(prefix="/api/admin", tags=["admin"])


def require_admin(current_user: User = Depends(get_current_user)):
    """Middleware: 检查是否为管理员"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="仅管理员可访问",
        )
    return current_user


# ==================== 仪表盘 ====================

@router.get("/dashboard")
def get_dashboard(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """获取系统统计数据"""
    return {
        "total_users": db.query(func.count(User.id)).scalar() or 0,
        "total_admins": db.query(func.count(User.id)).filter(User.is_admin == True).scalar() or 0,
        "total_questions": db.query(func.count(Question.id)).scalar() or 0,
        "total_conversations": db.query(func.count(Conversation.id)).scalar() or 0,
        "total_messages": db.query(func.count(Message.id)).scalar() or 0,
        "total_wrong_answers": db.query(func.count(WrongAnswer.id)).scalar() or 0,
        "total_grades": db.query(func.count(Grade.id)).scalar() or 0,
        "total_subjects": db.query(func.count(Subject.id)).scalar() or 0,
        "total_knowledge_points": db.query(func.count(KnowledgePoint.id)).scalar() or 0,
        "total_study_records": db.query(func.count(StudyRecord.id)).scalar() or 0,
        "recent_users": [
            {
                "id": u.id,
                "username": u.username,
                "is_admin": u.is_admin,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
            for u in db.query(User).order_by(desc(User.created_at)).limit(5).all()
        ],
        "question_type_stats": [
            {"type": t[0], "count": t[1]}
            for t in db.query(Question.type, func.count(Question.id)).group_by(Question.type).all()
        ],
    }


# ==================== 用户管理 ====================

class UserUpdateRequest:
    pass


from pydantic import BaseModel


class UserUpdate(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None
    is_admin: Optional[bool] = None


@router.get("/users")
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """用户列表（分页 + 搜索）"""
    query = db.query(User)
    if search:
        query = query.filter(User.username.contains(search))

    total = query.count()
    users = query.order_by(desc(User.created_at)) \
        .offset((page - 1) * page_size) \
        .limit(page_size) \
        .all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
        "users": [
            {
                "id": u.id,
                "username": u.username,
                "is_admin": u.is_admin,
                "created_at": u.created_at.isoformat() if u.created_at else None,
                "conversation_count": db.query(func.count(Conversation.id))
                    .filter(Conversation.user_id == u.id).scalar() or 0,
                "wrong_answer_count": db.query(func.count(WrongAnswer.id))
                    .filter(WrongAnswer.user_id == u.id).scalar() or 0,
                "study_record_count": db.query(func.count(StudyRecord.id))
                    .filter(StudyRecord.user_id == u.id).scalar() or 0,
            }
            for u in users
        ],
    }


@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    data: UserUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """更新用户信息"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    if data.username is not None:
        # 检查用户名是否已存在
        existing = db.query(User).filter(
            User.username == data.username,
            User.id != user_id
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="用户名已存在")
        user.username = data.username

    if data.password is not None:
        user.password_hash = hash_password(data.password)

    if data.is_admin is not None:
        user.is_admin = data.is_admin

    db.commit()
    db.refresh(user)

    return {
        "id": user.id,
        "username": user.username,
        "is_admin": user.is_admin,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """删除用户（连带对话、错题、学习记录）"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="不能删除自己")

    # 删除关联数据
    db.query(Message).filter(
        Message.conversation_id.in_(
            db.query(Conversation.id).filter(Conversation.user_id == user_id)
        )
    ).delete(synchronize_session=False)
    db.query(Conversation).filter(Conversation.user_id == user_id).delete()
    db.query(WrongAnswer).filter(WrongAnswer.user_id == user_id).delete()
    db.query(StudyRecord).filter(StudyRecord.user_id == user_id).delete()
    db.delete(user)
    db.commit()

    return {"message": "用户已删除"}


# ==================== 题目管理 ====================

class QuestionCreate(BaseModel):
    grade_subject_id: int
    knowledge_point_id: Optional[int] = None
    type: str  # choice / fill / essay
    question: str
    options: Optional[str] = None  # JSON array for choice
    answer: str
    explanation: Optional[str] = None
    difficulty: Optional[int] = 1


class QuestionUpdate(BaseModel):
    grade_subject_id: Optional[int] = None
    knowledge_point_id: Optional[int] = None
    type: Optional[str] = None
    question: Optional[str] = None
    options: Optional[str] = None
    answer: Optional[str] = None
    explanation: Optional[str] = None
    difficulty: Optional[int] = None


@router.get("/questions")
def list_questions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    grade_subject_id: Optional[int] = None,
    type: Optional[str] = None,
    difficulty: Optional[int] = None,
    search: Optional[str] = None,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """题目列表（分页 + 多维度筛选）"""
    query = db.query(Question)

    if grade_subject_id:
        query = query.filter(Question.grade_subject_id == grade_subject_id)
    if type:
        query = query.filter(Question.type == type)
    if difficulty:
        query = query.filter(Question.difficulty == difficulty)
    if search:
        query = query.filter(Question.question.contains(search))

    total = query.count()
    questions = query.order_by(desc(Question.id)) \
        .offset((page - 1) * page_size) \
        .limit(page_size) \
        .all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
        "questions": [
            {
                "id": q.id,
                "type": q.type,
                "question": q.question[:200] + ("..." if len(q.question or "") > 200 else ""),
                "options": q.options,
                "answer": q.answer[:100] + ("..." if len(q.answer or "") > 100 else ""),
                "difficulty": q.difficulty,
                "grade_subject_id": q.grade_subject_id,
                "grade_name": q.grade_subject.grade.name if q.grade_subject else None,
                "subject_name": q.grade_subject.subject.name if q.grade_subject else None,
                "wrong_count": db.query(func.count(WrongAnswer.id))
                    .filter(WrongAnswer.question_id == q.id).scalar() or 0,
            }
            for q in questions
        ],
    }


@router.post("/questions")
def create_question(
    data: QuestionCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """创建题目"""
    q = Question(
        grade_subject_id=data.grade_subject_id,
        knowledge_point_id=data.knowledge_point_id,
        type=data.type,
        question=data.question,
        options=data.options,
        answer=data.answer,
        explanation=data.explanation,
        difficulty=data.difficulty,
    )
    db.add(q)
    db.commit()
    db.refresh(q)
    return {"id": q.id, "message": "题目已创建"}


@router.put("/questions/{question_id}")
def update_question(
    question_id: int,
    data: QuestionUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """更新题目"""
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="题目不存在")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(q, key, value)

    db.commit()
    return {"message": "题目已更新"}


@router.delete("/questions/{question_id}")
def delete_question(
    question_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """删除题目"""
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="题目不存在")

    # 删除关联错题
    db.query(WrongAnswer).filter(WrongAnswer.question_id == question_id).delete()
    db.delete(q)
    db.commit()

    return {"message": "题目已删除"}


# ==================== 年级管理 ====================

class GradeCreate(BaseModel):
    name: str
    level: int
    type: str  # primary / middle / high


class GradeUpdate(BaseModel):
    name: Optional[str] = None
    level: Optional[int] = None
    type: Optional[str] = None


@router.get("/grades")
def list_grades(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """年级列表"""
    grades = db.query(Grade).order_by(Grade.level).all()
    return {
        "grades": [
            {
                "id": g.id,
                "name": g.name,
                "level": g.level,
                "type": g.type,
                "subject_count": db.query(func.count(GradeSubject.id))
                    .filter(GradeSubject.grade_id == g.id).scalar() or 0,
            }
            for g in grades
        ]
    }


@router.post("/grades")
def create_grade(
    data: GradeCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """创建年级"""
    g = Grade(name=data.name, level=data.level, type=data.type)
    db.add(g)
    db.commit()
    db.refresh(g)
    return {"id": g.id, "message": "年级已创建"}


@router.put("/grades/{grade_id}")
def update_grade(
    grade_id: int,
    data: GradeUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """更新年级"""
    g = db.query(Grade).filter(Grade.id == grade_id).first()
    if not g:
        raise HTTPException(status_code=404, detail="年级不存在")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(g, key, value)

    db.commit()
    return {"message": "年级已更新"}


@router.delete("/grades/{grade_id}")
def delete_grade(
    grade_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """删除年级"""
    g = db.query(Grade).filter(Grade.id == grade_id).first()
    if not g:
        raise HTTPException(status_code=404, detail="年级不存在")

    # 检查是否有关联数据
    gs_count = db.query(func.count(GradeSubject.id)) \
        .filter(GradeSubject.grade_id == grade_id).scalar() or 0
    if gs_count > 0:
        raise HTTPException(status_code=400, detail=f"该年级下有 {gs_count} 个科目关联，请先删除关联")

    db.delete(g)
    db.commit()
    return {"message": "年级已删除"}


# ==================== 科目管理 ====================

class SubjectCreate(BaseModel):
    name: str
    icon: Optional[str] = None


class SubjectUpdate(BaseModel):
    name: Optional[str] = None
    icon: Optional[str] = None


@router.get("/subjects")
def list_subjects(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """科目列表"""
    subjects = db.query(Subject).all()
    return {
        "subjects": [
            {
                "id": s.id,
                "name": s.name,
                "icon": s.icon,
                "grade_count": db.query(func.count(GradeSubject.id))
                    .filter(GradeSubject.subject_id == s.id).scalar() or 0,
            }
            for s in subjects
        ]
    }


@router.post("/subjects")
def create_subject(
    data: SubjectCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """创建科目"""
    s = Subject(name=data.name, icon=data.icon)
    db.add(s)
    db.commit()
    db.refresh(s)
    return {"id": s.id, "message": "科目已创建"}


@router.put("/subjects/{subject_id}")
def update_subject(
    subject_id: int,
    data: SubjectUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """更新科目"""
    s = db.query(Subject).filter(Subject.id == subject_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="科目不存在")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(s, key, value)

    db.commit()
    return {"message": "科目已更新"}


@router.delete("/subjects/{subject_id}")
def delete_subject(
    subject_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """删除科目"""
    s = db.query(Subject).filter(Subject.id == subject_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="科目不存在")

    gs_count = db.query(func.count(GradeSubject.id)) \
        .filter(GradeSubject.subject_id == subject_id).scalar() or 0
    if gs_count > 0:
        raise HTTPException(status_code=400, detail=f"该科目下有 {gs_count} 个年级关联，请先删除关联")

    db.delete(s)
    db.commit()
    return {"message": "科目已删除"}


# ==================== 年级-科目关联 ====================

class GradeSubjectCreate(BaseModel):
    grade_id: int
    subject_id: int


@router.get("/grade-subjects")
def list_grade_subjects(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """年级-科目关联列表"""
    gs_list = db.query(GradeSubject).all()
    return {
        "grade_subjects": [
            {
                "id": gs.id,
                "grade_id": gs.grade_id,
                "subject_id": gs.subject_id,
                "grade_name": gs.grade.name,
                "subject_name": gs.subject.name,
                "question_count": db.query(func.count(Question.id))
                    .filter(Question.grade_subject_id == gs.id).scalar() or 0,
            }
            for gs in gs_list
        ]
    }


@router.post("/grade-subjects")
def create_grade_subject(
    data: GradeSubjectCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """创建年级-科目关联"""
    # 检查是否已存在
    existing = db.query(GradeSubject).filter(
        GradeSubject.grade_id == data.grade_id,
        GradeSubject.subject_id == data.subject_id,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="该关联已存在")

    gs = GradeSubject(grade_id=data.grade_id, subject_id=data.subject_id)
    db.add(gs)
    db.commit()
    db.refresh(gs)
    return {"id": gs.id, "message": "关联已创建"}


@router.delete("/grade-subjects/{gs_id}")
def delete_grade_subject(
    gs_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """删除年级-科目关联"""
    gs = db.query(GradeSubject).filter(GradeSubject.id == gs_id).first()
    if not gs:
        raise HTTPException(status_code=404, detail="关联不存在")

    # 检查是否有题目依赖
    q_count = db.query(func.count(Question.id)) \
        .filter(Question.grade_subject_id == gs_id).scalar() or 0
    if q_count > 0:
        raise HTTPException(
            status_code=400,
            detail=f"该关联下有 {q_count} 道题目，请先删除题目再删除关联",
        )

    db.delete(gs)
    db.commit()
    return {"message": "关联已删除"}


# ==================== 错题本概览 ====================

@router.get("/wrong-answers")
def list_all_wrong_answers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """全平台错题统计"""
    query = db.query(WrongAnswer)

    total = query.count()
    items = query.order_by(desc(WrongAnswer.created_at)) \
        .offset((page - 1) * page_size) \
        .limit(page_size) \
        .all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
        "items": [
            {
                "id": wa.id,
                "user_id": wa.user_id,
                "username": wa.user.username,
                "question_id": wa.question_id,
                "question_text": wa.question.question[:150] + ("..." if len(wa.question.question or "") > 150 else ""),
                "user_answer": wa.user_answer,
                "correct": wa.correct,
                "created_at": wa.created_at.isoformat() if wa.created_at else None,
            }
            for wa in items
        ],
    }


# ==================== 对话概览 ====================

@router.get("/conversations")
def list_all_conversations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """全平台对话列表"""
    query = db.query(Conversation)

    total = query.count()
    conversations = query.order_by(desc(Conversation.created_at)) \
        .offset((page - 1) * page_size) \
        .limit(page_size) \
        .all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
        "conversations": [
            {
                "id": c.id,
                "user_id": c.user_id,
                "username": c.user.username,
                "grade_subject_id": c.grade_subject_id,
                "grade_name": c.grade_subject.grade.name if c.grade_subject else None,
                "subject_name": c.grade_subject.subject.name if c.grade_subject else None,
                "title": c.title,
                "message_count": db.query(func.count(Message.id))
                    .filter(Message.conversation_id == c.id).scalar() or 0,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in conversations
        ],
    }


# ==================== 系统设置 ====================

@router.post("/setup-admin")
def setup_first_admin(db: Session = Depends(get_db)):
    """将第一个用户设为管理员（仅当无管理员时可用）"""
    admin_count = db.query(func.count(User.id)).filter(User.is_admin == True).scalar() or 0
    if admin_count > 0:
        raise HTTPException(status_code=400, detail="已存在管理员")

    first_user = db.query(User).order_by(User.id).first()
    if not first_user:
        raise HTTPException(status_code=404, detail="无用户")

    first_user.is_admin = True
    db.commit()

    return {"message": f"用户「{first_user.username}」已被设为管理员"}


# ==================== 知识点管理 ====================

class KnowledgePointCreate(BaseModel):
    grade_subject_id: int
    name: str
    content: Optional[str] = None
    parent_id: Optional[int] = None
    order: Optional[int] = 1


@router.post("/knowledge-points")
def create_knowledge_point(
    data: KnowledgePointCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """创建知识点"""
    kp = KnowledgePoint(
        grade_subject_id=data.grade_subject_id,
        name=data.name,
        content=data.content or f"{data.name}知识点",
        parent_id=data.parent_id,
        order=data.order,
    )
    db.add(kp)
    db.commit()
    db.refresh(kp)
    return {"id": kp.id, "message": "知识点已创建"}
