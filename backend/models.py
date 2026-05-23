from sqlalchemy import create_engine, Column, Integer, String, Text, Boolean, DateTime, Date, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime, date

SQLALCHEMY_DATABASE_URL = "sqlite:///./ai_learning_platform.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    conversations = relationship("Conversation", back_populates="user")
    wrong_answers = relationship("WrongAnswer", back_populates="user")
    study_records = relationship("StudyRecord", back_populates="user")


class Grade(Base):
    __tablename__ = "grades"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    level = Column(Integer, nullable=False)
    type = Column(String, nullable=False)  # primary / middle / high

    grade_subjects = relationship("GradeSubject", back_populates="grade")


class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    icon = Column(String, nullable=True)

    grade_subjects = relationship("GradeSubject", back_populates="subject")


class GradeSubject(Base):
    __tablename__ = "grade_subjects"

    id = Column(Integer, primary_key=True, index=True)
    grade_id = Column(Integer, ForeignKey("grades.id"), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)

    grade = relationship("Grade", back_populates="grade_subjects")
    subject = relationship("Subject", back_populates="grade_subjects")
    knowledge_points = relationship("KnowledgePoint", back_populates="grade_subject")
    conversations = relationship("Conversation", back_populates="grade_subject")
    questions = relationship("Question", back_populates="grade_subject")
    study_records = relationship("StudyRecord", back_populates="grade_subject")


class KnowledgePoint(Base):
    __tablename__ = "knowledge_points"

    id = Column(Integer, primary_key=True, index=True)
    grade_subject_id = Column(Integer, ForeignKey("grade_subjects.id"), nullable=False)
    name = Column(String, nullable=False)
    content = Column(Text, nullable=True)
    parent_id = Column(Integer, ForeignKey("knowledge_points.id"), nullable=True)
    order = Column(Integer, default=0)

    grade_subject = relationship("GradeSubject", back_populates="knowledge_points")
    children = relationship("KnowledgePoint", backref="parent", remote_side=[id])
    questions = relationship("Question", back_populates="knowledge_point")


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    grade_subject_id = Column(Integer, ForeignKey("grade_subjects.id"), nullable=False)
    title = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="conversations")
    grade_subject = relationship("GradeSubject", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", order_by="Message.created_at")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    role = Column(String, nullable=False)  # user / assistant
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="messages")


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    grade_subject_id = Column(Integer, ForeignKey("grade_subjects.id"), nullable=False)
    knowledge_point_id = Column(Integer, ForeignKey("knowledge_points.id"), nullable=True)
    type = Column(String, nullable=False)  # choice / fill / essay
    question = Column(Text, nullable=False)
    options = Column(Text, nullable=True)  # JSON array for choice questions
    answer = Column(Text, nullable=False)
    explanation = Column(Text, nullable=True)
    difficulty = Column(Integer, default=1)

    grade_subject = relationship("GradeSubject", back_populates="questions")
    knowledge_point = relationship("KnowledgePoint", back_populates="questions")
    wrong_answers = relationship("WrongAnswer", back_populates="question")


class WrongAnswer(Base):
    __tablename__ = "wrong_answers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    user_answer = Column(Text, nullable=True)
    correct = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="wrong_answers")
    question = relationship("Question", back_populates="wrong_answers")


class StudyRecord(Base):
    __tablename__ = "study_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    grade_subject_id = Column(Integer, ForeignKey("grade_subjects.id"), nullable=False)
    date = Column(Date, default=date.today)
    duration_minutes = Column(Integer, default=0)
    questions_done = Column(Integer, default=0)
    questions_correct = Column(Integer, default=0)

    user = relationship("User", back_populates="study_records")
    grade_subject = relationship("GradeSubject", back_populates="study_records")
