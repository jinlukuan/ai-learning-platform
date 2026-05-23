#!/usr/bin/env python3
"""Clean duplicate questions from the database."""
import sqlite3
import time

DB_PATH = "/home/ubuntu/ai-learning-platform/backend/learning_platform.db"

# Wait for database to be free
for i in range(5):
    try:
        conn = sqlite3.connect(DB_PATH, timeout=30)
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cur.fetchall()]
        print(f"Tables: {tables}")
        
        if 'question' not in tables:
            print("ERROR: 'question' table not found")
            conn.close()
            exit(1)
            
        # Find duplicates
        cur.execute("""
            SELECT grade_subject_id, question, COUNT(*) as cnt, GROUP_CONCAT(id) as ids
            FROM question
            GROUP BY grade_subject_id, question
            HAVING cnt > 1
            ORDER BY cnt DESC
        """)
        dupes = cur.fetchall()
        print(f"Found {len(dupes)} groups of duplicates")
        
        total_deleted = 0
        for gs_id, q_text, cnt, ids_str in dupes:
            ids = sorted([int(i) for i in ids_str.split(',')])
            keep_id = ids[0]
            delete_ids = ids[1:]
            if delete_ids:
                ids_sql = ','.join(str(i) for i in delete_ids)
                cur.execute(f"DELETE FROM question WHERE id IN ({ids_sql})")
                total_deleted += len(delete_ids)
                print(f"  Kept {keep_id}, deleted {len(delete_ids)} → {q_text[:50]}")
        
        conn.commit()
        
        # Verify
        cur.execute("SELECT COUNT(*) FROM question")
        remaining = cur.fetchone()[0]
        print(f"\nDeleted: {total_deleted}")
        print(f"Remaining: {remaining}")
        
        conn.close()
        break
    except Exception as e:
        print(f"Attempt {i+1} failed: {e}")
        time.sleep(3)
