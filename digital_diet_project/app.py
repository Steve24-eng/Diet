from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from model import reg_model, clf
from database import db, Prediction, User, LiveActivity
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-123'
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'instance', 'digital_diet.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize DB with App
db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(id):
    return User.query.get(int(id))

# Create tables if they don't exist
with app.app_context():
    db.create_all()

@app.route("/", methods=["GET", "POST"])
@login_required
def index():
    prediction = None
    risk_label = None
    risk_class = None
    level = None
    level_class = None
    recommendations = []
    user_data = {}
    ideal_data = {}
    
    if request.method == "POST":
        try:
            values = [
                float(request.form["screen"]),
                float(request.form["social"]),
                float(request.form["gaming"]),
                float(request.form["sleep"]),
                float(request.form["sleep_quality"]),
                float(request.form["activity"]),
                float(request.form["caffeine"]),
                float(request.form["mindfulness"])
            ]
            prediction = round(reg_model.predict([values])[0], 2)
            
            # Predict Risk Level (Classification)
            risk_class = int(clf.predict([values])[0])  # 0 or 1
            risk_label = "High Risk" if risk_class == 1 else "Low Risk"
            
            # 1. Gamification Levels
            level = "Digital Novice 🌑"
            level_class = "level-novice"
            if prediction > 75:
                level = "Zen Master 🌕"
                level_class = "level-master"
            elif prediction > 40:
                level = "Mindful Apprentice 🌗"
                level_class = "level-apprentice"
            
            # 2. Smart Action Plan
            if values[3] < 7: # Sleep
                recommendations.append("Sleep is low: Set a 'No Screen' rule 1 hour before bed.")
            if values[0] > 6: # Screen Time
                recommendations.append("High Screen Time: Use 'Grayscale Mode' on your phone tomorrow.")
            if values[1] > 3: # Social Media
                recommendations.append("Heavy Social Usage: Limit scrolling to 20 min sessions.")
            if values[5] < 30: # Activity
                recommendations.append("Low Activity: Take a 10-minute walk after this session.")
            if not recommendations:
                recommendations.append("Great job! Keep maintaining your healthy balance.")
                
            # Prepare data for visualization
            user_data = {
                "screen": values[0],
                "social": values[1],
                "gaming": values[2],
                "sleep": values[3],
                "activity": values[5],
                "mindfulness": values[7]
            }
            
            # Healthy Benchmarks
            ideal_data = {
                "screen": 4.0, "social": 2.0, "gaming": 1.0, 
                "sleep": 8.0, "activity": 60, "mindfulness": 20
            }
            
            # Save to Database
            new_entry = Prediction(
                screen_time=values[0],
                social_media=values[1],
                gaming=values[2],
                sleep=values[3],
                sleep_quality=values[4],
                activity=values[5],
                caffeine=values[6],
                mindfulness=values[7],
                score=prediction,
                user_id=current_user.id
            )
            db.session.add(new_entry)
            db.session.commit()
            
        except Exception as e:
            flash(f"Error: {str(e)}")
    
    # Live Activity Data
    live_activity = LiveActivity.query.order_by(LiveActivity.timestamp.desc()).first()
    
    # Analytics: Aggregate time spent per activity (approx based on log count)
    # Assuming 1 log per 10 seconds (default interval)
    # Fetch all logs from today (simplified: last 1000 entries to avoid slow query)
    recent_logs = LiveActivity.query.order_by(LiveActivity.timestamp.desc()).limit(1000).all()
    
    activity_counts = {}
    for log in recent_logs:
        name = log.activity_name
        # Simple normalization
        if "Coding" in name or "VS Code" in name: name = "Coding"
        elif "Game" in name or "Playing" in name: name = "Gaming"
        elif "Browser" in name or "Chrome" in name: name = "Browsing"
        
        activity_counts[name] = activity_counts.get(name, 0) + 1
        
    # Prepare Pie Chart Data
    pie_labels = list(activity_counts.keys())
    pie_data = list(activity_counts.values())

    # Fetch recent history for current user
    history = Prediction.query.filter_by(user_id=current_user.id).order_by(Prediction.date.desc()).limit(10).all()
    
    # Prepare data for Line Chart
    chart_dates = [entry.date.strftime('%Y-%m-%d') for entry in history][::-1]
    chart_scores = [entry.score for entry in history][::-1]

    # --- AUTOMATED LIVE PREDICTION ---
    live_prediction_val = None
    live_risk_label = None
    live_level = None
    
    # Get last manual entry for baseline (sleep, activity, etc.)
    last_manual = Prediction.query.filter_by(user_id=current_user.id).order_by(Prediction.date.desc()).first()
    
    if recent_logs:
        # Default baseline if no manual history
        b_sleep, b_quality, b_activity, b_caffeine, b_mindfulness = 8.0, 7.0, 30.0, 100.0, 10.0
        if last_manual:
            b_sleep, b_quality, b_activity, b_caffeine = last_manual.sleep, last_manual.sleep_quality, last_manual.activity, last_manual.caffeine
            b_mindfulness = last_manual.mindfulness

        # Calculate screen time totals from logs (1 log = 10s = 0.00277 hours)
        log_weight = 10 / 3600 # Convert 10s to hours
        live_screen = len(recent_logs) * log_weight
        
        # Count social/gaming logs
        social_count = sum(1 for l in recent_logs if "Social" in l.activity_name or "Browsing" in l.activity_name)
        game_count = sum(1 for l in recent_logs if "Gaming" in l.activity_name)
        
        live_social = social_count * log_weight
        live_gaming = game_count * log_weight
        
        # Construct prediction values
        live_values = [
            live_screen, live_social, live_gaming,
            b_sleep, b_quality, b_activity, b_caffeine, b_mindfulness
        ]
        
        live_prediction_val = round(reg_model.predict([live_values])[0], 2)
        live_risk_class = int(clf.predict([live_values])[0])
        live_risk_label = "High Risk" if live_risk_class == 1 else "Low Risk"
        
        if live_prediction_val > 75: live_level = "Zen Master 🌕"
        elif live_prediction_val > 40: live_level = "Apprentice 🌗"
        else: live_level = "Novice 🌑"

    return render_template("index.html", 
        prediction=prediction, risk_label=risk_label, risk_class=risk_class,
        level=level, level_class=level_class, recommendations=recommendations,
        user_data=user_data, ideal_data=ideal_data, history=history,
        chart_dates=chart_dates, chart_scores=chart_scores, username=current_user.username,
        live_activity=live_activity,
        pie_labels=pie_labels, pie_data=pie_data,
        live_prediction_val=live_prediction_val, live_risk_label=live_risk_label, live_level=live_level
    )

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        if user:
            flash('Username already exists.')
        else:
            new_user = User(username=username, password=generate_password_hash(password, method='scrypt'))
            db.session.add(new_user)
            db.session.commit()
            login_user(new_user)
            return redirect(url_for('index'))
            
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password.')
            
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# --- AI Coach Integration ---
import google.generativeai as genai

