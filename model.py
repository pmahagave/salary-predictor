# model.py - ML Model with Multiple Features

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
import joblib
import warnings
warnings.filterwarnings('ignore')

print("="*60)
print("🤖 SALARY PREDICTOR - MULTIPLE FEATURES ML MODEL")
print("="*60)

# Generate sample data with multiple features
np.random.seed(42)
n_samples = 1000

data = {
    'experience': np.random.randint(0, 25, n_samples),      # Years of experience
    'education': np.random.choice([1,2,3,4], n_samples),    # 1=10th,2=12th,3=Graduate,4=PG
    'skills_score': np.random.uniform(1, 10, n_samples),    # Skills score 1-10
    'interview_score': np.random.uniform(1, 10, n_samples), # Interview score 1-10
    'previous_companies': np.random.randint(0, 5, n_samples), # Number of previous companies
    'certifications': np.random.randint(0, 8, n_samples),   # Number of certifications
    'english_level': np.random.choice([1,2,3], n_samples),  # 1=Basic,2=Good,3=Fluent
    'age': np.random.randint(21, 60, n_samples),           # Age in years
}

df = pd.DataFrame(data)

# Calculate salary based on all features
df['salary'] = (
    df['experience'] * 25000 +           # ₹25,000 per year of experience
    df['education'] * 18000 +            # Based on education level
    df['skills_score'] * 7000 +          # Based on skills score
    df['interview_score'] * 5000 +       # Based on interview performance
    df['previous_companies'] * 12000 +   # Based on previous companies
    df['certifications'] * 4000 +        # Based on certifications
    df['english_level'] * 8000 +         # Based on English proficiency
    df['age'] * 500                      # Based on age
)

# Keep salary in realistic range
df['salary'] = df['salary'].clip(20000, 450000)

print("\n📊 Data Shape:", df.shape)
print("\n📈 Features:")
print("   1. experience - Years of work experience")
print("   2. education - Education level")
print("   3. skills_score - Skills rating (1-10)")
print("   4. interview_score - Interview performance (1-10)")
print("   5. previous_companies - Number of previous companies")
print("   6. certifications - Number of certifications")
print("   7. english_level - English proficiency level")
print("   8. age - Age in years")

# Features and Target
feature_cols = ['experience', 'education', 'skills_score', 'interview_score', 
                'previous_companies', 'certifications', 'english_level', 'age']
X = df[feature_cols]
y = df['salary']

# Scale features
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# Train model
model = RandomForestRegressor(n_estimators=100, random_state=42)
model.fit(X_scaled, y)

# Save model and scaler
joblib.dump(model, 'salary_model.pkl')
joblib.dump(scaler, 'scaler.pkl')
joblib.dump(feature_cols, 'feature_columns.pkl')

print("\n✅ Model saved: salary_model.pkl")
print("✅ Scaler saved: scaler.pkl")
print("✅ Feature columns saved: feature_columns.pkl")

# Model accuracy
score = model.score(X_scaled, y)
print(f"\n📊 Model Accuracy (R² Score): {score:.2%}")

# Feature importance
print("\n🔍 Feature Importance (Most to Least Important):")
importance = dict(zip(feature_cols, model.feature_importances_))
for feat, imp in sorted(importance.items(), key=lambda x: x[1], reverse=True):
    print(f"   📌 {feat}: {imp:.2%}")

print("\n" + "="*60)
print("🎉 Model Ready! Run: python app.py")