import json
import random
from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional
import httpx  # For AI grading

from database import get_db
from models import (
    Question, KnowledgePoint, GradeSubject,
    WrongAnswer, StudyRecord, User,
)
from auth import get_current_user

router = APIRouter(prefix="/api/exam", tags=["exam"])


class GenerateRequest(BaseModel):
    grade_subject_id: int
    knowledge_point_ids: Optional[list[int]] = None
    count: int = 5
    types: Optional[list[str]] = None


class AnswerItem(BaseModel):
    question_id: int
    user_answer: str


class GradeRequest(BaseModel):
    answers: list[AnswerItem]


@router.post("/generate")
def generate_exam(
    req: GenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate exam questions from the question bank."""
    # Verify grade_subject exists
    gs = db.query(GradeSubject).filter(GradeSubject.id == req.grade_subject_id).first()
    if not gs:
        raise HTTPException(status_code=404, detail="年级科目不存在")

    # Build query
    query = db.query(Question).filter(
        Question.grade_subject_id == req.grade_subject_id
    )

    if req.knowledge_point_ids:
        query = query.filter(
            Question.knowledge_point_id.in_(req.knowledge_point_ids)
        )

    if req.types:
        query = query.filter(Question.type.in_(req.types))

    questions = query.order_by(Question.difficulty).all()

    # Randomly select from available questions
    if len(questions) > req.count:
        questions = random.sample(questions, req.count)
    # If fewer questions than requested, just return what we have

    result = []
    for q in questions:
        item = {
            "id": q.id,
            "question": q.question,
            "type": q.type,
            "difficulty": q.difficulty,
        }
        if q.type == "choice":
            try:
                item["options"] = json.loads(q.options) if isinstance(q.options, str) else q.options
            except (json.JSONDecodeError, TypeError):
                item["options"] = []
        result.append(item)

    return result


# DeepSeek API config for AI grading
DEEPSEEK_KEY = "sk-1b457ee354134a66bf98ff0ac3d0e796"

async def ai_grade_fill(question_text: str, correct_answer: str, user_answer: str) -> bool:
    """Use AI to judge if a fill-in answer is semantically correct."""
    prompt = f"""判断学生填空题答案是否正确。
题目：{question_text}
标准答案：{correct_answer}
学生答案：{user_answer}

要求：只要学生答案在语义上正确就判对，不必文字完全一致。例如"光合作用"和"光合作用释放氧气"都可以。

只输出一个单词：true 或 false"""

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                "https://api.deepseek.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {DEEPSEEK_KEY}", "Content-Type": "application/json"},
                json={
                    "model": "deepseek-chat",
                    "messages": [
                        {"role": "system", "content": "你是一个严谨的阅卷老师。只输出 true 或 false。"},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.0,
                    "max_tokens": 10,
                },
            )
            result = resp.json()["choices"][0]["message"]["content"].strip().lower()
            return "true" in result
    except Exception:
        # Fallback to fuzzy matching
        return (correct_answer.strip().lower() in user_answer.strip().lower() or
                user_answer.strip().lower() in correct_answer.strip().lower())


async def ai_grade_essay(question_text: str, correct_answer: str, user_answer: str) -> tuple[bool, str, int]:
    """Use AI to grade an essay question, returning (correct, feedback, score)."""
    prompt = f"""你是一个严谨的阅卷老师。请批改学生的简答题答案。

题目：{question_text}
参考答案要点：{correct_answer}
学生答案：{user_answer}

请按照以下标准评分：
- 90-100分：完全正确，要点全面，表述清晰
- 70-89分：基本正确，覆盖大部分要点
- 50-69分：部分正确，覆盖部分要点
- 30-49分：有少量正确内容
- 0-29分：基本错误或未作答

只输出以下JSON格式（不要其他文字）：
{{"correct": true/false, "feedback": "简要评语", "score": 分数}}"""

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                "https://api.deepseek.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {DEEPSEEK_KEY}", "Content-Type": "application/json"},
                json={
                    "model": "deepseek-chat",
                    "messages": [
                        {"role": "system", "content": "你是一个严谨的阅卷老师，只输出JSON。"},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.1,
                    "max_tokens": 200,
                },
            )
            content = resp.json()["choices"][0]["message"]["content"]
            # Extract JSON
            import json as j
            match = __import__('re').search(r'\{[\s\S]*\}', content)
            if match:
                data = j.loads(match.group())
                return data.get("correct", False), data.get("feedback", ""), data.get("score", 0)
    except Exception:
        pass
    return False, "批改失败，请手动评阅", 0


@router.post("/grade")
async def grade_exam(
    req: GradeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Grade exam answers and save study records + wrong answers."""
    results = []
    total_score = 0
    correct_count = 0

    for item in req.answers:
        question = db.query(Question).filter(Question.id == item.question_id).first()
        if not question:
            results.append({
                "question_id": item.question_id,
                "correct": False,
                "correct_answer": "未知",
                "explanation": "题目不存在",
                "score": 0,
                "feedback": "",
            })
            continue

        if question.type == "choice":
            # Exact match for choice questions
            is_correct = question.answer.strip().lower() == item.user_answer.strip().lower()
            score = 100 if is_correct else 0
            feedback = ""
        elif question.type == "fill":
            # AI grading for fill-in questions
            is_correct = await ai_grade_fill(question.question, question.answer, item.user_answer)
            score = 100 if is_correct else 0
            feedback = ""
        elif question.type == "essay":
            # AI grading for essay questions
            is_correct, feedback, score = await ai_grade_essay(question.question, question.answer, item.user_answer)
        else:
            is_correct = False
            score = 0
            feedback = ""
        total_score += score
        if is_correct:
            correct_count += 1

        results.append({
            "question_id": question.id,
            "correct": is_correct,
            "correct_answer": question.answer,
            "explanation": question.explanation or "无解析",
            "score": score,
            "feedback": feedback,
        })

        # Save to wrong answers if incorrect
        if not is_correct:
            wrong = WrongAnswer(
                user_id=current_user.id,
                question_id=question.id,
                user_answer=item.user_answer,
                correct=False,
            )
            db.add(wrong)

    # Save study record
    if req.answers:
        # Try to find grade_subject_id from first question
        first_q = db.query(Question).filter(Question.id == req.answers[0].question_id).first()
        gs_id = first_q.grade_subject_id if first_q else None

        if gs_id:
            record = StudyRecord(
                user_id=current_user.id,
                grade_subject_id=gs_id,
                date=date.today(),
                duration_minutes=0,
                questions_done=len(req.answers),
                questions_correct=correct_count,
            )
            db.add(record)

    db.commit()

    return {
        "results": results,
        "total": len(req.answers),
        "correct": correct_count,
        "total_score": total_score,
        "max_score": len(req.answers) * 100,
    }
