"""
每个AI老师先上网搜索自己的专业知识，再用搜到的权威内容生成更多填空+简答题
工作流：上网搜索 → 获取真实知识点 → 用DeepSeek出题
目标：每个组合 15 道填空题 + 10 道简答题
"""
import sqlite3, json, httpx, re, time, os
from duckduckgo_search import DDGS

DB_PATH = os.path.join(os.path.dirname(__file__), "ai_learning_platform.db")
API_KEY = "sk-1b457ee354134a66bf98ff0ac3d0e796"
MODEL = "deepseek-chat"

SUBJECT_SEARCH_QUERIES = {
    "语文": "人教版 语文 教材知识点 各年级 课文 古诗词 阅读理解 作文",
    "数学": "人教版 数学 教材知识点 各年级 数学概念 公式 解题方法",
    "英语": "人教版 PEP 英语 教材知识点 单词 语法 句型 各年级",
    "物理": "人教版 物理 教材知识点 物理概念 公式 实验 各年级",
    "化学": "人教版 化学 教材知识点 化学方程式 实验 概念 各年级",
    "生物": "人教版 生物 教材知识点 生物概念 结构 生理 各年级",
    "历史": "部编版 历史 教材知识点 历史事件 人物 时间线 各年级",
    "地理": "人教版 地理 教材知识点 地理概念 地形 气候 各年级",
    "政治": "部编版 道德与法治 思想政治 教材知识点 各年级",
}

def search_web(subject, grade):
    """搜索网络上的权威教材知识点"""
    query = f"{grade} {SUBJECT_SEARCH_QUERIES.get(subject, subject + ' 知识点')}"
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=5))
        texts = []
        for r in results:
            title = r.get("title", "")
            body = r.get("body", "")
            if title and body:
                texts.append(f"【{title}】{body}")
        return "\n\n".join(texts[:3]) if texts else None
    except Exception as e:
        print(f"   搜索失败: {e}")
        return None

def insert_question(c, gs_id, q_type, q_text, answer, explanation, difficulty):
    """安全插入一道题"""
    try:
        c.execute(
            "INSERT INTO questions (grade_subject_id, type, question, answer, explanation, difficulty) VALUES (?, ?, ?, ?, ?, ?)",
            (gs_id, q_type, q_text, answer, explanation, difficulty)
        )
        return True
    except Exception as e:
        print(f"   插入失败: {e}")
        return False

def main():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
        SELECT gs.id, g.name, s.name
        FROM grade_subjects gs
        JOIN grades g ON g.id = gs.grade_id
        JOIN subjects s ON s.id = gs.subject_id
        ORDER BY g.level, s.name
    """)
    all_gs = c.fetchall()

    print(f"📚 共 {len(all_gs)} 个组合，开始搜索+出题")
    print("=" * 60)

    total_fill = 0
    total_essay = 0
    processed = 0

    for gs_id, grade_name, subject_name in all_gs:
        processed += 1

        c.execute("SELECT COUNT(*) FROM questions WHERE grade_subject_id=? AND type='fill'", (gs_id,))
        existing_fill = c.fetchone()[0]
        c.execute("SELECT COUNT(*) FROM questions WHERE grade_subject_id=? AND type='essay'", (gs_id,))
        existing_essay = c.fetchone()[0]

        need_fill = max(0, 15 - existing_fill)
        need_essay = max(0, 10 - existing_essay)

        if need_fill == 0 and need_essay == 0:
            continue

        print(f"\n[{processed}/{len(all_gs)}] {grade_name} {subject_name}: 填空{existing_fill}/{15} 简答{existing_essay}/{10}")

        # Step 1: 上网搜索
        print(f"   🔍 搜索知识点...", end=" ", flush=True)
        search_content = search_web(subject_name, grade_name)
        if not search_content:
            c.execute("SELECT name FROM knowledge_points WHERE grade_subject_id=? LIMIT 15", (gs_id,))
            kps = c.fetchall()
            if kps:
                search_content = "\n".join([k[0] for k in kps])
                print("用知识库替代")
            else:
                print("❌ 无搜索内容")
                continue
        else:
            print("✅")

        # Step 2: 生成填空题
        if need_fill > 0:
            prompt_fill = f"""你是{grade_name}{subject_name}学科的老师。以下是你从网上搜索到的该学科权威教学资料：

{search_content[:2000]}

请基于这些资料，为{grade_name}学生设计{need_fill}道{subject_name}填空题。

要求：基于真实教材知识点，答案明确唯一。

只输出JSON数组：
[{{"q":"题目用____表示填空","ans":"答案","exp":"解析"}}]"""

            try:
                resp = httpx.post(
                    "https://api.deepseek.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
                    json={
                        "model": MODEL,
                        "messages": [{"role": "system", "content": f"你是{grade_name}{subject_name}资深教师。只输出JSON。"},
                                     {"role": "user", "content": prompt_fill}],
                        "temperature": 0.3, "max_tokens": 4096,
                    }, timeout=60)
                content = resp.json()["choices"][0]["message"]["content"]
                match = re.search(r'\[[\s\S]*\]', content)
                if match:
                    questions = json.loads(match.group())
                    added = 0
                    for q in questions:
                        if insert_question(c, gs_id, "fill", q.get("q",""), q.get("ans",""), q.get("exp",""), 2):
                            added += 1
                    if added > 0:
                        conn.commit()
                        total_fill += added
                        print(f"   ✅ 填空+{added}")
                    else:
                        print(f"   ⚠️ 填空插入0道")
                else:
                    print(f"   ⚠️ 填空JSON解析失败")
            except Exception as e:
                print(f"   ⚠️ 填空异常: {e}")
            time.sleep(1)

        # Step 3: 生成简答题
        if need_essay > 0:
            prompt_essay = f"""你是{grade_name}{subject_name}学科的老师。以下是你从网上搜索到的该学科权威教学资料：

{search_content[:2000]}

请基于这些资料，为{grade_name}学生设计{need_essay}道{subject_name}简答题/问答题。

要求：基于真实教材知识点，参考答案列出核心要点。

只输出JSON数组：
[{{"q":"问题","ans":"参考答案要点","exp":"评分标准"}}]"""

            try:
                resp = httpx.post(
                    "https://api.deepseek.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
                    json={
                        "model": MODEL,
                        "messages": [{"role": "system", "content": f"你是{grade_name}{subject_name}资深教师。只输出JSON。"},
                                     {"role": "user", "content": prompt_essay}],
                        "temperature": 0.3, "max_tokens": 4096,
                    }, timeout=60)
                content = resp.json()["choices"][0]["message"]["content"]
                match = re.search(r'\[[\s\S]*\]', content)
                if match:
                    questions = json.loads(match.group())
                    added = 0
                    for q in questions:
                        if insert_question(c, gs_id, "essay", q.get("q",""), q.get("ans",""), q.get("exp",""), 3):
                            added += 1
                    if added > 0:
                        conn.commit()
                        total_essay += added
                        print(f"   ✅ 简答+{added}")
                    else:
                        print(f"   ⚠️ 简答插入0道")
                else:
                    print(f"   ⚠️ 简答JSON解析失败")
            except Exception as e:
                print(f"   ⚠️ 简答异常: {e}")
            time.sleep(1)

    conn.close()

    print(f"\n{'='*60}")
    print(f"🏁 全部完成！新增填空{total_fill}道 + 简答{total_essay}道")
    print(f"目标: 每个组合 填空15题 + 简答10题")

if __name__ == "__main__":
    main()
