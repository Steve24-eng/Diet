
import os
import sqlite3
import importlib.util
import sys

def load_app_module():
    # Load app.py directly from file to avoid 'app' package conflict
    file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app.py')
    spec = importlib.util.spec_from_file_location("app_module", file_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["app_module"] = module
    spec.loader.exec_module(module)
    return module

def verify():
    print("--- Database Verification V2 ---")
    
    app_mod = load_app_module()
    app = app_mod.app
    db = app_mod.db
    LiveActivity = app_mod.LiveActivity

    # 1. Check App DB Path
    with app.app_context():
        db_file = db.engine.url.database
        print(f"App thinks DB is at: {db_file}")
        
        # 2. Check Monitor Logic
        base_dir = os.path.dirname(os.path.abspath(__file__))
        monitor_db_path = os.path.join(base_dir, 'instance', 'digital_diet.db')
        print(f"Monitor target: {monitor_db_path}")
        
        # 3. Write via SQLite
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
            
        # 4. Read via App
        print("Reading via Flask-SQLAlchemy...")
        latest = LiveActivity.query.filter_by(activity_name='TEST_ENTRY').first()
        if latest:
             print(f"✅ Read successful! ID: {latest.id}, Score: {latest.score}")
             db.session.delete(latest)
             db.session.commit()
        else:
             print("❌ Read failed. App did not see the entry.")

if __name__ == "__main__":
    verify()
