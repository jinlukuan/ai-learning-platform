from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models import User, GradeSubject
from auth import hash_password, verify_password, create_access_token, get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    username: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    grade_subjects: list = []

    class Config:
        from_attributes = True


@router.post("/register")
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new user."""
    # Check username availability
    existing = db.query(User).filter(User.username == req.username).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已存在",
        )

    # Create user
    user = User(
        username=req.username,
        password_hash=hash_password(req.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Generate token
    token = create_access_token(data={"sub": str(user.id)})

    return {
        "id": user.id,
        "username": user.username,
        "token": token,
    }


@router.post("/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate a user and return a JWT token."""
    user = db.query(User).filter(User.username == req.username).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )

    token = create_access_token(data={"sub": str(user.id)})

    return {
        "id": user.id,
        "username": user.username,
        "token": token,
    }


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get current user profile with grade subjects."""
    # Get user's grade subjects (in a real app, users would be linked to grade_subjects)
    # For now, return all grade subjects or an empty list
    grade_subjects = db.query(GradeSubject).limit(10).all()
    gs_list = [
        {
            "id": gs.id,
            "grade_name": gs.grade.name,
            "subject_name": gs.subject.name,
            "icon": gs.subject.icon,
            "type": gs.grade.type,
        }
        for gs in grade_subjects
    ]

    return {
        "id": current_user.id,
        "username": current_user.username,
        "grade_subjects": gs_list,
    }
