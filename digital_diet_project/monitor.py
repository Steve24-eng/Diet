
import time
import os
import tkinter as tk
from tkinter import Label
import mss
import mss.tools
import google.generativeai as genai
from PIL import Image
import threading
from datetime import datetime
import sqlite3
import sys

# --- DEBUG LOGGING ---
DEBUG_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "monitor_debug.txt")
def dprint(msg):
    timestamp = datetime.now().strftime('%H:%M:%S')
    formatted = f"[{timestamp}] {msg}"
    print(formatted, flush=True)
    with open(DEBUG_LOG, "a", encoding="utf-8") as f:
        f.write(formatted + "\n")

dprint("Monitor script loaded.")
GOOGLE_API_KEY = 'AIzaSyCfq3DrawQwFQKmIhEFY3JwPzSjGpDkvAY'
CHECK_INTERVAL_SECONDS = 10
OVERTIME_THRESHOLD_MINUTES = 30
LOW_SCORE_THRESHOLD = 40

# Standardized DB Path (Match App.py)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')
DB_PATH = os.path.join(INSTANCE_DIR, 'digital_diet.db')

if not os.path.exists(INSTANCE_DIR):
    os.makedirs(INSTANCE_DIR)

# --- GLOBAL STATE ---
current_activity = "Unknown"
activity_start_time = datetime.now()
last_score = 100

import json

def log_to_db(data):
    """Logs the activity to the database."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        # Ensure table exists with NEW schema
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS live_activity (
                id INTEGER PRIMARY KEY,
                timestamp DATETIME,
                activity_name TEXT,
                productivity INTEGER,
                distraction INTEGER,
                stress INTEGER,
                mental_state TEXT,
                risk_level TEXT,
                alert_text TEXT
            )
        ''')
        
        # Add columns if they don't exist (Migration for existing DB)
        try:
            cursor.execute("ALTER TABLE live_activity ADD COLUMN productivity INTEGER")
        except: pass
        try:
            cursor.execute("ALTER TABLE live_activity ADD COLUMN distraction INTEGER")
        except: pass
        try:
            cursor.execute("ALTER TABLE live_activity ADD COLUMN stress INTEGER")
        except: pass
        try:
            cursor.execute("ALTER TABLE live_activity ADD COLUMN mental_state TEXT")
        except: pass
        try:
            cursor.execute("ALTER TABLE live_activity ADD COLUMN risk_level TEXT")
        except: pass
        try:
            cursor.execute("ALTER TABLE live_activity ADD COLUMN alert_text TEXT")
        except: pass

        cursor.execute("""
            INSERT INTO live_activity 
            (timestamp, activity_name, productivity, distraction, stress, mental_state, risk_level, alert_text) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now(), 
            data.get("activity", "Unknown"), 
            data.get("productivity", 50),
            data.get("distraction", 0),
            data.get("stress", 0),
            data.get("mental_state", "Neutral"),
            data.get("risk_level", "Low"),
            data.get("alert_text", "")
        ))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"DB Log Error: {e}")

# ... (GEMINI SETUP is unchanged) ...
try:
    genai.configure(api_key=GOOGLE_API_KEY)
    model = genai.GenerativeModel('gemini-2.0-flash-lite')
except Exception as e:
    dprint(f"GenAI Config Error: {e}")

def show_alert(message, color="#ffdddd"):
    """Displays a non-intrusive alert overlay."""
    def _run():
        try:
            root = tk.Tk()
            root.overrideredirect(True) # Remove window decorations
            root.geometry("400x150+50+50") # Top left corner
            root.wm_attributes("-topmost", True)
            root.wm_attributes("-alpha", 0.9)
            root.configure(bg=color)

            # Close on click
            def on_click(event):
                root.destroy()
            
            root.bind("<Button-1>", on_click)

            lbl = Label(root, text=message, font=("Arial", 12), bg=color, wraplength=350, justify="left")
            lbl.pack(expand=True, padx=20, pady=20)
            lbl.bind("<Button-1>", on_click)

            # Auto close after 10 seconds
            root.after(10000, root.destroy)
            root.mainloop()
        except Exception as e:
            print(f"Alert UI Error: {e}")

    # Run UI in separate thread to not block monitor
    t = threading.Thread(target=_run)
    t.start()

def capture_screen():
    """Captures the primary monitor and saves as a temp file."""
    try:
        with mss.mss() as sct:
            filename = os.path.join(BASE_DIR, "monitor_screenshot.png")
            monitor = sct.monitors[1] # Primary monitor
            sct.shot(output=filename)
            return filename
    except Exception as e:
        dprint(f"Screen Capture Error: {e}")
        return None

def analyze_screen():
    global current_activity, activity_start_time, last_score

    dprint("Capturing screen...")
    image_path = capture_screen()
    
    try:
        with Image.open(image_path) as img:
            img.load()
            
            prompt = """
            You are a digital habit tracker. Analyze this screenshot.
            Return ONLY a single line in this format:
            Activity Name | Productivity Score (0-100) | Brief Reason
            Example:
            Coding | 95 | Working on python script
            Social Media | 20 | Scrolling Instagram
            """
            
            response = model.generate_content([prompt, img])
            text = response.text.strip()
            dprint(f"AI Response: {text}")
            
            # Simple String Parsing
            parts = text.split('|')
            if len(parts) >= 3:
                new_activity = parts[0].strip()
                productivity = int(parts[1].strip())
                reason = parts[2].strip()
            else:
                new_activity = "Unknown"
                productivity = 50
                reason = "AI could not parse screen"

            # Normalize data for DB
            data = {
                "activity": new_activity,
                "productivity": productivity,
                "score": productivity, # Backwards compatibility
                "reason": reason,
                "alert_text": reason if productivity < 40 else ""
            }

            dprint(f"Parsed: {new_activity} | Score: {productivity}")

            # --- SMART ALERT LOGIC ---
            if productivity < LOW_SCORE_THRESHOLD:
                 show_alert(f"⚠️ LOW PRODUCTIVITY\n\n{new_activity}\n{reason}", color="#ffcccc")
            
            # --- OVERTIME LOGIC ---
            if new_activity.lower() == current_activity.lower():
                duration = (datetime.now() - activity_start_time).total_seconds() / 60
                if duration > OVERTIME_THRESHOLD_MINUTES and productivity < 50:
                     show_alert(f"⏱️ TIME ALERT\n\nYou've been {new_activity} for {int(duration)} mins.", color="#fff4cc")
                     activity_start_time = datetime.now()
            else:
                current_activity = new_activity
                activity_start_time = datetime.now()

            # --- LOG TO DB ---
            log_to_db(data)
            dprint(f"✅ Logged to DB.")

    except Exception as e:
        dprint(f"❌ Analysis failed: {e}")
        if "quota" in str(e).lower():
            dprint("!!! API QUOTA EXCEEDED !!!")
    finally:
        # Small delay to ensure file handle is released by OS
        time.sleep(0.5) 
        if os.path.exists(image_path):
            try:
                os.remove(image_path)
            except OSError as e:
                print(f"Warning: Could not remove temp file: {e}")

def main():
    dprint("--- Digital Digital Monitor Started ---")
    dprint(f"DATABASE PATH: {DB_PATH}")
    dprint(f"Press Ctrl+C to stop. Checking every {CHECK_INTERVAL_SECONDS} seconds.")
    
    while True:
        analyze_screen()
        time.sleep(CHECK_INTERVAL_SECONDS)

if __name__ == "__main__":
    main()
