
import os
import sqlite3
from app import app, db
from database import LiveActivity

def verify():
    print("--- Database Verification ---")
    
    # 1. Check App DB Path
    with app.app_context():
        # Force SQLAlchemy to tell us the file path
        db_file = db.engine.url.database
        print(f"App thinks DB is at: {db_file}")
        
        # 2. Check Monitor Logic
        base_dir = os.path.dirname(os.path.abspath(__file__))
        monitor_db_path = os.path.join(base_dir, 'instance', 'digital_diet.db')
        print(f"Monitor target: {monitor_db_path}")
        
        if os.path.exists(monitor_db_path):
            print("✅ Monitor DB file exists.")
        else:
            print("❌ Monitor DB file NOT found at expected path.")

        # 3. Write via SQLite (Monitor Method)
        print("Writing test log via sqlite3...")
        try:
            conn = sqlite3.connect(monitor_db_path)
            c = conn.cursor()
            c.execute("INSERT INTO live_activity (timestamp, activity_name, score, reason) VALUES (datetime('now'), 'TEST_ENTRY', 99, 'Verification')")
            conn.commit()
            conn.close()
            print("✅ Write successful.")
        except Exception as e:
            print(f"❌ Write failed: {e}")
            
        # 4. Read via App (Flask Method)
        print("Reading via Flask-SQLAlchemy...")
        latest = LiveActivity.query.filter_by(activity_name='TEST_ENTRY').first()
        if latest:
             print(f"✅ Read successful! ID: {latest.id}, Score: {latest.score}")
             # Cleanup
             db.session.delete(latest)
             db.session.commit()
        else:
             print("❌ Read failed. App did not see the entry.")

if __name__ == "__main__":
    verify()
