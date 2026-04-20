import os
import secrets
import sqlite3
from flask import Flask, render_template, request, redirect, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from database import init_db, get_db
from logic.planner import generate_ai_study_plan
from logic.analytics import calculate_readiness_score, get_subject_mastery, get_streak_data
from logic.ai_engine import StudyAIEngine

# Absolute path to the database file so the app works regardless of CWD
_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database.db")


# -------------------- APP CONFIG --------------------
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)


# ---- CSRF helpers ----
def _csrf_token():
    """Generate one token per session and reuse it."""
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_hex(32)
    return session["_csrf_token"]


def _verify_csrf():
    """Abort with 403 if CSRF token missing or mismatched."""
    token = request.form.get("_csrf_token", "")
    if not secrets.compare_digest(token, _csrf_token()):
        flash("Invalid request (CSRF). Please try again.", "error")
        return False
    return True


app.jinja_env.globals["csrf_token"] = _csrf_token


# ---- Jinja2 filter: convert decimal hours to human duration ----
@app.template_filter("hours_to_duration")
def hours_to_duration(value):
    """
    Convert decimal hours to a readable string.
    Examples:
        1.5  -> "1h 30min"
        1.66 -> "1h 40min"
        0.5  -> "30min"
        2.0  -> "2h"
    """
    try:
        total_mins = round(float(value) * 60)
    except (TypeError, ValueError):
        return str(value)
    hrs = total_mins // 60
    mins = total_mins % 60
    if hrs == 0:
        return f"{mins}min"
    if mins == 0:
        return f"{hrs}h"
    return f"{hrs}h {mins}min"


def _ensure_db_initialized():
    if app.config.get("TESTING"):
        return
    if not app.config.get("DB_INITIALIZED"):
        init_db()
        app.config["DB_INITIALIZED"] = True


@app.before_request
def _init_db_on_first_request():
    _ensure_db_initialized()


# -------------------- LOGIC HELPERS --------------------

# ---- Motivational quotes rotated daily ----
_QUOTES = [
    ("The expert in anything was once a beginner.", "Helen Hayes"),
    ("Don't watch the clock; do what it does. Keep going.", "Sam Levenson"),
    ("Success is the sum of small efforts, repeated day in and day out.", "R. Collier"),
    ("Discipline is the bridge between goals and accomplishment.", "Jim Rohn"),
    ("Focus on the journey, not the destination.", "Greg Anderson"),
    ("A little progress each day adds up to big results.", "Satya Nani"),
    ("Genius is 1% inspiration and 99% perspiration.", "Thomas Edison"),
    ("It always seems impossible until it's done.", "Nelson Mandela"),
    ("The more that you read, the more things you will know.", "Dr. Seuss"),
    ("Hard work beats talent when talent doesn't work hard.", "Tim Notke"),
    ("Every problem is a gift - without them we wouldn't grow.", "Tony Robbins"),
    ("Push yourself, because no one else is going to do it for you.", "Unknown"),
    ("Great things never come from comfort zones.", "Unknown"),
    ("Dream it. Wish it. Do it.", "Unknown"),
    ("Stay consistent. Results take time.", "Unknown"),
]


def get_motivational_quote():
    """Return (quote, author) rotated by day-of-year, always consistent within a day."""
    from datetime import date
    idx = date.today().timetuple().tm_yday % len(_QUOTES)
    return _QUOTES[idx]


def get_streak(user_id):
    """
    Calculate consecutive completed-study days (IST-aware).
    A streak stays alive if user completed tasks today or yesterday.
    """
    from datetime import datetime, date, timedelta
    import pytz
    try:
        tz = pytz.timezone("Asia/Kolkata")
        today = datetime.now(tz).date()
    except Exception:
        today = date.today()

    con = get_db()
    cur = con.cursor()
    cur.execute("""
        SELECT plan_date FROM study_plan
        WHERE user_id = ? AND status = 'Completed'
        GROUP BY plan_date
        ORDER BY plan_date DESC
    """, (user_id,))
    dates = [r["plan_date"] for r in cur.fetchall()]
    con.close()

    if not dates:
        return 0

    last_study_date = datetime.strptime(dates[0], "%Y-%m-%d").date()

    if last_study_date < today - timedelta(days=1):
        return 0

    count = 0
    current_check = last_study_date
    date_set = set(dates)
    while current_check.isoformat() in date_set:
        count += 1
        current_check -= timedelta(days=1)

    return count


