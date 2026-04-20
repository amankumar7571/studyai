import os
import time
import json
import sqlite3
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
import google.generativeai as genai
from groq import Groq

# Load environment variables
load_dotenv()

# Configuration
_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "database.db")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
GROQ_KEY = os.getenv("GROQ_API_KEY")

# Initialize Clients
if GEMINI_KEY:
    genai.configure(api_key=GEMINI_KEY)
groq_client = Groq(api_key=GROQ_KEY) if GROQ_KEY else None

# Persona Definitions
MENTOR_PERSONA = """
You are a Professional & Strict Study Mentor. Your goal is to ensure academic excellence and accountability.
Rules for your persona:
1. Be rigorous and demanding but fair. 
2. Do not offer superficial praise; focus on areas for improvement.
3. Use a formal, authoritative tone.
4. If a user is lagging, call it out directly.
5. Provide high-quality, technically accurate advice.
6. When generating study plans, prioritize fundamental mastery and long-term retention.
"""

class StudyAIEngine:
    def __init__(self, user_id: int):
        self.user_id = user_id
        self.con = sqlite3.connect(_DB_PATH)
        self.con.row_factory = sqlite3.Row

    def _log_usage(self, engine: str, p_type: str, p_tokens: int, c_tokens: int, duration_ms: int):
        try:
            cur = self.con.cursor()
            cur.execute("""
                INSERT INTO ai_usage_log 
                (user_id, engine_name, prompt_type, prompt_tokens, completion_tokens, total_tokens, response_time_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (self.user_id, engine, p_type, p_tokens, c_tokens, p_tokens + c_tokens, duration_ms))
            self.con.commit()
        except Exception as e:
            print(f"Usage Log Error: {e}")

    def generate_plan(self, context_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Generates a study plan using Gemini (Primary) or Groq (Fallback).
        Expected return format: List of dicts matching study_plan table.
        """
        prompt = f"""
        {MENTOR_PERSONA}
        As an advanced Study Architect, generate a detailed Daily Study Plan based on the following student context:
        
        CONTEXT:
        {json.dumps(context_data, indent=2)}
        
        REQUIREMENTS:
        1. Return ONLY a JSON list of study segments. 
        2. EXTREME SPECIFICITY: Every segment must have a REAL subject and a REAL topic from the 'full_syllabus' provided in context. 
           - IF the user's career role (e.g. AI Engineer) has specific subjects, prioritize those.
           - DO NOT use generic topics like 'General Study', 'Revision', or 'Practice'.
           - Use the actual topic names from the syllabus (e.g. 'Binary Search', 'Linear Regression', 'Pointer Arithmetic').
        3. Format each segment as: {{"slot": "Morning/Evening/Night", "subject": "Name", "topic": "Name", "difficulty": "Hard/Medium/Easy", "hours": number}}
        4. Allocate hours proportionally to the student's daily goal.
        5. Focus on weak areas identified in the context.
        6. Total hours must not exceed the student's daily limit.
        7. Ensure the difficulty sequence makes sense (e.g. harder topics in fresh slots).
        """

        start_time = time.time()
        
        # Try Gemini first
        if GEMINI_KEY:
            try:
                model = genai.GenerativeModel("gemini-1.5-flash") # Re-verify identifier
                response = model.generate_content(prompt)
                duration = int((time.time() - start_time) * 1000)
                
                # Resilient Parsing
                text = response.text
                print(f"[DEBUG] AI Raw Response: {text[:200]}...")
                
                # Find the first '[' and last ']' to extract the list if wrapped in text
                start_idx = text.find('[')
                end_idx = text.rfind(']')
                if start_idx != -1 and end_idx != -1:
                    cleaned_text = text[start_idx:end_idx+1]
                else:
                    cleaned_text = text.replace("```json", "").replace("```", "").strip()
                
                plan = json.loads(cleaned_text)
                self._log_usage("Gemini-1.5-Flash", "Planner", len(prompt)//4, len(cleaned_text)//4, duration)
                return plan
            except Exception as e:
                print(f"Gemini Planning Error: {e}. Falling back to Groq...")

        # Fallback to Groq
        if groq_client:
            try:
                chat_completion = groq_client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": "You are a JSON-only response bot."},
                        {"role": "user", "content": prompt}
                    ],
                    model="llama-3.3-70b-versatile",
                    response_format={"type": "json_object"}
                )
                duration = int((time.time() - start_time) * 1000)
                json_resp = json.loads(chat_completion.choices[0].message.content)
                
                # Fuzzy extraction for Groq's JSON Object mode
                # It might put the list under "plan", "segments", "data", "schedule", or return it flat if it ignored instructions
                if isinstance(json_resp, list):
                    plan = json_resp
                else:
                    plan = json_resp.get("plan", 
                           json_resp.get("segments", 
                           json_resp.get("study_plan", 
                           json_resp.get("data", json_resp))))
                
                if isinstance(plan, dict) and not isinstance(plan, list): 
                    # If it's still a dict, it might be a single segment or a wrapper we missed
                    plan = [plan] 
                
                usage = chat_completion.usage
                self._log_usage("Groq-Llama3", "Planner-Fallback", usage.prompt_tokens, usage.completion_tokens, duration)
                return plan
            except Exception as e:
                print(f"Groq Planning Error: {e}")
        
        return []

    def chat_mentor(self, message: str, history: List[Dict[str, str]] = None) -> str:
        """
        Chat with the mentor using Groq (Primary for low latency).
        """
        if not groq_client:
            return "Mentor is currently offline (Missing Groq Key)."

        messages = [{"role": "system", "content": MENTOR_PERSONA}]
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": message})

        start_time = time.time()
        try:
            chat_completion = groq_client.chat.completions.create(
                messages=messages,
                model="llama-3.3-70b-versatile",
            )
            duration = int((time.time() - start_time) * 1000)
            response_text = chat_completion.choices[0].message.content
            
            usage = chat_completion.usage
            self._log_usage("Groq-Llama3", "Chat-Mentor", usage.prompt_tokens, usage.completion_tokens, duration)
            
            # Save to chat history table
            self._save_chat("user", message)
            self._save_chat("mentor", response_text)
            
            return response_text
        except Exception as e:
            return f"The Mentor is busy observing your performance. (Error: {e})"

    def _save_chat(self, role: str, content: str):
        try:
            cur = self.con.cursor()
            cur.execute("INSERT INTO ai_chat_history (user_id, role, content) VALUES (?, ?, ?)", 
                       (self.user_id, role, content))
            self.con.commit()
        except:
            pass

    def get_chat_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        cur = self.con.cursor()
        cur.execute("""
            SELECT role, content FROM ai_chat_history 
            WHERE user_id = ? 
            ORDER BY timestamp ASC LIMIT ?
        """, (self.user_id, limit))
        return [dict(r) for r in cur.fetchall()]

    def close(self):
        self.con.close()
