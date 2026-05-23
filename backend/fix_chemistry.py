"""
Fix chemistry gaps: 初二化学(19→20), 高一化学(17→20), 高三化学(0→20)
"""
import json, httpx, sqlite3, os, sys

API_KEY = "sk-1b457ee354134a66bf98ff0ac3d0e796"
DB_PATH = os.path.join(os.path.dirname(__file__), "ai_learning_platform.db")

# Chemistry grade_subject_ids: 初二化学=?, 高一化学=?, 高三化学=?
# Need to look up from DB

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# Find chemistry grade_subjects
c.execute("""
    SELECT gs.id, g.name, gs.id,
        (SELECT COUNT(*) FROM questions q WHERE q.grade_subject_id=gs.id)
    FROM grade_subjects gs
    JOIN grades g ON g.id=gs.grade_id
    JOIN subjects s ON s.id=gs.subject_id
    WHERE s.name='化学'
    ORDER BY g.level
""")
targets = []
for gs_id, grade_name, _, count in c.fetchall():
    needed = max(0, 20 - count)
    if needed > 0:
        targets.append((gs_id, grade_name, count, needed))
        print(f"📌 {grade_name} 化学: 已有{count}题, 还需{needed}题")

if not targets:
    print("✅ 化学组合已全部满足20题")
    conn.close()
    sys.exit(0)

# Generate questions for each
for gs_id, grade_name, existing, needed in targets:
    print(f"\n📚 {grade_name} 化学 — 需生成{needed}道题")
    
    prompt = f"""你是一名资深化学出题老师。请为【{grade_name}】【化学】学科生成{needed}道选择题。

要求：
1. 每道题包含题目、4个选项(A/B/C/D)、正确答案、解析
2. 基于人教版化学教材{grade_name}内容
3. 难度适中，适合该年级学生
4. 覆盖不同的知识点领域

输出格式（只输出JSON数组，不要其他文字）：
[
  {{
    "question": "题目内容",
    "options": ["A选项", "B选项", "C选项", "D选项"],
    "answer": "A",
    "explanation": "解析内容"
  }}
]"""

    messages = [
        {"role": "system", "content": "你是一名资深化学出题老师。只输出JSON，不要其他文字。"},
        {"role": "user", "content": prompt}
    ]

    try:
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(
                "https://api.deepseek.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
                json={"model": "deepseek-chat", "messages": messages, "temperature": 0.3, "max_tokens": 4096},
            )
            if resp.status_code == 200:
                content = resp.json()["choices"][0]["message"]["content"]
                content = content.strip()
                if content.startswith("```"):
                    content = content.split("\n", 1)[1]
                    content = content.rsplit("```", 1)[0].strip()
                questions = json.loads(content)
                print(f"  🔄 生成了{len(questions)}道题")
                
                # Insert questions
                inserted = 0
                for q in questions:
                    q_text = q.get("question", "")
                    options = q.get("options", [])
                    answer = q.get("answer", "A")
                    explanation = q.get("explanation", "")
                    q_data = json.dumps({
                        "question": q_text,
                        "options": options,
                        "answer": answer,
                        "explanation": explanation
                    }, ensure_ascii=False)
                    
                    c.execute(
                        "INSERT INTO questions (grade_subject_id, question_data, question_type) VALUES (?, ?, 'choice')",
                        (gs_id, q_data)
                    )
                    inserted += 1
                
                conn.commit()
                print(f"  ✅ 成功插入{inserted}道题 (共{existing+inserted}题)")
            else:
                print(f"  ❌ API错误: {resp.status_code}")
    except Exception as e:
        print(f"  ❌ 异常: {e}")

conn.close()
print("\n✅ 化学补题完成！")