def get_today_focus_score(user_id, today_str):
    """
    Returns (completed_today, total_today, focus_pct) for today's tasks.
    Focus pct = % of today's non-skipped tasks that are completed.
    """
    con = get_db()
    cur = con.cursor()
    cur.execute("""
        SELECT status FROM study_plan
        WHERE user_id = ? AND plan_date = ?
    """, (user_id, today_str))
    rows = cur.fetchall()
    con.close()
    total = len([r for r in rows if r["status"] != "Skipped"])
    completed = len([r for r in rows if r["status"] == "Completed"])
    pct = round((completed / total * 100) if total > 0 else 0, 1)
    return completed, total, pct


def get_recommended_task(user_id, plans, slots_rows):
    """
    Smart recommendation engine:
    - During an active slot -> prefers hardest pending task in that slot
    - Morning (before noon, no active slot) -> prefers Hard-difficulty tasks overall
    - Otherwise -> oldest pending task to reduce backlog
    """
    from datetime import datetime
    import pytz
    try:
        tz = pytz.timezone("Asia/Kolkata")
        now = datetime.now(tz)
    except Exception:
        now = datetime.now()

    today_str = now.date().isoformat()
    now_mins = now.hour * 60 + now.minute
    is_morning = now.hour < 12

    if not plans:
        return None

    plans = [dict(p) if not isinstance(p, dict) else p for p in plans]

    pending = [p for p in plans if p["status"] == "Pending"]
    if not pending:
        return None

    DIFF_SCORE = {"Hard": 3, "Medium": 2, "Easy": 1}

    def task_priority(p):
        diff = DIFF_SCORE.get(p.get("difficulty") or "Medium", 2)
        date_score = p["plan_date"] or "9999"
        return (date_score, -diff)

    active_slot_name = None
    for s in slots_rows:
        try:
            if not s["start_time"] or not s["end_time"]:
                continue
            h1, m1 = map(int, s["start_time"].split(":"))
            h2, m2 = map(int, s["end_time"].split(":"))
            start_m, end_m = h1 * 60 + m1, h2 * 60 + m2
            if start_m <= now_mins <= end_m:
                active_slot_name = s["slot_name"]
                break
        except (ValueError, TypeError, IndexError):
            continue

    if active_slot_name:
        slot_tasks = [p for p in pending if p["slot"] == active_slot_name]
        if slot_tasks:
            best = sorted(slot_tasks, key=lambda p: -DIFF_SCORE.get(p.get("difficulty") or "Medium", 2))[0]
            rec_type = "slot" if best["plan_date"] == today_str else "overdue"
            return {"type": rec_type, "task": dict(best)}

    if is_morning:
        hard_tasks = [p for p in pending if (p.get("difficulty") or "") == "Hard"]
        pool = hard_tasks if hard_tasks else pending
        best = sorted(pool, key=task_priority)[0]
        rec_type = "slot" if best["plan_date"] == today_str else "overdue"
        return {"type": rec_type, "task": dict(best)}

    oldest = sorted(pending, key=task_priority)[0]
    rec_type = "general" if oldest["plan_date"] == today_str else "overdue"
    return {"type": rec_type, "task": dict(oldest)}


def get_last_login(user_id):
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT last_login FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    con.close()
    if row and row["last_login"]:
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(row["last_login"])
            return dt.strftime("%b %d, %H:%M")
        except (ValueError, TypeError, ImportError):
            pass
    return "Never"


def _trigger_weakness_evaluation(user_id, subject, topic):
    """
    Analyzes recent performance to auto-detect weak topics.
    Signals: Low performance score, slow completion, or repeat failures.
    """
    con = get_db()
    cur = con.cursor()

    # Signal 1: Last performance score
    cur.execute("""
        SELECT performance_score, hours_spent, hours_allocated
        FROM topic_progress
        WHERE user_id = ? AND subject = ? AND topic = ?
        ORDER BY id DESC LIMIT 1
    """, (user_id, subject, topic))
    row = cur.fetchone()

    if not row:
        con.close()
        return

    perf = row["performance_score"]
    spent = row["hours_spent"] or 0
    allocated = row["hours_allocated"] or 1

    is_weak = False
    level = 1

    # Logic: Performance score <= 2 is an immediate red flag
    if perf <= 2:
        is_weak = True
        level = 2 if perf == 1 else 1
    # Logic: If spent > 1.5x allocated, it's a mild weakness (struggle)
    elif spent > (allocated * 1.5):
        is_weak = True
        level = 1

    if is_weak:
        cur.execute("""
            INSERT INTO weak_topics (user_id, subject, topic, weakness_level)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, subject, topic)
            DO UPDATE SET weakness_level = MAX(weakness_level, excluded.weakness_level)
        """, (user_id, subject, topic, level))
        con.commit()

    con.close()




