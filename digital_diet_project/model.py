import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.ensemble import GradientBoostingRegressor, GradientBoostingClassifier
from sklearn.metrics import mean_squared_error, r2_score, accuracy_score, classification_report

# Global models (Flask will import these)
reg_model = None
clf = None

def load_and_preprocess_data():
    """Load and preprocess data - called only during training"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(base_dir, "digital_diet_mental_health.csv")
    df = pd.read_csv(file_path)
    
    # Handle missing values
    for col in df.select_dtypes(include=np.number).columns:
        df[col].fillna(df[col].median(), inplace=True)
    
    for col in df.select_dtypes(include="object").columns:
        df[col].fillna(df[col].mode()[0], inplace=True)
    
    # Feature engineering
    df["total_distraction_hours"] = (
        df["social_media_hours"] + df["entertainment_hours"] + df["gaming_hours"]
    )
    df["health_index"] = (
        df["sleep_quality"] + df["physical_activity_hours_per_week"] + df["eats_healthy"]
    )
    
    return df

def encode_categorical(df):
    """Encode categorical columns"""
    encoder = LabelEncoder()
    categorical_cols = ["gender", "location_type", "uses_wellness_apps", "eats_healthy"]
    
    for col in categorical_cols:
        if col in df.columns:
            df[col] = encoder.fit_transform(df[col].astype(str))
    
    return df

def train_models():
    """Train both models and assign to global variables"""
    global reg_model, clf
    
    df = load_and_preprocess_data()
    df = encode_categorical(df)
    
    features = [
        "daily_screen_time_hours", "social_media_hours", "gaming_hours",
        "sleep_duration_hours", "sleep_quality", "physical_activity_hours_per_week",
        "caffeine_intake_mg_per_day", "mindfulness_minutes_per_day"
    ]
    
    # Regression model (Using Gradient Boosting) - "Sequential Correction"
    X = df[features]
    y_reg = df["mental_health_score"]
    X_train, X_test, y_train, y_test = train_test_split(X, y_reg, test_size=0.2, random_state=42)
    
    reg_model = GradientBoostingRegressor(n_estimators=100, learning_rate=0.1, random_state=42)
    reg_model.fit(X_train, y_train)
    
    y_pred_reg = reg_model.predict(X_test)
    print("Gradient Boosting Regression - MSE:", mean_squared_error(y_test, y_pred_reg))
    print("Gradient Boosting Regression - R2 Score:", r2_score(y_test, y_pred_reg))
    
    # Classification model (Using Gradient Boosting)
    df["risk_label"] = np.where(
        (df["mental_health_score"] >= 60) & (df["stress_level"] <= 5), 1, 0
    )
    
    y_clf = df["risk_label"]
    X_train, X_test, y_train, y_test = train_test_split(X, y_clf, test_size=0.2, random_state=42)
    
    clf = GradientBoostingClassifier(n_estimators=100, learning_rate=0.1, random_state=42)
    clf.fit(X_train, y_train)
    
    y_pred_clf = clf.predict(X_test)
    print("Classification - Accuracy:", accuracy_score(y_test, y_pred_clf))
    print(classification_report(y_test, y_pred_clf))

def show_plots():
    """Show visualizations - called only during standalone run"""
    df = load_and_preprocess_data()
    df = encode_categorical(df)
    
    plt.figure(figsize=(12, 5))
    
    plt.subplot(1, 2, 1)
    plt.scatter(df["daily_screen_time_hours"], df["mental_health_score"])
    plt.xlabel("Daily Screen Time (hrs)")
    plt.ylabel("Mental Health Score")
    plt.title("Screen Time vs Mental Health")
    
    plt.subplot(1, 2, 2)
    df.groupby(pd.cut(df["social_media_hours"], [0, 2, 4, 6, 10]))["stress_level"].mean().plot(kind="bar")
    plt.ylabel("Average Stress Level")
    plt.title("Social Media Usage vs Stress")
    
    plt.tight_layout()
    plt.show()

# Train models immediately when module is imported
train_models()

if __name__ == "__main__":
    print("Training models and showing analytics...")
    show_plots()
    # train_models() # Already called above
    print("Training completed. Models ready for Flask import.")
