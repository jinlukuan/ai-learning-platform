#!/usr/bin/env python3
"""批量生成各年级各科的专属题库 + 知识库"""
import requests, json, time, sys, re

API = "http://localhost:8081/api"

def login():
    r = requests.post(f"{API}/auth/login", json={"username": "test", "password": "test123"})
    return r.json()["token"]

TOKEN = login()
HEADERS = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}

# Read DeepSeek key
DEEPSEEK_KEY = "sk-1b457ee354134a66bf98ff0ac3d0e796"

print(f"DeepSeek Key: {DEEPSEEK_KEY[:8] if DEEPSEEK_KEY else 'NOT FOUND'}...")

# Get all grade-subjects
r = requests.get(f"{API}/grade-subjects", headers=HEADERS)
all_gs = r.json()
print(f"Total grade-subjects: {len(all_gs)}")

# Get existing data
r = requests.get(f"{API}/admin/questions?page=1&page_size=500", headers=HEADERS)
qdata = r.json()
existing_questions = qdata.get("questions", [])
existing_texts = set(q['question'] for q in existing_questions)

from collections import defaultdict
existing_per_gs = defaultdict(int)
for q in existing_questions:
    existing_per_gs[q['grade_subject_id']] += 1

# Check which GS have knowledge points
def get_kp(gs_id):
    r = requests.get(f"{API}/grade-subjects/{gs_id}/knowledge-points", headers=HEADERS)
    return r.json()

# Target: 20 questions per GS
TOTAL_CREATED = 0

for gs in all_gs:
    gs_id = gs['id']
    gname = gs['grade_name']
    sname = gs['subject_name']
    existing = existing_per_gs.get(gs_id, 0)
    need = max(0, 20 - existing)
    
    if need == 0 and existing >= 20:
        print(f"✅ GS_ID={gs_id:>3} {gname:<6}{sname:<4} — 已有{existing}题 ✓")
        continue
    
    kps = get_kp(gs_id)
    print(f"\n📚 GS_ID={gs_id:>3} {gname:<6}{sname:<4} — 已有{existing}题，还需{need}题")
    
    # Step 1: Create knowledge points if none exist
    if not kps:
        print(f"  📝 创建知识点中...")
        subject_prompts = {
            "语文": "识字、写字、阅读、古诗词、语法修辞",
            "数学": "数与运算、图形与几何、统计与概率、方程与不等式、函数",
            "英语": "词汇、语法、时态、阅读、写作",
            "物理": "力学、热学、光学、电磁学、运动学",
            "化学": "化学变化、元素化合物、化学实验、化学计算",
            "生物": "细胞、遗传进化、人体生理、生态系统",
            "历史": "中国古代史、中国近代史、世界史",
            "地理": "自然地理、人文地理、区域地理",
            "政治": "法律、经济、哲学、政治制度、思想道德",
        }
        prompt_text = subject_prompts.get(sname, f"{sname}基础知识、进阶知识、综合应用")
        
        for kp_name in prompt_text.split("、"):
            kp_name = kp_name.strip()
            if len(kp_name) < 2: continue
            content = f"{gname}{sname}{kp_name}"
            order = prompt_text.split("、").index(kp_name) + 1 if kp_name in prompt_text else 1
            r = requests.post(f"{API}/admin/knowledge-points", headers=HEADERS, json={
                "grade_subject_id": gs_id,
                "name": kp_name,
                "content": content,
                "order": order,
            })
            if r.status_code == 200:
                print(f"    ✅ 知识点: {kp_name}")
        kps = get_kp(gs_id)
    
    print(f"  知识点: {[kp['name'] for kp in kps]}")
    
    if need <= 0:
        continue
    
    # Step 2: Generate questions using DeepSeek
    if not DEEPSEEK_KEY:
        print("  ❌ 无 API Key，跳过")
        continue
    
    kp_names = [kp['name'] for kp in kps]
    generate_count = min(need + 5, 25)  # Generate a bit more than needed
    
    prompt = f"""你是一名{gname}{sname}老师。请生成{generate_count}道选择题，面向{gname}学生。
知识点范围：{', '.join(kp_names)}
难度：基础1-2分，中等3分，较难4-5分（混合出题）

直接输出JSON数组，不要其他文字：
[
  {{
    "q": "题目内容？",
    "opts": ["A选项", "B选项", "C选项", "D选项"],
    "ans": "正确答案文本",
    "exp": "解析",
    "diff": 2
  }}
]"""

    try:
        resp = requests.post(
            "https://api.deepseek.com/chat/completions",
            json={
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": "你是一名资深出题老师。只输出JSON数组，不要任何其他文字。"},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.0,
                "max_tokens": 4096,
            },
            headers={"Authorization": f"Bearer {DEEPSEEK_KEY}", "Content-Type": "application/json"},
            timeout=90
        )
        content = resp.json()["choices"][0]["message"]["content"]
        
        # Extract JSON
        json_match = re.search(r'\[[\s\S]*\]', content)
        if not json_match:
            print(f"  ❌ 无法解析回复: {content[:100]}")
            time.sleep(2)
            continue
        
        questions = json.loads(json_match.group())
        print(f"  🔄 生成了{len(questions)}道题")
        
        inserted = 0
        for q in questions:
            q_text = q.get("q", "").strip()
            if not q_text or q_text in existing_texts:
                continue
            
            options = q.get("opts", [])
            if len(options) != 4:
                continue
            
            options_json = json.dumps(options, ensure_ascii=False)
            answer = q.get("ans", "")
            explanation = q.get("exp", "")
            difficulty = q.get("diff", 2)
            
            # Choose a KP
            kp_id = None
            if kps:
                kp_id = kps[0]['id']
            
            r = requests.post(f"{API}/admin/questions", headers=HEADERS, json={
                "grade_subject_id": gs_id,
                "knowledge_point_id": kp_id,
                "type": "choice",
                "question": q_text,
                "options": options_json,
                "answer": answer,
                "explanation": explanation,
                "difficulty": difficulty,
            })
            if r.status_code == 200:
                inserted += 1
                existing_texts.add(q_text)
        
        TOTAL_CREATED += inserted
        print(f"  ✅ 成功插入{inserted}题")
        
    except Exception as e:
        print(f"  ❌ 出错: {e}")
    
    time.sleep(3)  # Rate limit

# Final report
r = requests.get(f"{API}/admin/dashboard", headers=HEADERS)
print(f"\n{'='*50}")
print(f"全部完成！共新增 {TOTAL_CREATED} 道题")
print(f"题库总数: {r.json().get('total_questions', '?')}")