def _carry_pending_tasks(uid, today_str):
    con = get_db()
    cur = con.cursor()
    cur.execute("""
        UPDATE study_plan
        SET plan_date = ?
        WHERE user_id = ? AND status = 'Pending' AND plan_date < ?
    """, (today_str, uid, today_str))
    con.commit()
    con.close()


def _generate_plan_for_user(uid):
    """
    AI-Native Plan Generation. 
    """
    try:
        allocation = generate_ai_study_plan(uid)
        
        if not allocation:
            print(f"[ERROR] AI returned no allocation for user {uid}")
            return False, "AI failed to generate a plan. Check API keys or syllabus availability."

        con = get_db()
        cur = con.cursor()
        today = __import__("datetime").date.today().isoformat()

        # Clear existing pending tasks for today
        cur.execute("""
            DELETE FROM study_plan
            WHERE user_id = ? AND plan_date = ? AND slot != 'Manual' AND status = 'Pending'
        """, (uid, today))

        for item in allocation:
            # AI key normalization (be extremely lenient)
            subj = item.get("subject") or item.get("Subject") or "General Study"
            topic = item.get("topic") or item.get("Topic") or item.get("topic_name") or "Self-Directed Review"
            diff = item.get("difficulty") or item.get("Difficulty") or "Medium"
            hrs = item.get("hours") or item.get("Hours") or 1.0
            slot = item.get("slot") or item.get("Slot") or "Morning"

            cur.execute("""
                INSERT INTO study_plan (user_id, slot, subject, topic, difficulty, hours, status, plan_date)
                VALUES (?, ?, ?, ?, ?, ?, 'Pending', ?)
            """, (uid, slot, subj, topic, diff, hrs, today))

        con.commit()
        con.close()
        return True, ""
    except Exception as e:
        print(f"PIVOT Generation Error: {e}")
        return False, f"System Error: {str(e)}"


@app.route("/generate-plan", methods=["POST"])
def generate_plan_route():
    if "user_id" not in session:
        return redirect("/login")
    
    if not _verify_csrf():
        return redirect("/dashboard")

    uid = session["user_id"]
    success, err = _generate_plan_for_user(uid)
    if not success:
        flash(f"AI Mentorship Error: {err}", "danger")
    else:
        flash("Study strategy updated successfully.", "success")
        
    return redirect("/dashboard")


# ==================== AUTH ====================

