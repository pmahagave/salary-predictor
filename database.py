# database.py - सोपी आणि टेस्टेड आवृत्ती

import sqlite3
from datetime import datetime
import bcrypt

DB_NAME = 'predictions.db'

def create_database():
    """डेटाबेस तयार करा"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Users Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Predictions Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            experience REAL,
            education INTEGER,
            skills_score REAL,
            interview_score REAL,
            previous_companies INTEGER,
            certifications INTEGER,
            english_level INTEGER,
            age INTEGER,
            predicted_salary REAL,
            prediction_date TIMESTAMP,
            user_ip TEXT
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✅ डेटाबेस तयार झाला")

# ============ USER FUNCTIONS ============

def create_user(username, email, password):
    """नवीन यूजर तयार करा"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    
    try:
        cursor.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)', 
                       (username, email, hashed))
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        return {'success': True, 'user_id': user_id}
    except sqlite3.IntegrityError:
        conn.close()
        return {'success': False, 'error': 'Username or email already exists'}

def verify_user(username, password):
    """यूजर verify करा"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute('SELECT id, username, email, password FROM users WHERE username = ?', (username,))
    user = cursor.fetchone()
    conn.close()
    
    if user and bcrypt.checkpw(password.encode('utf-8'), user[3]):
        return {'success': True, 'user_id': user[0], 'username': user[1], 'email': user[2]}
    return {'success': False, 'error': 'Invalid credentials'}

def get_user_by_id(user_id):
    """यूजर माहिती मिळवा"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT id, username, email FROM users WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    conn.close()
    if user:
        return {'id': user[0], 'username': user[1], 'email': user[2]}
    return None

# ============ PREDICTION FUNCTIONS ============

def save_prediction(data, user_id=None):
    """प्रेडिक्शन सेव्ह करा"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO predictions 
            (user_id, experience, education, skills_score, interview_score, 
             previous_companies, certifications, english_level, age,
             predicted_salary, prediction_date, user_ip)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            user_id,
            data['experience'],
            data['education'],
            data['skills_score'],
            data['interview_score'],
            data['previous_companies'],
            data['certifications'],
            data['english_level'],
            data['age'],
            data['predicted_salary'],
            datetime.now(),
            data.get('user_ip', 'unknown')
        ))
        
        prediction_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return prediction_id
    except Exception as e:
        print(f"Database error: {e}")
        conn.close()
        return None

def get_user_predictions(user_id, limit=50):
    """get users predictions """
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM predictions WHERE user_id = ? ORDER BY prediction_date DESC LIMIT ?
    ''', (user_id, limit))
    
    rows = cursor.fetchall()
    conn.close()
    
    # Column names add
    conn2 = sqlite3.connect(DB_NAME)
    cursor2 = conn2.cursor()
    cursor2.execute('PRAGMA table_info(predictions)')
    columns = [col[1] for col in cursor2.fetchall()]
    conn2.close()
    
    result = []
    for row in rows:
        result.append(dict(zip(columns, row)))
    
    return result

def get_statistics(user_id=None):
    """आकडेवारी मिळवा"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    if user_id:
        cursor.execute('SELECT COUNT(*) FROM predictions WHERE user_id = ?', (user_id,))
        total = cursor.fetchone()[0]
        cursor.execute('SELECT AVG(predicted_salary) FROM predictions WHERE user_id = ?', (user_id,))
        avg_salary = cursor.fetchone()[0] or 0
        cursor.execute('SELECT AVG(experience) FROM predictions WHERE user_id = ?', (user_id,))
        avg_exp = cursor.fetchone()[0] or 0
    else:
        cursor.execute('SELECT COUNT(*) FROM predictions')
        total = cursor.fetchone()[0]
        cursor.execute('SELECT AVG(predicted_salary) FROM predictions')
        avg_salary = cursor.fetchone()[0] or 0
        cursor.execute('SELECT AVG(experience) FROM predictions')
        avg_exp = cursor.fetchone()[0] or 0
    
    conn.close()
    
    return {
        'total_predictions': total,
        'average_salary': avg_salary,
        'average_experience': avg_exp
    }

def delete_prediction(prediction_id, user_id=None):
    """Prediction delete करा"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    if user_id:
        cursor.execute('DELETE FROM predictions WHERE id = ? AND user_id = ?', (prediction_id, user_id))
    else:
        cursor.execute('DELETE FROM predictions WHERE id = ?', (prediction_id,))
    
    conn.commit()
    conn.close()

# create databases
if __name__ == '__main__':
    create_database()
    print("✅ डेटाबेस तयार झाला!")
    print("📊 आता python app.py रन करा")