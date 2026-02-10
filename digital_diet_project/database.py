from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    predictions = db.relationship('Prediction', backref='author', lazy=True)

class Prediction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    screen_time = db.Column(db.Float, nullable=False)
    social_media = db.Column(db.Float, nullable=False)
    gaming = db.Column(db.Float, nullable=False)
    sleep = db.Column(db.Float, nullable=False)
    sleep_quality = db.Column(db.Float, nullable=False)
    activity = db.Column(db.Float, nullable=False)
    caffeine = db.Column(db.Float, nullable=False)
    mindfulness = db.Column(db.Float, nullable=False)
    score = db.Column(db.Float, nullable=False)

class LiveActivity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    activity_name = db.Column(db.String(150), nullable=False)
    score = db.Column(db.Integer, nullable=True)
    reason = db.Column(db.String(255), nullable=True)
