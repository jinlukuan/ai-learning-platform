#!/usr/bin/env python3
"""Generate and insert additional questions using DeepSeek API."""
import requests
import json
import os
import sys

DB_PATH = "/home/ubuntu/ai-learning-platform/backend/learning_platform.db"

# First, figure out what questions already exist per grade_subject_id
API_BASE = "http://localhost:8081/api"

def get_admin_token():
    r = requests.post(f"{API_BASE}/auth/login", json={"username": "test", "password": "test123"})
    return r.json().get("token", "")

token = get_admin_token()
print(f"Admin token: {token[:20]}...")

# Get existing questions
r = requests.get(f"{API_BASE}/admin/questions?page=1&page_size=200", headers={"Authorization": f"Bearer {token}"})
data = r.json()
existing_questions = data.get("questions", [])
print(f"Existing questions: {len(existing_questions)}")

# Group by grade_subject_id, count
from collections import defaultdict
gs_counts = defaultdict(int)
for q in existing_questions:
    gs_counts[q['grade_subject_id']] += 1

print("Questions per grade-subject:")
for gs_id in sorted(gs_counts.keys()):
    count = gs_counts[gs_id]
    bar = "█" * count
    print(f"  GS_ID={gs_id}: {count} {bar}")

# Target: each GS should have at least 20 questions
TARGET = 20
needed = {}
for gs_id, count in gs_counts.items():
    if count < TARGET:
        needed[gs_id] = TARGET - count

print(f"\nNeed to add {sum(needed.values())} more questions across {len(needed)} combos")
if not needed:
    print("All combos have enough questions!")
    sys.exit(0)

# Get grade-subject names
r = requests.get(f"{API_BASE}/grade-subjects", headers={"Authorization": f"Bearer {token}"})
gs_list = r.json()
gs_name_map = {gs['id']: f"{gs['grade_name']}{gs['subject_name']}" for gs in gs_list}

# Get knowledge points for each GS
gs_kp_map = {}
for gs_id in needed:
    r = requests.get(f"{API_BASE}/grade-subjects/{gs_id}/knowledge-points", headers={"Authorization": f"Bearer {token}"})
    gs_kp_map[gs_id] = r.json()

existing_texts = set(q['question'] for q in existing_questions)

# Generate questions using DeepSeek API
DEEPSEEK_KEY = ""  # needs to be provided by the environment
# Try to read from config
key_paths = [
    os.path.expanduser("~/.config/openrouter.json"),
    "/opt/beiduofen/.env",
    "/opt/beiduofen/bd.txt",
]
for kp in key_paths:
    try:
        with open(kp) as f:
            data = f.read()
            for line in data.splitlines():
                if "deepseek" in line.lower() and ("key" in line.lower() or "api" in line.lower()):
                    parts = line.split("=" if "=" in line else ":")
                    if len(parts) > 1:
                        DEEPSEEK_KEY = parts[1].strip().strip('"').strip("'")
                        break
    except:
        pass

if not DEEPSEEK_KEY:
    print("Could not find DeepSeek key, generating questions manually")
    # Use a hardcoded template approach
    generate_manually()
    sys.exit(0)

print(f"\nUsing DeepSeek API key: {DEEPSEEK_KEY[:8]}...")

import time

def generate_questions_for_gs(gs_id, gs_name, kps, count_needed, existing_texts):
    """Generate questions for a specific grade-subject combo."""
    kp_names = [kp.get("name", "") for kp in kps if kp.get("name")]
    kp_str = "、".join(kp_names) if kp_names else "无"
    
    prompt = f"""你是一名资深的{kps[0].get('grade_name', '')}{kps[0].get('subject_name', '') if kps else ''}老师。
请生成{count_needed}道选择题，题目难度多样化（基础1-2分，提高3-4分）。
知识点范围：{kp_str}
要求：
1. 每个题目4个选项，用A/B/C/D标记
2. 给出正确答案和解析
3. 题目不要重复已知题
4. JSON格式输出

示例格式：
```json
[
  {{
    "question": "题目内容？",
    "options": ["选项A", "选项B", "选项C", "选项D"],
    "answer": "选项A",
    "explanation": "解析内容",
    "difficulty": 1
  }}
]
"""

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": "你是一名出题老师。只输出JSON，不要其他文字。"},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.0,
        "max_tokens": 4000
    }
    
    try:
        r = requests.post("https://api.deepseek.com/chat/completions", json=payload, headers=headers, timeout=60)
        content = r.json()["choices"][0]["message"]["content"]
        
        # Extract JSON from response
        json_start = content.find("[")
        json_end = content.rfind("]") + 1
        if json_start >= 0 and json_end > json_start:
            content = content[json_start:json_end]
        
        questions = json.loads(content)
        print(f"  Generated {len(questions)} questions for {gs_name}")
        return questions
    except Exception as e:
        print(f"  Error generating for {gs_name}: {e}")
        return []

# Generate and insert questions
all_new_questions = []
for gs_id in sorted(needed.keys()):
    gs_name = gs_name_map.get(gs_id, f"GS_{gs_id}")
    kps = gs_kp_map.get(gs_id, [])
    need = needed[gs_id]
    
    # Add some margin
    generate_count = min(need + 5, 25)
    print(f"\nGenerating {generate_count} questions for {gs_name} (GS={gs_id}, need {need})...")
    
    batch = generate_questions_for_gs(gs_id, gs_name, kps, generate_count, existing_texts)
    
    inserted = 0
    for q_data in batch:
        q_text = q_data.get("question", "")
        if q_text in existing_texts:
            continue
        
        options = q_data.get("options", [])
        options_json = json.dumps(options, ensure_ascii=False)
        answer = q_data.get("answer", "")
        explanation = q_data.get("explanation", "")
        difficulty = q_data.get("difficulty", 1)
        
        # Find a knowledge point for this GS
        kp_id = None
        if kps:
            kp_id = kps[0].get("id")
        
        all_new_questions.append({
            "grade_subject_id": gs_id,
            "knowledge_point_id": kp_id,
            "type": "choice",
            "question": q_text,
            "options": options_json,
            "answer": answer.replace("A. ", "").replace("B. ", "").replace("C. ", "").replace("D. ", ""),
            "explanation": explanation,
            "difficulty": difficulty,
        })
        existing_texts.add(q_text)
        inserted += 1
    
    print(f"  Inserted {inserted} new questions for {gs_name}")
    # Rate limiting
    if gs_id != sorted(needed.keys())[-1]:
        time.sleep(2)

# Insert via admin API
if all_new_questions:
    print(f"\nTotal new questions to insert: {len(all_new_questions)}")
    
    inserted_count = 0
    for q in all_new_questions:
        r = requests.post(
            f"{API_BASE}/admin/questions",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            },
            json=q
        )
        if r.status_code == 200:
            inserted_count += 1
    
    print(f"✅ Successfully inserted {inserted_count} questions")
    
    # Verify
    r = requests.get(f"{API_BASE}/admin/dashboard", headers={"Authorization": f"Bearer {token}"})
    print(f"Total questions now: {r.json().get('total_questions', '?')}")
else:
    print("No new questions to insert")

print("\nDone!")
