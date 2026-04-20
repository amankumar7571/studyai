import os
import sqlite3
import json
from datetime import datetime, date
from typing import List, Dict, Any
from logic.ai_engine import StudyAIEngine

_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "database.db")

def get_full_user_context(user_id: int) -> Dict[str, Any]:
    """
    Collects everything we know about the user to feed the AI.
    """
    con = sqlite3.connect(_DB_PATH)
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    # 1. Profile
    cur.execute("SELECT * FROM student_profile WHERE user_id = ?", (user_id,))
    profile = dict(cur.fetchone() or {})

    # 2. Mastery / Progress
    cur.execute("""
        SELECT subject, topic, performance_score, hours_spent, completed 
        FROM topic_progress WHERE user_id = ?
    """, (user_id,))
    progress = [dict(r) for r in cur.fetchall()]

    # 3. Weak Topics
    cur.execute("SELECT subject, topic, weakness_level FROM weak_topics WHERE user_id = ?", (user_id,))
    weaknesses = [dict(r) for r in cur.fetchall()]

    # 4. Recent History (Last 7 Days)
    cur.execute("""
        SELECT subject, topic, status, plan_date FROM study_plan 
        WHERE user_id = ? AND plan_date >= DATE('now', '-7 days')
    """, (user_id,))
    history = [dict(r) for r in cur.fetchall()]

    # 5. Study Slots
    cur.execute("SELECT slot_name, hours, start_time FROM study_slots WHERE user_id = ?", (user_id,))
    slots = [dict(r) for r in cur.fetchall()]

    # 6. Global Syllabus Context (to ensure specific topic generation)
    cur.execute("SELECT subject, topic_name FROM subject_topics")
    syllabus = {}
    for row in cur.fetchall():
        s = row["subject"]
        t = row["topic_name"]
        if s not in syllabus: syllabus[s] = []
        syllabus[s].append(t)

    con.close()

    return {
        "profile": profile,
        "history": history,
        "mastery_progress": progress,
        "detected_weaknesses": weaknesses,
        "available_slots": slots,
        "full_syllabus": syllabus, # KEY: Giving the AI the real topics to pick from
        "current_date": date.today().isoformat()
    }

def generate_ai_study_plan(user_id: int) -> List[Dict[str, Any]]:
    """
    The new AI-native entry point for plan generation.
    """
    # 1. Gather Context
    context = get_full_user_context(user_id)
    
    # 2. Invoke AI Engine
    engine = StudyAIEngine(user_id)
    plan = engine.generate_plan(context)
    engine.close()

    # 3. Post-Process & Persist
    if not plan:
        return []

    # Ensure plan is saved to DB (Handled by app.py's calling logic usually, 
    # but we return the structured list here).
    return plan

# Legacy wrapper to maintain compatibility with existing app.py calls
def generate_study_plan(profile, slots, slot_times=None):
    """
    DEPRECATED: Rule-based heuristic generation.
    Redirects to the new AI-native flow.
    """
    user_id = profile.get("user_id")
    if not user_id:
        return []
    
    return generate_ai_study_plan(user_id)
