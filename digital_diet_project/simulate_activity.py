
import sqlite3
import time
import random
import os
import tkinter as tk
from tkinter import Label
import threading
from datetime import datetime

# Database Path (Same as app.py and monitor.py)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')
DB_PATH = os.path.join(INSTANCE_DIR, 'digital_diet.db')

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

def log_fake_activity(activity, score, reason):
    """Logs fake activity with the NEW rich schema."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Ensure Schema matches monitor.py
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
        
        # Calculate derived metrics for simulation
        productivity = score
        # distraction = 100 - score # simplified
        
        # Simplified Log
        cursor.execute("""
            INSERT INTO live_activity 
            (timestamp, activity_name, productivity, score, reason) 
            VALUES (?, ?, ?, ?, ?)
        """, (datetime.now(), activity, productivity, score, reason))
        
        conn.commit()
        conn.close()
        print(f"Logged: {activity} | Score: {score}")
        
    except Exception as e:
        print(f"DB Log Error: {e}")

def main():
    print("--- Digital Digital SIMULATION MODE Started ---")
    print(f"DATABASE PATH: {DB_PATH}")
    print("Press Ctrl+C to stop. Simulating activity every 5 seconds...")
    print("ALERTS ENABLED: Smart Alerts (Duration & Multi-Tasking)")
    
    activities = [
        ("Coding", 95, "Productive work in VS Code"),
        ("Social Media", 20, "Scrolling Instagram"),
        ("Gaming", 10, "Playing Valorant"),
        ("Reading", 80, "Reading Documentation"),
        ("Watching YouTube", 40, "Watching Entertainment Video")
    ]

    # State Tracking
    current_activity = None
    start_time = time.time()
    last_was_distraction = False

    while True:
        # Pick a random activity
        activity, base_score, reason = random.choice(activities)
        
        # Add some randomness to score
        score = max(0, min(100, base_score + random.randint(-5, 5)))
        is_distraction = score < 40
        
        log_fake_activity(activity, score, reason)

        # --- SMART ALERT LOGIC ---
        now = time.time()
        
        if activity != current_activity:
            # Activity Changed
            if is_distraction and last_was_distraction:
                # Switched from one distraction to another!
                duration = int(now - start_time)
                show_alert(f"⚠️ MULTI-DISTRACTION DETECTED!\n\nSwitched from {current_activity} to {activity}.\nTotal wasted time: {duration}s", color="#ffbbb")
            
            # Reset Timer
            current_activity = activity
            start_time = now
            last_was_distraction = is_distraction
        else:
            # Same activity continuing
            duration = int(now - start_time)
            
            # Alert every 10 seconds if it's a distraction (Simulation Speed)
            if is_distraction and duration > 0 and duration % 10 == 0:
                show_alert(f"⏳ TIME ALERT\n\nYou've been '{activity}' for {duration} seconds.\nReason: {reason}", color="#fff4cc")

        time.sleep(5)

if __name__ == "__main__":
    if not os.path.exists(INSTANCE_DIR):
        os.makedirs(INSTANCE_DIR)
    main()