# Configure Gemini
# CRITICAL: Replace 'YOUR_API_KEY' with your actual key or set GOOGLE_API_KEY env var
GOOGLE_API_KEY = 'AIzaSyCfq3DrawQwFQKmIhEFY3JwPzSjGpDkvAY'
try:
    genai.configure(api_key=GOOGLE_API_KEY)
    model = genai.GenerativeModel('gemini-flash-latest')
except Exception as e:
    print(f"GenAI Config Error: {e}")
    model = None

@app.route('/chat', methods=['POST'])
@login_required
def chat():
    if not model:
        return {"response": "⚠️ AI Coach is not configured. Please set your Google API Key in app.py."}
    
    data = request.json
    user_message = data.get('message', '')
    
    # context builder
    context = "You are a Digital Wellness Coach. Be empathetic, encouraging, and brief."
    
    # Try to get latest stats
    recent_stat = Prediction.query.filter_by(user_id=current_user.id).order_by(Prediction.date.desc()).first()
    if recent_stat:
        context += f"\nUser Stats: Screen Time: {recent_stat.screen_time}h, Sleep: {recent_stat.sleep}h."
        if recent_stat.screen_time > 6:
            context += " (Screen time is high)"
    
    prompt = f"{context}\nUser: {user_message}\nCoach:"
    
    try:
        response = model.generate_content(prompt)
        return {"response": response.text}
    except Exception as e:
        return {"response": f"Error contacting AI: {str(e)}"}

@app.route('/api/latest-activity')
@login_required
def latest_activity():
    today_logs = LiveActivity.query.order_by(LiveActivity.timestamp.desc()).limit(100).all()
    latest = today_logs[0] if today_logs else None
    
    # --- Calculate Prediction Logic ---
    live_prediction_val = None
    live_risk_label = None
    live_level = None
    duration = 0

    last_manual = Prediction.query.filter_by(user_id=current_user.id).order_by(Prediction.date.desc()).first()
    
    if today_logs:
        # Default baseline
        b_sleep, b_quality, b_activity, b_caffeine, b_mindfulness = 8.0, 7.0, 30.0, 100.0, 10.0
        if last_manual:
            b_sleep, b_quality, b_activity, b_caffeine, b_mindfulness = last_manual.sleep, last_manual.sleep_quality, last_manual.activity, last_manual.caffeine, last_manual.mindfulness

        log_weight = 10 / 3600
        live_screen = len(today_logs) * log_weight
        social_count = sum(1 for l in today_logs if "Social" in l.activity_name or "Browsing" in l.activity_name)
        game_count = sum(1 for l in today_logs if "Gaming" in l.activity_name)
        
        live_values = [
            live_screen, social_count * log_weight, game_count * log_weight,
            b_sleep, b_quality, b_activity, b_caffeine, b_mindfulness
        ]
        
        live_prediction_val = round(reg_model.predict([live_values])[0], 2)
        live_risk_class = int(clf.predict([live_values])[0])
        live_risk_label = "High Risk" if live_risk_class == 1 else "Low Risk"
        live_level = "Zen Master 🌕" if live_prediction_val > 75 else ("Apprentice 🌗" if live_prediction_val > 40 else "Novice 🌑")

        # Duration
        current_name = latest.activity_name
        startTime = latest.timestamp
        for log in today_logs:
            if log.activity_name == current_name: startTime = log.timestamp
            else: break
        duration = int((datetime.utcnow() - startTime).total_seconds() / 60)

    if latest:
        return {
            "activity": latest.activity_name,
            "score": latest.score,
            "reason": latest.reason,
            "timestamp": latest.timestamp.strftime('%H:%M:%S'),
            "duration": duration,
            "live_prediction": live_prediction_val,
            "live_risk": live_risk_label,
            "live_level": live_level,
            "total_screen": round(len(today_logs) * (10/3600), 2)
        }
    return {}

if __name__ == "__main__":
    print("Starting Flask server...")
    print("Visit: http://127.0.0.1:5000")
    app.run(debug=True, host="127.0.0.1", port=5000)