@app.route("/")
def home():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        if not _verify_csrf():
            return redirect("/register")

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password_raw = request.form.get("password", "").strip()
        age = request.form.get("age")
        stream = request.form.get("stream", "").strip()

        weak_subjects = request.form.get("weak_subjects", "")

        try:
            study_hours = int(request.form.get("study_hours") or 0)
            if not (0 <= study_hours <= 24):
                raise ValueError
        except ValueError:
            flash("Study hours must be a whole number between 0 and 24.", "error")
            return redirect("/register")

        try:
            last_score = int(request.form.get("last_score") or 0)
            if not (0 <= last_score <= 100):
                raise ValueError
        except ValueError:
            flash("Last score must be between 0 and 100.", "error")
            return redirect("/register")

        study_time = request.form.get("study_time", "")
        confidence = request.form.get("confidence", "medium")
        goal = request.form.get("goal", "")
        role = request.form.get("role", "Backend Software Engineer").strip()

        if not name or not email or not password_raw:
            flash("Name, Email and Password are required.", "error")
            return redirect("/register")

        if len(password_raw) < 6:
            flash("Password must be at least 6 characters.", "error")
            return redirect("/register")

        try:
            age = int(age)
            if age < 15 or age > 40:
                flash("Age must be between 15 and 40.", "error")
                return redirect("/register")
        except (TypeError, ValueError):
            flash("Please enter a valid age.", "error")
            return redirect("/register")

        password = generate_password_hash(password_raw)
        con = get_db()
        cur = con.cursor()

        try:
            cur.execute("SELECT id FROM users WHERE email=?", (email,))
            if cur.fetchone():
                flash("This email is already registered. Please login.", "error")
                return redirect("/register")

            cur.execute("""
                INSERT INTO users (name, email, password, age, stream, profile_completed)
                VALUES (?, ?, ?, ?, ?, 1)
            """, (name, email, password, age, stream))

            user_id = cur.lastrowid

            cur.execute("""
                INSERT INTO student_profile
                (user_id, weak_subjects, study_hours, study_time, last_score, confidence, goal, role)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (user_id, weak_subjects, study_hours, study_time,
                  last_score, confidence.lower(), goal, role))

            con.commit()
            session["user_id"] = user_id
            session["user_name"] = name
            flash(f"Welcome, {name}! Account created successfully.", "success")
            return redirect("/dashboard")

        except Exception as e:
            con.rollback()
            flash(f"Registration Error: {str(e)}", "error")
            return redirect("/register")
        finally:
            con.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if not _verify_csrf():
            return redirect("/login")
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter your email and password.", "error")
            return redirect("/login")

        con = get_db()
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cur.fetchone()
        con.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            now_str = __import__("datetime").datetime.now().isoformat()
            con = get_db()
            cur = con.cursor()
            cur.execute("INSERT INTO user_logins (user_id) VALUES (?)", (user["id"],))
            cur.execute("UPDATE users SET last_login = ? WHERE id = ?", (now_str, user["id"]))
            con.commit()
            con.close()

            today = __import__("datetime").date.today().isoformat()
            _carry_pending_tasks(user["id"], today)

            flash(f"Welcome back, {user['name']}!", "success")
            return redirect("/dashboard")

        flash("Invalid email or password. Please try again.", "error")
        return redirect("/login")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    if not _verify_csrf():
        return redirect("/dashboard")
    session.clear()
    flash("You have been logged out.", "info")
    return redirect("/")


# ==================== DASHBOARD ====================

@app.route("/dashboard")
def dashboard():
    try:
        return _dashboard_impl()
    except Exception as e:
        import traceback
        _log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard_error.log")
        with open(_log_path, "a") as f:
            f.write(f"\n--- ERROR at {__import__('datetime').datetime.now()} ---\n")
            traceback.print_exc(file=f)
        raise e

def _dashboard_impl():
    if "user_id" not in session:
        return redirect("/login")

    uid = session["user_id"]
    today = __import__("datetime").date.today().isoformat()
    con = get_db()
    cur = con.cursor()

    # Step 1: Check for today's plan
    cur.execute("""
        SELECT id, slot, subject, topic, difficulty, hours, status, plan_date
        FROM study_plan
        WHERE user_id = ? AND plan_date = ?
        ORDER BY
            CASE status WHEN 'Pending' THEN 0 WHEN 'Skipped' THEN 1 ELSE 2 END,
            id
    """, (uid, today))
    all_plans = cur.fetchall()

    # Step 2: Auto-generate if missing
    if not all_plans:
        success, err = _generate_plan_for_user(uid)
        if not success:
            from flask import flash
            flash(f"AI Strategy Error: {err}", "danger")
        
        # Fresh connection/cursor to ensure we see the COMMITTED changes
        with get_db() as fresh_con:
            fresh_cur = fresh_con.cursor()
            fresh_cur.execute("""
                SELECT id, slot, subject, topic, difficulty, hours, status, plan_date
                FROM study_plan
                WHERE user_id = ? AND plan_date = ?
                ORDER BY
                    CASE status WHEN 'Pending' THEN 0 WHEN 'Skipped' THEN 1 ELSE 2 END,
                    id
            """, (uid, today))
            all_plans = fresh_cur.fetchall()

    cur.execute("""
        SELECT slot_name, start_time, end_time, hours
        FROM study_slots
        WHERE user_id = ?
        ORDER BY id
    """, (uid,))
    slots_rows = cur.fetchall()

    slot_map = {}
    for row in slots_rows:
        slot_map[row["slot_name"]] = row["hours"]
        slot_map[row["slot_name"] + "_start"] = row["start_time"] or ""

    cur.execute("SELECT * FROM student_profile WHERE user_id = ?", (uid,))
    profile = cur.fetchone()

    total = len(all_plans)
    completed = sum(1 for p in all_plans if p["status"] == "Completed")
    pending = sum(1 for p in all_plans if p["status"] == "Pending")
    skipped = sum(1 for p in all_plans if p["status"] == "Skipped")

    total_hrs = round(sum((r["hours"] or 0) for r in slots_rows), 1)
    done_hrs = round(sum((p["hours"] or 0) for p in all_plans if p["status"] == "Completed"), 1)
    progress_pct = round((completed / total * 100) if total > 0 else 0, 1)

    import pytz as _pytz, datetime as _dt
    try:
        _ist_now = _dt.datetime.now(_pytz.timezone("Asia/Kolkata"))
    except:
        _ist_now = _dt.datetime.now()
    now_mins = _ist_now.hour * 60 + _ist_now.minute

    # Determine active slot for filtering dashboard view
    active_slot_name = "Morning" if _ist_now.hour < 12 else ("Evening" if _ist_now.hour < 18 else "Night")
    for s in slots_rows:
        try:
            if not s["start_time"] or not s["end_time"]:
                continue
            h1, m1 = map(int, s["start_time"].split(":"))
            h2, m2 = map(int, s["end_time"].split(":"))
            start_m, end_m = h1 * 60 + m1, h2 * 60 + m2
            if start_m <= now_mins <= end_m:
                active_slot_name = s["slot_name"]
                break
        except (ValueError, TypeError, IndexError):
            continue

    # No longer needed to filter in Python as SQL handles it now
    filtered_plans = all_plans

    cur.execute("""
        SELECT subject, ROUND(SUM(hours), 2) as total_hours
        FROM study_plan
        WHERE user_id = ?
        GROUP BY subject
        ORDER BY total_hours DESC
    """, (uid,))
    chart_rows = cur.fetchall()
    chart_labels = [r["subject"] for r in chart_rows]
    chart_hours = [r["total_hours"] for r in chart_rows]


    focus_done, focus_total, focus_pct = get_today_focus_score(uid, today)
    quote, quote_author = get_motivational_quote()

    # Predicted Completion Days Logic
    from logic.analytics import get_predicted_completion_days
    role = profile["role"] if profile and "role" in profile else "Backend Software Engineer"
    try:
        predicted_days = get_predicted_completion_days(uid, role)
    except Exception:
        predicted_days = 0

    stats = {
        "total": total,
        "completed": completed,
        "pending": pending,
        "skipped": skipped,
        "total_hrs": total_hrs,
        "done_hrs": done_hrs,
        "progress_pct": progress_pct,
        "goal": (profile["goal"] if profile and profile["goal"] else ""),
        "role": (profile["role"] if profile and "role" in profile and profile["role"] else "Backend Software Engineer"),
        "streak": get_streak_data(uid),
        "readiness": calculate_readiness_score(uid),
        "subject_mastery": get_subject_mastery(uid),
        "last_login": get_last_login(uid),
        "recommendation": get_recommended_task(uid, all_plans, slots_rows),
        "focus_done": focus_done,
        "focus_total": focus_total,
        "focus_pct": focus_pct,
        "quote": quote,
        "quote_author": quote_author,
        "predicted_days": predicted_days,
        "active_slot": active_slot_name,
    }

    # Phase-4: Fetch Badges
    cur = con.cursor()
    cur.execute("SELECT badge_name, badge_icon FROM achievements WHERE user_id = ?", (uid,))
    badges = cur.fetchall()

    res = render_template(
        "dashboard.html",
        user=session["user_name"],
        plans=filtered_plans,
        slots=slots_rows,
        slot_map=slot_map,
        profile=profile,
        stats=stats,
        badges=badges,
        chart_labels=chart_labels,
        chart_hours=chart_hours,
        now_hour=_ist_now.hour,
    )
    con.close()
    return res


# ==================== SETTINGS & PROFILE ====================


@app.route("/add-plan", methods=["POST"])
def add_plan():
    if "user_id" not in session:
        return redirect("/login")
    if not _verify_csrf():
        return redirect("/dashboard")

    uid = session["user_id"]
    subject = request.form.get("subject", "").strip()
    topic = request.form.get("topic", "General Revision").strip()
    hours = request.form.get("hours", 1)
    slot = request.form.get("slot", "Manual").strip() or "Manual"

    if not subject:
        flash("Subject name is required.", "error")
        return redirect("/dashboard")

    try:
        hours = float(hours)
        if hours <= 0 or hours > 12:
            raise ValueError
    except ValueError:
        flash("Hours must be a number between 0.5 and 12.", "error")
        return redirect("/dashboard")

    today = __import__("datetime").date.today().isoformat()
    con = get_db()
    cur = con.cursor()
    cur.execute("""
        INSERT INTO study_plan (user_id, slot, subject, topic, difficulty, hours, status, plan_date)
        VALUES (?, ?, ?, ?, 'Medium', ?, 'Pending', ?)
    """, (uid, slot, subject, topic, hours, today))
    con.commit()
    con.close()

    flash(f"'{subject}' added to your study plan.", "success")
    return redirect("/dashboard")


@app.route("/delete/<int:plan_id>", methods=["POST"])
def delete_plan(plan_id):
    if "user_id" not in session:
        return redirect("/login")
    if not _verify_csrf():
        return redirect("/dashboard")

    uid = session["user_id"]
    con = get_db()
    cur = con.cursor()
    cur.execute(
        "DELETE FROM study_plan WHERE id = ? AND user_id = ?",
        (plan_id, uid)
    )
    con.commit()
    con.close()

    flash("Entry deleted.", "info")
    return redirect("/dashboard")


@app.route("/update-topic", methods=["POST"])
def update_topic():
    """Update the STATUS of a study_plan row (Pending / Completed / Skipped)."""
    if "user_id" not in session:
        return redirect("/login")
    if not _verify_csrf():
        return redirect("/dashboard")

    uid = session["user_id"]
    plan_id = request.form.get("id")
    status = request.form.get("status", "Pending")

    valid = {"Pending", "Skipped"}
    if status not in valid and status != "Completed":
        flash("Invalid status value.", "error")
        return redirect("/dashboard")
        
    if status == "Completed":
        flash("Please log your completion using the 'Log' button to track your performance accurately.", "warning")
        return redirect("/dashboard")

    con = get_db()
    cur = con.cursor()

    cur.execute(
        "SELECT id FROM study_plan WHERE id = ? AND user_id = ?",
        (plan_id, uid)
    )
    if cur.fetchone():
        cur.execute(
            "UPDATE study_plan SET status = ? WHERE id = ? AND user_id = ?",
            (status, plan_id, uid)
        )
        con.commit()
        flash(f"Marked as {status}.", "success")
    else:
        flash("Entry not found.", "error")

    con.close()
    return redirect("/dashboard")


@app.route("/complete-topic/<int:plan_id>", methods=["POST"])
def complete_topic(plan_id):
    """
    Phase-3: High-fidelity completion tracking with performance logging.
    """
    if "user_id" not in session:
        return redirect("/login")
    if not _verify_csrf():
        return redirect("/dashboard")

    uid = session["user_id"]

    try:
        hours_spent = float(request.form.get("hours_spent", 0))
    except (ValueError, TypeError):
        hours_spent = 0

    try:
        perf_score = int(request.form.get("performance_score", 3))
    except (ValueError, TypeError):
        perf_score = 3

    con = get_db()
    cur = con.cursor()

    # 1. Fetch task details
    cur.execute("SELECT * FROM study_plan WHERE id = ? AND user_id = ?", (plan_id, uid))
    task = cur.fetchone()
    if not task:
        con.close()
        flash("Task not found.", "error")
        return redirect("/dashboard")

    # 2. Update study_plan status
    cur.execute("UPDATE study_plan SET status = 'Completed' WHERE id = ?", (plan_id,))

    # 3. Log into topic_progress
    cur.execute("""
        INSERT INTO topic_progress (
            user_id, subject, topic, difficulty, hours_allocated,
            hours_spent, completed, performance_score, completion_date
        ) VALUES (?, ?, ?, ?, ?, ?, 1, ?, DATE('now'))
    """, (
        uid, task["subject"], task["topic"], task["difficulty"],
        task["hours"], hours_spent, perf_score
    ))

    # 4. Update daily behavior log
    cur.execute("""
        INSERT INTO daily_study_log (user_id, study_date, total_hours, topics_completed)
        VALUES (?, DATE('now'), ?, 1)
        ON CONFLICT(user_id, study_date)
        DO UPDATE SET total_hours = total_hours + excluded.total_hours,
                      topics_completed = topics_completed + 1
    """, (uid, hours_spent))

    # 5. Adaptive Logic: Check for weakness
    _trigger_weakness_evaluation(uid, task["subject"], task["topic"])

    # Phase-4: Badge Logic (Simple triggers)
    if perf_score == 5:
        cur.execute("INSERT OR IGNORE INTO achievements (user_id, badge_name, badge_icon) VALUES (?, ?, ?)", 
                    (uid, "Quick Learner", "⚡"))
    
    current_streak = get_streak_data(uid)
    if current_streak >= 7:
        cur.execute("INSERT OR IGNORE INTO achievements (user_id, badge_name, badge_icon) VALUES (?, ?, ?)", 
                    (uid, "Consistent Crusader", "🔥"))
    
    if "🔄" in task["topic"]:
        cur.execute("SELECT COUNT(*) as rev_count FROM topic_progress WHERE user_id = ? AND topic LIKE '🔄%' AND completed = 1", (uid,))
        if (cur.fetchone()["rev_count"] or 0) >= 3:
            cur.execute("INSERT OR IGNORE INTO achievements (user_id, badge_name, badge_icon) VALUES (?, ?, ?)", 
                        (uid, "Revision Master", "🧠"))
    
    con.commit()
    con.close()

    flash(f"Success! Marked '{task['topic']}' as completed.", "success")
    return redirect("/dashboard")


# ==================== STUDY SLOTS ====================

@app.route("/add-slots", methods=["POST"])
def add_slots():
    if "user_id" not in session:
        return redirect("/login")
    if not _verify_csrf():
        return redirect("/dashboard")

    uid = session["user_id"]

    def parse_float(val, default=0):
        try:
            return max(0.0, float(val or default))
        except ValueError:
            return default

    def parse_time(val, default):
        import re
        if val and re.match(r'^\d{2}:\d{2}$', val.strip()):
            h, m = int(val[:2]), int(val[3:])
            if 0 <= h <= 23 and 0 <= m <= 59:
                return val.strip()
        return default

    def add_hours_to_time(time_str, hours):
        from datetime import datetime, timedelta
        try:
            base = datetime.strptime(time_str, "%H:%M")
            delta = timedelta(hours=hours)
            result = base + delta
            if result.day > base.day:
                return "23:59"
            return result.strftime("%H:%M")
        except Exception:
            return time_str

    morning_hrs = parse_float(request.form.get("morning_hours"))
    morning_start = parse_time(request.form.get("morning_start"), "06:00")

    evening_hrs = parse_float(request.form.get("evening_hours"))
    evening_start = parse_time(request.form.get("evening_start"), "17:00")

    night_hrs = parse_float(request.form.get("night_hours"))
    night_start = parse_time(request.form.get("night_start"), "21:00")

    for slot_label, hrs in [("Morning", morning_hrs), ("Evening", evening_hrs), ("Night", night_hrs)]:
        if hrs > 8:
            flash(f"{slot_label} slot cannot exceed 8 hours.", "error")
            return redirect("/dashboard")

    total = morning_hrs + evening_hrs + night_hrs
    if total > 16:
        flash("Total daily study time cannot exceed 16 hours. Please reduce your slots.", "error")
        return redirect("/dashboard")

    if total == 0:
        flash("Please enter at least one slot with study hours.", "error")
        return redirect("/dashboard")

    slot_config = [
        ("Morning", morning_start, add_hours_to_time(morning_start, morning_hrs), morning_hrs),
        ("Evening", evening_start, add_hours_to_time(evening_start, evening_hrs), evening_hrs),
        ("Night", night_start, add_hours_to_time(night_start, night_hrs), night_hrs),
    ]

    from datetime import datetime
    def to_minutes(t):
        try:
            h, m = map(int, t.split(":"))
            return h * 60 + m
        except Exception:
            return 0

    active_slots = [(name, s, e, h) for name, s, e, h in slot_config if h > 0]
    overlap_found = False
    for i in range(len(active_slots)):
        for j in range(i + 1, len(active_slots)):
            n1, s1, e1, _ = active_slots[i]
            n2, s2, e2, _ = active_slots[j]
            if to_minutes(s1) < to_minutes(e2) and to_minutes(s2) < to_minutes(e1):
                flash(f"Slots '{n1}' and '{n2}' overlap in time. Please adjust start times or hours.", "error")
                overlap_found = True
    if overlap_found:
        return redirect("/dashboard")

    con = get_db()
    cur = con.cursor()
    cur.execute("DELETE FROM study_slots WHERE user_id = ?", (uid,))

    for slot_name, start, end, hrs in slot_config:
        if hrs > 0:
            cur.execute("""
                INSERT INTO study_slots (user_id, slot_name, start_time, end_time, hours)
                VALUES (?, ?, ?, ?, ?)
            """, (uid, slot_name, start, end, hrs))

    con.commit()
    con.close()

    flash(f"Study slots saved! Total: {round(total, 1)}h/day across {len(active_slots)} slot(s).", "success")
    return redirect("/dashboard")


# ==================== PROFILE ====================

@app.route("/profile")
def profile():
    if "user_id" not in session:
        return redirect("/login")

    uid = session["user_id"]
    con = get_db()
    cur = con.cursor()

    cur.execute("SELECT name, email, age, stream FROM users WHERE id = ?", (uid,))
    user = cur.fetchone()

    cur.execute("""
        SELECT weak_subjects, study_hours, study_time, last_score, confidence, goal
        FROM student_profile WHERE user_id = ?
    """, (uid,))
    profile_data = cur.fetchone()
    con.close()

    return render_template("profile.html", user=user, profile=profile_data)


@app.route("/update-profile", methods=["POST"])
def update_profile():
    if "user_id" not in session:
        return redirect("/login")
    if not _verify_csrf():
        return redirect("/profile")

    uid = session["user_id"]

    weak_subjects = request.form.get("weak_subjects", "").strip()

    try:
        study_hours = int(request.form.get("study_hours") or 0)
        if not (0 <= study_hours <= 24):
            raise ValueError
    except ValueError:
        flash("Study hours must be a whole number between 0 and 24.", "error")
        return redirect("/profile")

    try:
        last_score = int(request.form.get("last_score") or 0)
        if not (0 <= last_score <= 100):
            raise ValueError
    except ValueError:
        flash("Last score must be between 0 and 100.", "error")
        return redirect("/profile")

    study_time = request.form.get("study_time", "")
    confidence = request.form.get("confidence", "medium")
    goal = request.form.get("goal", "")
    role = request.form.get("role", "Backend Software Engineer").strip()

    con = get_db()
    cur = con.cursor()
    cur.execute("""
        UPDATE student_profile
        SET weak_subjects = ?, study_hours = ?, study_time = ?,
            last_score = ?, confidence = ?, goal = ?, role = ?
        WHERE user_id = ?
    """, (weak_subjects, study_hours, study_time,
          last_score, confidence.lower(), goal, role, uid))
    con.commit()
    con.close()

    ok, msg = _generate_plan_for_user(uid)
    if ok:
        flash("Profile updated! Study plan regenerated.", "success")
    else:
        flash(msg, "error")
    return redirect("/dashboard")


# ==================== AI API ENDPOINTS ====================

@app.route("/api/mentor", methods=["POST"])
def mentor_chat():
    if "user_id" not in session:
        return {"error": "Unauthorized"}, 401
    
    message = request.json.get("message")
    if not message:
        return {"error": "Message required"}, 400
        
    uid = session["user_id"]
    engine = StudyAIEngine(uid)
    
    # Get recent history for context
    history = engine.get_chat_history(limit=5)
    formatted_history = []
    for h in history:
        formatted_history.append({"role": "user" if h['role'] == 'user' else "assistant", "content": h['content']})
        
    response = engine.chat_mentor(message, formatted_history)
    engine.close()
    
    return {"response": response}

@app.route("/api/chat-history")
def chat_history():
    if "user_id" not in session:
        return {"error": "Unauthorized"}, 401
    
    uid = session["user_id"]
    engine = StudyAIEngine(uid)
    history = engine.get_chat_history()
    engine.close()
    return {"history": history}

@app.route("/usage")
def usage_stats():
    if "user_id" not in session:
        return redirect("/login")
    
    uid = session["user_id"]
    con = get_db()
    cur = con.cursor()
    cur.execute("""
        SELECT engine_name, prompt_type, total_tokens, response_time_ms, timestamp 
        FROM ai_usage_log WHERE user_id = ? 
        ORDER BY timestamp DESC LIMIT 50
    """, (uid,))
    logs = [dict(r) for r in cur.fetchall()]
    con.close()
    
    return render_template("usage.html", logs=logs)

# ==================== RUN ====================

if __name__ == "__main__":
    _ensure_db_initialized()
    app.run(debug=True)
