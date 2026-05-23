"""
Fix chemistry gaps AND generate fill-in & essay questions for ALL subjects
Uses SQLAlchemy ORM for clean DB access
"""
import json, httpx, re, time, sys, os
sys.path.insert(0, os.path.dirname(__file__))

from database import SessionLocal
from models import GradeSubject, Question, Grade, Subject
from sqlalchemy import func

API_KEY = "sk-1b457ee354134a66bf98ff0ac3d0e796"

# ── Step 1: 补化学缺题（选择题） ──
def fix_chemistry_choice():
    db = SessionLocal()
    try:
        targets = db.query(GradeSubject, Grade, func.count(Question.id).label("qty"))\
            .join(Grade).join(Subject)\
            .outerjoin(Question, Question.grade_subject_id == GradeSubject.id)\
            .filter(Subject.name == "化学")\
            .group_by(GradeSubject.id)\
            .order_by(Grade.level)\
            .all()

        chemistry_targets = []
        for gs, grade, qty in targets:
            if qty < 20:
                chemistry_targets.append((gs.id, grade.name, 20 - qty))
                print(f"📌 {grade.name} 化学: 已有{qty}题, 还需{20-qty}题")

        for gs_id, grade_name, needed in chemistry_targets:
            print(f"\n📚 {grade_name} 化学 — 生成{needed}道选择题")
            prompt = f"""为【{grade_name}】【化学】学科生成{needed}道选择题（中国人教版教材内容）。

只输出JSON数组，格式：
[{{"q":"题目","opts":["A.xx","B.xx","C.xx","D.xx"],"ans":"A","exp":"解析"}}]"""

            resp = httpx.post("https://api.deepseek.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
                json={"model": "deepseek-chat", "messages": [
                    {"role": "system", "content": "你是一名资深化学出题老师。只输出JSON数组。"},
                    {"role": "user", "content": prompt}
                ], "temperature": 0.3, "max_tokens": 4096}, timeout=60)

            content = resp.json()["choices"][0]["message"]["content"]
            match = re.search(r'\[[\s\S]*\]', content)
            if not match:
                print(f"  ❌ JSON解析失败")
                continue
            questions = json.loads(match.group())
            print(f"  🔄 生成{len(questions)}道")

            inserted = 0
            for q in questions:
                opts = q.get("opts", [])
                clean_opts = [o.split(".",1)[1].strip() if "." in o and o[0] in "ABCD" else o for o in opts]
                question = Question(
                    grade_subject_id=gs_id,
                    type="choice",
                    question=q.get("q",""),
                    options=json.dumps(clean_opts, ensure_ascii=False),
                    answer=q.get("ans",""),
                    explanation=q.get("exp",""),
                    difficulty=2,
                )
                db.add(question)
                inserted += 1
            db.commit()
            print(f"  ✅ 插入{inserted}道")

        print("\n✅ 化学选择题补题完成！")
    finally:
        db.close()

# ── Step 2: 为所有组合生成填空题+简答题 ──
def add_fill_essay():
    db = SessionLocal()
    try:
        all_gs = db.query(GradeSubject).join(Grade).join(Subject).order_by(Grade.level, Subject.name).all()
        
        total_fill = 0
        total_essay = 0

        for gs in all_gs:
            # 检查已有题型数量
            fill_count = db.query(func.count(Question.id)).filter(
                Question.grade_subject_id == gs.id,
                Question.type == "fill"
            ).scalar() or 0
            
            essay_count = db.query(func.count(Question.id)).filter(
                Question.grade_subject_id == gs.id,
                Question.type == "essay"
            ).scalar() or 0

            # 每个组合需要至少5道填空题+3道简答题
            need_fill = max(0, 5 - fill_count)
            need_essay = max(0, 3 - essay_count)
            
            if need_fill == 0 and need_essay == 0:
                continue

            grade_name = gs.grade.name if gs.grade else "?"
            subject_name = gs.subject.name if gs.subject else "?"
            print(f"\n📚 {grade_name} {subject_name}: 需填空{need_fill}题+简答{need_essay}题")

            # 生成填空题
            if need_fill > 0:
                prompt = f"""为【{grade_name}】【{subject_name}】（中国人教版教材）生成{need_fill}道填空题。
填空题是给出一个不完整的句子/题目，学生填写空白处。
只输出JSON数组，格式：[{{"q":"题目内容____空白处____更多内容","ans":"参考答案","exp":"解析"}}]"""
                
                try:
                    resp = httpx.post("https://api.deepseek.com/v1/chat/completions",
                        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
                        json={"model": "deepseek-chat", "messages": [
                            {"role": "system", "content": "你是资深出题老师。只输出JSON。"},
                            {"role": "user", "content": prompt}
                        ], "temperature": 0.4, "max_tokens": 4096}, timeout=60)

                    content = resp.json()["choices"][0]["message"]["content"]
                    match = re.search(r'\[[\s\S]*\]', content)
                    if match:
                        questions = json.loads(match.group())
                        for q in questions:
                            db.add(Question(
                                grade_subject_id=gs.id, type="fill",
                                question=q.get("q",""), answer=q.get("ans",""),
                                explanation=q.get("exp",""), difficulty=2
                            ))
                        db.commit()
                        total_fill += len(questions)
                        print(f"  ✅ 填空: {len(questions)}道")
                except Exception as e:
                    print(f"  ⚠️ 填空生成失败: {e}")

                time.sleep(0.5)

            # 生成简答题
            if need_essay > 0:
                prompt = f"""为【{grade_name}】【{subject_name}】（中国人教版教材）生成{need_essay}道简答题/问答题。
简答题需要学生写出完整的文字回答。
只输出JSON数组，格式：[{{"q":"问题内容？","ans":"参考答案要点","exp":"评分要点/解析"}}]"""
                
                try:
                    resp = httpx.post("https://api.deepseek.com/v1/chat/completions",
                        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
                        json={"model": "deepseek-chat", "messages": [
                            {"role": "system", "content": "你是资深出题老师。只输出JSON。"},
                            {"role": "user", "content": prompt}
                        ], "temperature": 0.4, "max_tokens": 4096}, timeout=60)

                    content = resp.json()["choices"][0]["message"]["content"]
                    match = re.search(r'\[[\s\S]*\]', content)
                    if match:
                        questions = json.loads(match.group())
                        for q in questions:
                            db.add(Question(
                                grade_subject_id=gs.id, type="essay",
                                question=q.get("q",""), answer=q.get("ans",""),
                                explanation=q.get("exp",""), difficulty=3
                            ))
                        db.commit()
                        total_essay += len(questions)
                        print(f"  ✅ 简答: {len(questions)}道")
                except Exception as e:
                    print(f"  ⚠️ 简答生成失败: {e}")

                time.sleep(0.5)

        print(f"\n{'='*50}")
        print(f"🏁 完成！新增填空{total_fill}道 + 简答{total_essay}道")
    finally:
        db.close()

if __name__ == "__main__":
    print("=== Step 1: 补化学选择题 ===")
    fix_chemistry_choice()
    print("\n=== Step 2: 为所有科目生成填空题+简答题 ===")
    add_fill_essay()
