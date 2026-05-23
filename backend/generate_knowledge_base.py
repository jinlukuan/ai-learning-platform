"""
为每个年级+科目组合，用 DeepSeek API 生成权威、详细的知识点
基于国家课程标准和教材内容
"""
import json
import sqlite3
import httpx
import os
from time import sleep

# DeepSeek config
API_KEY = "sk-1b457ee354134a66bf98ff0ac3d0e796"
API_URL = "https://api.deepseek.com/v1/chat/completions"
MODEL = "deepseek-chat"

DB_PATH = os.path.join(os.path.dirname(__file__), "ai_learning_platform.db")

# 年级分组
GRADE_GROUPS = {
    "primary": {"name": "小学", "grades": ["一年级", "二年级", "三年级", "四年级", "五年级", "六年级"]},
    "middle": {"name": "初中", "grades": ["初一", "初二", "初三"]},
    "high": {"name": "高中", "grades": ["高一", "高二", "高三"]},
}

# 各科目的课程标准特点
SUBJECT_PROMPTS = {
    "语文": "人教部编版语文教材，包含识字写字、阅读、写作、口语交际、综合性学习",
    "数学": "人教版数学教材，包含数与代数、图形与几何、统计与概率、综合与实践",
    "英语": "人教版PEP/Go For It英语教材，包含听说读写看、语音语法词汇",
    "物理": "人教版物理教材，包含力学、热学、声学、光学、电学、电磁学、近代物理",
    "化学": "人教版化学教材，包含物质变化、元素化合物、化学实验、化学计算",
    "生物": "人教版生物教材，包含细胞、遗传、进化、人体生理、生态、植物、动物",
    "历史": "部编版历史教材，包含中国古代史、中国近现代史、世界史",
    "地理": "人教版地理教材，包含自然地理、人文地理、区域地理、地理工具",
    "政治": "部编版道德与法治/思想政治教材，包含道德、法律、国情、哲学、经济、文化",
}

SUBJECT_GRADES = {
    "语文": ["一年级","二年级","三年级","四年级","五年级","六年级","初一","初二","初三","高一","高二","高三"],
    "数学": ["一年级","二年级","三年级","四年级","五年级","六年级","初一","初二","初三","高一","高二","高三"],
    "英语": ["一年级","二年级","三年级","四年级","五年级","六年级","初一","初二","初三","高一","高二","高三"],
    "物理": ["初一","初二","初三","高一","高二","高三"],
    "化学": ["初一","初二","初三","高一","高二","高三"],
    "生物": ["初一","初二","初三","高一","高二","高三"],
    "历史": ["初一","初二","初三","高一","高二","高三"],
    "地理": ["初一","初二","初三","高一","高二","高三"],
    "政治": ["一年级","二年级","三年级","四年级","五年级","六年级","初一","初二","初三","高一","高二","高三"],
}

def get_grade_subject_ids(conn):
    """获取所有 grade_subject 的 id"""
    c = conn.cursor()
    c.execute("""
        SELECT gs.id, g.name, s.name 
        FROM grade_subjects gs
        JOIN grades g ON g.id = gs.grade_id
        JOIN subjects s ON s.id = gs.subject_id
        ORDER BY g.level, s.name
    """)
    return c.fetchall()

def generate_knowledge(grade_name, subject_name, prompt_info):
    """调用 DeepSeek 生成该年级科目的详细知识点"""
    
    prompt = f"""你是中国教育专家，精通国家课程标准和教材内容。
请为【{grade_name}】【{subject_name}】学科生成一套完整、权威的知识点列表。

教材信息：{prompt_info}

要求：
1. 生成 25-40 个详细知识点
2. 每个知识点必须是该年级{subject_name}教材中的具体内容
3. 知识点要具体、可教可学，不能太笼统
4. 覆盖该年级{subject_name}的主要单元和章节
5. 格式规范，适合放入知识库

输出格式（只输出JSON数组，不要其他文字）：
["知识点1：具体描述", "知识点2：具体描述", ...]

注意：知识点要真实准确，基于人教版/部编版教材实际内容。每个知识点要有明确的教材依据。"""

    messages = [
        {"role": "system", "content": "你是一名精通中国K-12课程标准的资深教育专家。只输出JSON，不要其他文字。"},
        {"role": "user", "content": prompt}
    ]
    
    payload = {
        "model": MODEL,
        "messages": messages,
        "temperature": 0.1,
        "max_tokens": 4096,
    }

    try:
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(
                API_URL,
                headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
                json=payload,
            )
            if resp.status_code == 200:
                content = resp.json()["choices"][0]["message"]["content"]
                # Extract JSON array
                content = content.strip()
                if content.startswith("```"):
                    content = content.split("\n", 1)[1]
                    content = content.rsplit("```", 1)[0]
                content = content.strip()
                return json.loads(content)
            else:
                print(f"  ❌ API错误 {resp.status_code}: {resp.text[:200]}")
                return None
    except Exception as e:
        print(f"  ❌ 异常: {e}")
        return None

def insert_knowledge(conn, gs_id, knowledge_points):
    """插入知识点到数据库"""
    c = conn.cursor()
    inserted = 0
    for kp in knowledge_points:
        try:
            # 检查是否已存在
            c.execute(
                "SELECT id FROM knowledge_points WHERE grade_subject_id=? AND name=?",
                (gs_id, kp)
            )
            if not c.fetchone():
                c.execute(
                    "INSERT INTO knowledge_points (grade_subject_id, name) VALUES (?, ?)",
                    (gs_id, kp)
                )
                inserted += 1
        except Exception as e:
            print(f"    ⚠️ 插入失败: {kp[:30]}... {e}")
    conn.commit()
    return inserted

def main():
    conn = sqlite3.connect(DB_PATH)
    rows = get_grade_subject_ids(conn)
    
    print(f"📚 共 {len(rows)} 个年级-科目组合需要生成知识点")
    print("=" * 60)
    
    total_inserted = 0
    for i, (gs_id, grade_name, subject_name) in enumerate(rows, 1):
        # 检查是否已有知识点
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM knowledge_points WHERE grade_subject_id=?", (gs_id,))
        existing = c.fetchone()[0]
        
        print(f"\n[{i}/{len(rows)}] {grade_name} {subject_name} (已有{existing}个知识点)")
        
        if existing >= 20:
            print(f"  ✅ 已有{existing}个，跳过")
            continue
            
        prompt_info = SUBJECT_PROMPTS.get(subject_name, subject_name)
        
        print(f"  🔄 正在生成...", end="", flush=True)
        kps = generate_knowledge(grade_name, subject_name, prompt_info)
        
        if kps and len(kps) > 0:
            print(f" 生成了{len(kps)}个知识点")
            inserted = insert_knowledge(conn, gs_id, kps)
            total_inserted += inserted
            print(f"  ✅ 新增{inserted}个知识点 (共{existing+inserted}个)")
        else:
            print(f"  ⚠️ 生成失败，跳过")
        
        # Rate limit: sleep between requests
        if i % 3 == 0:
            sleep(1)
    
    conn.close()
    print(f"\n{'='*60}")
    print(f"🏁 完成！共新增 {total_inserted} 个知识点")

if __name__ == "__main__":
    main()
