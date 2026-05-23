import sqlite3
import time
conn = sqlite3.connect('/home/ubuntu/ai-learning-platform/backend/ai_learning_platform.db')
c = conn.cursor()
print(f"题目总数: {c.execute('SELECT COUNT(*) FROM questions').fetchone()[0]}")
print(f"知识点总数: {c.execute('SELECT COUNT(*) FROM knowledge_points').fetchone()[0]}")
print(f"组合总数: {c.execute('SELECT COUNT(*) FROM grade_subjects').fetchone()[0]}")
print()
print(f"{'年级':<8} {'科目':<8} {'题数':<6} {'知识点':<6}")
print("-"*32)
for row in c.execute('''SELECT g.name, s.name, 
  (SELECT COUNT(*) FROM questions q WHERE q.grade_subject_id=gs.id),
  (SELECT COUNT(*) FROM knowledge_points kp WHERE kp.grade_subject_id=gs.id)
  FROM grade_subjects gs 
  JOIN grades g ON g.id=gs.grade_id 
  JOIN subjects s ON s.id=gs.subject_id 
  ORDER BY g.level, s.name'''):
    mark = "✅" if row[2]>=20 else f"❌"
    print(f"{mark} {row[0]:6s} {row[1]:6s} {row[2]:<6} {row[3]:<6}")
conn.close()
