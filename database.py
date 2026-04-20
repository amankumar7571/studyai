import os
import sqlite3

# Absolute path so database.py works from any working directory
_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database.db")


# -------------------- DB CONNECTION --------------------
def get_connection():
    return sqlite3.connect(_DB_PATH)


def get_db():
    con = sqlite3.connect(_DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


# -------------------- INIT DATABASE --------------------
def init_db():

    con = get_connection()
    cur = con.cursor()

    # Enable foreign keys
    cur.execute("PRAGMA foreign_keys = ON")

    # -------------------- USERS TABLE --------------------
    cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    age INTEGER CHECK(age BETWEEN 15 AND 120),
    stream TEXT,
    profile_completed INTEGER DEFAULT 0
)
""")

    # -------------------- STUDENT PROFILE --------------------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS student_profile (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER UNIQUE,
        weak_subjects TEXT,
        study_hours INTEGER CHECK(study_hours BETWEEN 0 AND 24),
        study_time TEXT,
        last_score INTEGER CHECK(last_score BETWEEN 0 AND 100),
        confidence TEXT,
        goal TEXT,
        role TEXT DEFAULT 'Backend Software Engineer',

        FOREIGN KEY(user_id)
        REFERENCES users(id)
        ON DELETE CASCADE
    )
    """)

    # -------------------- STUDY PLAN (REDESIGNED) --------------------
    # Proper columns: slot, subject, topic, hours, status, plan_date
    # status: Pending | Completed | Skipped
    cur.execute("""
    CREATE TABLE IF NOT EXISTS study_plan (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        slot TEXT NOT NULL,
        subject TEXT NOT NULL,
        topic TEXT DEFAULT 'General Revision',
        difficulty TEXT DEFAULT 'Medium',
        hours REAL NOT NULL DEFAULT 1.0 CHECK(hours BETWEEN 0 AND 24),
        status TEXT DEFAULT 'Pending' CHECK(status IN ('Pending', 'Completed', 'Skipped')),
        plan_date TEXT DEFAULT (DATE('now')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY(user_id)
        REFERENCES users(id)
        ON DELETE CASCADE
    )
    """)

    # -------------------- STUDY SLOTS --------------------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS study_slots (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        slot_name TEXT NOT NULL,
        start_time TEXT,
        end_time TEXT,
        hours REAL NOT NULL DEFAULT 0 CHECK(hours BETWEEN 0 AND 24),

        FOREIGN KEY(user_id)
        REFERENCES users(id)
        ON DELETE CASCADE
    )
    """)

    # -------------------- INDEXES --------------------
    cur.execute("CREATE INDEX IF NOT EXISTS idx_study_plan_user_status ON study_plan(user_id, status)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_study_slots_user ON study_slots(user_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_study_plan_date ON study_plan(plan_date)")

    # -------------------- SUBJECT TOPICS --------------------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS subject_topics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        subject TEXT NOT NULL,
        topic_name TEXT NOT NULL,
        difficulty TEXT DEFAULT 'Medium',
        difficulty_score INTEGER DEFAULT 1
    )
    """)

    # -------------------- USER LOGINS --------------------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS user_logins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)

    # -------------------- TOPIC SEQUENCE --------------------
    # Tracks last studied topic index per user per subject.
    # Enables persistent sequential topic progression across plan generations.
    cur.execute("""
    CREATE TABLE IF NOT EXISTS topic_sequence (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        subject TEXT NOT NULL,
        last_topic TEXT,
        topic_index INTEGER DEFAULT 0,
        UNIQUE(user_id, subject),
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_topic_sequence_user ON topic_sequence(user_id)")

    # -------------------- PHASE-3: INTELLIGENCE TABLES --------------------

    # 1. Topic Progress Table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS topic_progress (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        subject TEXT NOT NULL,
        topic TEXT NOT NULL,
        difficulty TEXT,
        difficulty_score INTEGER,
        hours_allocated REAL,
        hours_spent REAL DEFAULT 0,
        completed INTEGER DEFAULT 0,
        performance_score INTEGER DEFAULT 0,
        completion_date TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)

    # 2. Daily Study Log
    cur.execute("""
    CREATE TABLE IF NOT EXISTS daily_study_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        study_date TEXT DEFAULT (DATE('now')),
        total_hours REAL DEFAULT 0,
        topics_completed INTEGER DEFAULT 0,
        productivity_score INTEGER DEFAULT 0,
        UNIQUE(user_id, study_date),
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)

    # 3. Weak Topic Tracker
    cur.execute("""
    CREATE TABLE IF NOT EXISTS weak_topics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        subject TEXT NOT NULL,
        topic TEXT NOT NULL,
        weakness_level INTEGER DEFAULT 1,
        UNIQUE(user_id, subject, topic),
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)

    # -------------------- PHASE-4: GAMIFICATION & GOALS --------------------
    
    # 1. Achievements Table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS achievements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        badge_name TEXT NOT NULL,
        badge_icon TEXT,
        earned_date TEXT DEFAULT (DATE('now')),
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
    
    # -------------------- PHASE-5: AI LOGGING & CHAT --------------------

    # 1. AI Usage Log
    cur.execute("""
    CREATE TABLE IF NOT EXISTS ai_usage_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        engine_name TEXT NOT NULL,
        prompt_type TEXT NOT NULL,
        prompt_tokens INTEGER,
        completion_tokens INTEGER,
        total_tokens INTEGER,
        response_time_ms INTEGER,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)

    # 2. AI Chat History
    cur.execute("""
    CREATE TABLE IF NOT EXISTS ai_chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        role TEXT NOT NULL, -- 'user' or 'mentor'
        content TEXT NOT NULL,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)

    # -------------------- INDEXES PHASE-5 --------------------
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ai_usage_user ON ai_usage_log(user_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ai_chat_user ON ai_chat_history(user_id)")

    # -------------------- INDEXES PHASE-3 --------------------
    cur.execute("CREATE INDEX IF NOT EXISTS idx_topic_progress_user ON topic_progress(user_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_daily_log_user_date ON daily_study_log(user_id, study_date)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_weak_topics_user ON weak_topics(user_id)")

    con.commit()

    # ---- DATA CLEANUP: Fix existing NULL hours ----
    cur.execute("UPDATE study_plan SET hours = 1.0 WHERE hours IS NULL")
    cur.execute("UPDATE study_slots SET hours = 0.0 WHERE hours IS NULL")
    con.commit()

    # ---- MIGRATE: add new columns to study_plan if upgrading old DB ----
    _migrate_study_plan(cur, con)
    _migrate_users(cur, con)
    _migrate_topic_sequence(cur, con)
    _migrate_phase3(cur, con)
    _migrate_phase4(cur, con)
    _migrate_phase5(cur, con)

    con.close()
    print("[OK] Placement Planner Database Ready.")


def _migrate_study_plan(cur, con):
    """
    Safe migration: add new columns to existing tables if upgrading old DB.
    """
    # ---- study_plan columns ----
    existing_sp = {row[1] for row in cur.execute("PRAGMA table_info(study_plan)")}
    sp_migrations = [
        ("slot",       "TEXT NOT NULL DEFAULT 'General'"),
        ("subject",    "TEXT NOT NULL DEFAULT 'General'"),
        ("topic",      "TEXT DEFAULT 'General Revision'"),
        ("difficulty", "TEXT DEFAULT 'Medium'"),
        ("status",     "TEXT DEFAULT 'Pending'"),
        ("plan_date",  "TEXT DEFAULT (DATE('now'))"),
    ]
    for col_name, col_def in sp_migrations:
        if col_name not in existing_sp:
            try:
                cur.execute(f"ALTER TABLE study_plan ADD COLUMN {col_name} {col_def}")
                con.commit()
                print(f"[MIGRATE] Added column: study_plan.{col_name}")
            except Exception as e:
                print(f"[MIGRATE] Skip study_plan.{col_name}: {e}")

    # ---- subject_topics: difficulty_score ----
    existing_st = {row[1] for row in cur.execute("PRAGMA table_info(subject_topics)")}
    if "difficulty_score" not in existing_st:
        try:
            cur.execute("ALTER TABLE subject_topics ADD COLUMN difficulty_score INTEGER DEFAULT 1")
            con.commit()
            print("[MIGRATE] Added column: subject_topics.difficulty_score")
        except Exception as e:
            print(f"[MIGRATE] Skip subject_topics.difficulty_score: {e}")

    # ---- student_profile: role ----
    existing_prof = {row[1] for row in cur.execute("PRAGMA table_info(student_profile)")}
    if "role" not in existing_prof:
        try:
            cur.execute("ALTER TABLE student_profile ADD COLUMN role TEXT DEFAULT 'Backend Software Engineer'")
            con.commit()
            print("[MIGRATE] Added column: student_profile.role")
        except Exception as e:
            print(f"[MIGRATE] Skip student_profile.role: {e}")


def _migrate_users(cur, con):
    """
    Migration for users table.
    """
    existing = {row[1] for row in cur.execute("PRAGMA table_info(users)")}
    if "last_login" not in existing:
        try:
            cur.execute("ALTER TABLE users ADD COLUMN last_login TEXT")
            con.commit()
            print("[MIGRATE] Added column: users.last_login")
        except Exception as e:
            print(f"[MIGRATE] Skip users.last_login: {e}")


def _migrate_topic_sequence(cur, con):
    """
    Safe migration: ensure topic_sequence table exists for older databases
    that were created before Phase-2.
    """
    # The table is already created by init_db via CREATE TABLE IF NOT EXISTS,
    # but if the DB was initialised before this code existed we need the index too.
    try:
        cur.execute("CREATE INDEX IF NOT EXISTS idx_topic_sequence_user ON topic_sequence(user_id)")
        con.commit()
    except Exception as e:
        print(f"[MIGRATE] topic_sequence index: {e}")


def _migrate_phase3(cur, con):
    """
    Ensure Phase-3 behavioral intelligence tables exist.
    """
    # Tables are created with CREATE TABLE IF NOT EXISTS in init_db.
    # This migration ensures indexes are also created for existing databases.
    try:
        cur.execute("CREATE INDEX IF NOT EXISTS idx_topic_progress_user ON topic_progress(user_id)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_daily_log_user_date ON daily_study_log(user_id, study_date)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_weak_topics_user ON weak_topics(user_id)")
        con.commit()
    except Exception as e:
        print(f"[MIGRATE] Phase-3 indexes error: {e}")


def _migrate_phase4(cur, con):
    """
    Ensures Phase-4 gamification tables exist.
    """
    cur.execute("""
    CREATE TABLE IF NOT EXISTS achievements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        badge_name TEXT NOT NULL,
        badge_icon TEXT,
        earned_date TEXT DEFAULT (DATE('now')),
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS user_goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL UNIQUE,
        target_date TEXT,
        target_role TEXT,
        daily_hour_goal REAL DEFAULT 4,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
    con.commit()


def _migrate_phase5(cur, con):
    """
    Ensure AI logging and chat tables exist.
    """
    cur.execute("""
    CREATE TABLE IF NOT EXISTS ai_usage_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        engine_name TEXT NOT NULL,
        prompt_type TEXT NOT NULL,
        prompt_tokens INTEGER,
        completion_tokens INTEGER,
        total_tokens INTEGER,
        response_time_ms INTEGER,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS ai_chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ai_usage_user ON ai_usage_log(user_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_ai_chat_user ON ai_chat_history(user_id)")
    con.commit()


# -------------------- RUN DIRECTLY --------------------
if __name__ == "__main__":
    init_db()