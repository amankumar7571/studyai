"""
logic/analytics.py - Performance Analytics & Readiness Forecasting
=================================================================
Calculates high-level metrics from Phase-3 behavioral data to power 
the Performance Hub and Adaptive Revision Engine.
"""

import sqlite3
import os
from datetime import datetime, timedelta

_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "database.db")

def calculate_readiness_score(user_id):
    """
    Calculates the overall 'Interview Readiness' score (0-100).
    Derived from:
    - Subject Coverage: (Completed Topics / Total Topics) * 50%
    - Mastery: (Avg Performance Score / 5) * 50%
    """
    try:
        with sqlite3.connect(_DB_PATH) as con:
            con.row_factory = sqlite3.Row
            cur = con.cursor()

            # 1. Coverage Calculation
            cur.execute("SELECT COUNT(*) as total FROM subject_topics")
            total_topics = cur.fetchone()["total"] or 1

            cur.execute("""
                SELECT COUNT(DISTINCT topic) as completed
                FROM topic_progress
                WHERE user_id = ? AND completed = 1
            """, (user_id,))
            completed_count = cur.fetchone()["completed"] or 0
            coverage = (completed_count / total_topics) * 50

            # 2. Mastery Calculation (Performance Scores)
            cur.execute("""
                SELECT AVG(performance_score) as avg_score
                FROM topic_progress
                WHERE user_id = ? AND completed = 1
            """, (user_id,))
            avg_score = cur.fetchone()["avg_score"] or 0
            # Map avg 1-5 to 0-50
            mastery = (avg_score / 5) * 50

            # 3. Enhanced Metrics: Streaks & Weaknesses
            streak = get_streak_data(user_id)
            streak_bonus = 0
            if streak >= 14:
                streak_bonus = 10
            elif streak >= 7:
                streak_bonus = 5
                
            # Penalty for ignored weak topics
            cur.execute("SELECT COUNT(*) as w_count FROM weak_topics WHERE user_id = ?", (user_id,))
            weak_count = cur.fetchone()["w_count"] or 0
            weakness_penalty = min(15, weak_count * 2) # max -15% penalty

            final_score = coverage + mastery + streak_bonus - weakness_penalty
            return max(0, min(100, round(final_score, 1)))
    except Exception as e:
        print(f"Readiness Score Error: {e}")
        return 0

def get_predicted_completion_days(user_id, role):
    """
    Estimates days left to complete the role's assigned syllabus
    based on the user's average topic completion velocity.
    """
    try:
        with sqlite3.connect(_DB_PATH) as con:
            con.row_factory = sqlite3.Row
            cur = con.cursor()
            
            # 1. Total Topics (Global baseline)
            cur.execute("SELECT COUNT(*) as total FROM subject_topics")
            row = cur.fetchone()
            total_role_topics = row["total"] if row else 1
            
            # 2. Completed Topics
            cur.execute("SELECT COUNT(DISTINCT topic) as done FROM topic_progress WHERE user_id = ? AND completed = 1", (user_id,))
            row = cur.fetchone()
            completed = row["done"] if row else 0
            remaining = max(0, total_role_topics - completed)
            
            if remaining == 0:
                return 0
                
            # 3. Velocity (Avg topics per day studied)
            cur.execute("SELECT AVG(topics_completed) as velocity FROM daily_study_log WHERE user_id = ? AND topics_completed > 0", (user_id,))
            row = cur.fetchone()
            velocity = row["velocity"] if row else None
            
            if not velocity or velocity < 1:
                velocity = 2.0 # Default fallback
                
            return round(remaining / velocity)
    except Exception as e:
        print(f"Predicted Days Error: {e}")
        return 0

def get_subject_mastery(user_id):
    """
    Returns mastery percentage per subject.
    Format: {subject: readiness_pct}
    """
    try:
        with sqlite3.connect(_DB_PATH) as con:
            con.row_factory = sqlite3.Row
            cur = con.cursor()

            cur.execute("SELECT subject, COUNT(*) as total_in_subj FROM subject_topics GROUP BY subject")
            totals = {row["subject"]: row["total_in_subj"] for row in cur.fetchall()}

            cur.execute("""
                SELECT subject, COUNT(DISTINCT topic) as done, AVG(performance_score) as avg_p
                FROM topic_progress
                WHERE user_id = ? AND completed = 1
                GROUP BY subject
            """, (user_id,))
            
            mastery_map = {}
            for row in cur.fetchall():
                subj = row["subject"]
                done = row["done"]
                avg_p = row["avg_p"] or 0
                total = totals.get(subj, 1)
                
                # (Coverage * 0.5) + (Avg Performance/5 * 0.5)
                readiness = ((done / total) * 50) + ((avg_p / 5) * 50)
                mastery_map[subj] = round(readiness, 1)

            return mastery_map
    except Exception as e:
        print(f"Subject Mastery Error: {e}")
        return {}

def get_streak_data(user_id):
    """
    Calculates current study streak by checking daily_study_log.
    """
    try:
        with sqlite3.connect(_DB_PATH) as con:
            cur = con.cursor()
            cur.execute("""
                SELECT study_date FROM daily_study_log
                WHERE user_id = ? AND topics_completed > 0
                ORDER BY study_date DESC
            """, (user_id,))
            dates = [datetime.strptime(row[0], "%Y-%m-%d").date() for row in cur.fetchall()]

        if not dates: return 0
        
        streak = 0
        current = datetime.now().date()
        
        if dates[0] < current - timedelta(days=1):
            return 0
        
        if dates[0] == current or dates[0] == current - timedelta(days=1):
            streak = 1
            for i in range(1, len(dates)):
                if dates[i] == dates[i-1] - timedelta(days=1):
                    streak += 1
                elif dates[i] == dates[i-1]:
                    continue
                else:
                    break
        return streak
    except Exception as e:
        print(f"Streak Data Error: {e}")
        return 0

def get_revision_candidates(user_id):
    """
    Identifies topics that need revision based on Low Mastery or Spaced Repetition.
    """
    try:
        with sqlite3.connect(_DB_PATH) as con:
            con.row_factory = sqlite3.Row
            cur = con.cursor()
            
            # 1. Low Mastery Revision
            cur.execute("""
                SELECT subject, topic, performance_score, completion_date
                FROM topic_progress
                WHERE user_id = ? AND completed = 1 AND performance_score <= 2
            """, (user_id,))
            low_mastery = [dict(r) for r in cur.fetchall()]

            # 2. Spaced Repetition (Completed 14+ days ago)
            cur.execute("""
                SELECT subject, topic, completion_date
                FROM topic_progress
                WHERE user_id = ? AND completed = 1 
                AND completion_date <= DATE('now', '-14 days')
            """, (user_id,))
            spaced_rep = [dict(r) for r in cur.fetchall()]
            
            return {"low_mastery": low_mastery, "spaced_rep": spaced_rep}
    except Exception as e:
        print(f"Revision Candidates Error: {e}")
        return {"low_mastery": [], "spaced_rep": []}
