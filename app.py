# app.py - Complete App with Real Email (Gmail SMTP)

from flask import Flask, request, jsonify, render_template, session
from flask_mail import Mail, Message
import joblib
import numpy as np
import warnings
from database import *
import io
from datetime import datetime

warnings.filterwarnings('ignore')

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-change-it-12345'

# ============ EMAIL CONFIGURATION (Gmail - Real Email) ============
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_USERNAME'] = 'pratikshamahagave@gmail.com'  
app.config['MAIL_PASSWORD'] = 'gwnp rkeo xgqw vrzm' 
app.config['MAIL_DEFAULT_SENDER'] = 'pratikshamahagave@gmail.com'

mail = Mail(app)

# Load model and scaler
model = joblib.load('salary_model.pkl')
scaler = joblib.load('scaler.pkl')

# Create database
create_database()

# Education mapping
EDU_MAP = {1: '10th', 2: '12th', 3: 'Graduate', 4: 'Post Graduate'}
ENGLISH_MAP = {1: 'Basic', 2: 'Good', 3: 'Fluent'}

# ============ LOGIN REQUIRED DECORATOR ============
def login_required(f):
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': 'Please login first'}), 401
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

# ============ PAGE ROUTES ============
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/register')
def register_page():
    return render_template('register.html')

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

@app.route('/history')
@login_required
def history_page():
    return render_template('history.html')

@app.route('/stats')
@login_required
def stats_page():
    return render_template('stats.html')

# ============ AUTH API ============
@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.json
    result = create_user(data['username'], data['email'], data['password'])
    return jsonify(result)

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json
    result = verify_user(data['username'], data['password'])
    if result['success']:
        session['user_id'] = result['user_id']
        session['username'] = result['username']
        session['email'] = result['email']
    return jsonify(result)

@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({'success': True})

@app.route('/api/check-auth', methods=['GET'])
def check_auth():
    if 'user_id' in session:
        return jsonify({'authenticated': True, 'username': session['username']})
    return jsonify({'authenticated': False})

# ============ PREDICTION API ============
@app.route('/api/predict', methods=['POST'])
@login_required
def predict():
    try:
        data = request.json
        
        features = np.array([[
            float(data['experience']),
            int(data['education']),
            float(data['skills_score']),
            float(data['interview_score']),
            int(data['previous_companies']),
            int(data['certifications']),
            int(data['english_level']),
            int(data['age'])
        ]])
        
        features_scaled = scaler.transform(features)
        prediction = model.predict(features_scaled)[0]
        
        # Save to database with user_id
        prediction_data = {
            'experience': data['experience'],
            'education': data['education'],
            'skills_score': data['skills_score'],
            'interview_score': data['interview_score'],
            'previous_companies': data['previous_companies'],
            'certifications': data['certifications'],
            'english_level': data['english_level'],
            'age': data['age'],
            'predicted_salary': float(prediction),
            'user_ip': request.remote_addr
        }
        pred_id = save_prediction(prediction_data, session.get('user_id'))
        
        return jsonify({
            'success': True,
            'predicted_salary': float(prediction),
            'formatted_salary': f"₹{prediction:,.2f}",
            'prediction_id': pred_id
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# ============ HISTORY API ============
@app.route('/api/history', methods=['GET'])
@login_required
def get_history():
    predictions = get_user_predictions(session['user_id'], 100)
    stats = get_statistics(session['user_id'])
    
    for p in predictions:
        p['education_name'] = EDU_MAP.get(p['education'], 'Unknown')
        p['prediction_date'] = str(p['prediction_date'])
    
    return jsonify({
        'success': True,
        'predictions': predictions,
        'stats': stats
    })

# ============ STATS API ============
@app.route('/api/stats', methods=['GET'])
@login_required
def get_stats():
    stats = get_statistics(session['user_id'])
    predictions = get_user_predictions(session['user_id'], 1000)
    
    # Education wise stats
    edu_stats = {}
    for p in predictions:
        edu = p['education']
        if edu not in edu_stats:
            edu_stats[edu] = {'total': 0, 'sum': 0}
        edu_stats[edu]['total'] += 1
        edu_stats[edu]['sum'] += p['predicted_salary']
    
    edu_list = []
    for edu, stat in edu_stats.items():
        edu_list.append({
            'education': edu,
            'education_name': EDU_MAP.get(edu, 'Unknown'),
            'avg_salary': stat['sum'] / stat['total'] if stat['total'] > 0 else 0,
            'count': stat['total']
        })
    
    # Experience wise data for chart
    exp_data = []
    for p in predictions[:20]:
        exp_data.append({
            'experience': p['experience'],
            'salary': p['predicted_salary']
        })
    
    return jsonify({
        'success': True,
        'stats': stats,
        'education_stats': edu_list,
        'chart_data': exp_data
    })

# ============ PDF GENERATION (reportlab) ============
@app.route('/api/download-pdf', methods=['POST'])
@login_required
def download_pdf():
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        
        data = request.json
        
        # Create PDF in memory
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=letter)
        
        # Title
        c.setFont("Helvetica-Bold", 24)
        c.drawString(50, 750, "Salary Prediction Report")
        
        c.setFont("Helvetica", 12)
        c.drawString(50, 720, f"Generated for: {session['username']}")
        c.drawString(50, 700, f"Email: {session['email']}")
        c.drawString(50, 680, f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        c.line(50, 660, 550, 660)
        
        # Input Details
        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, 630, "Input Details")
        
        c.setFont("Helvetica", 12)
        y = 600
        details = [
            f"Experience: {data['experience']} years",
            f"Education: {EDU_MAP.get(data['education'], 'Unknown')}",
            f"Skills Score: {data['skills_score']}/10",
            f"Interview Score: {data['interview_score']}/10",
            f"Previous Companies: {data['previous_companies']}",
            f"Certifications: {data['certifications']}",
            f"English Level: {ENGLISH_MAP.get(data['english_level'], 'Good')}",
            f"Age: {data['age']} years"
        ]
        
        for detail in details:
            c.drawString(50, y, detail)
            y -= 20
        
        # Result
        c.line(50, y-10, 550, y-10)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, y-30, "Predicted Salary")
        c.setFont("Helvetica-Bold", 20)
        c.setFillColorRGB(0.2, 0.6, 0.2)
        c.drawString(50, y-55, f"₹{data['predicted_salary']:,.2f}")
        
        # Footer
        c.setFont("Helvetica", 10)
        c.setFillColorRGB(0.5, 0.5, 0.5)
        c.drawString(50, 50, "Generated by AI Salary Predictor")
        c.drawString(400, 50, f"Report ID: {datetime.now().strftime('%Y%m%d%H%M%S')}")
        
        c.save()
        buffer.seek(0)
        
        return buffer.getvalue(), 200, {
            'Content-Type': 'application/pdf',
            'Content-Disposition': f'attachment; filename=salary_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
        }
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ============ REAL EMAIL (Gmail) ============
@app.route('/api/send-email', methods=['POST'])
@login_required
def send_email_report():
    try:
        data = request.json
        
        edu_map = {1: '10th', 2: '12th', 3: 'Graduate', 4: 'Post Graduate'}
        english_map = {1: 'Basic', 2: 'Good', 3: 'Fluent'}
        
        # HTML Email Content
        html_content = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                           color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; }}
                .salary {{ font-size: 28px; color: #28a745; font-weight: bold; }}
                .details {{ background: #f5f5f5; padding: 15px; border-radius: 10px; }}
                .footer {{ background: #f4f4f4; padding: 10px; text-align: center; font-size: 12px; color: #666; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h2> Salary Predictor AI</h2>
                </div>
                <div class="content">
                    <h3>Hello {session['username']}!</h3>
                    <p>Thank you for using Salary Predictor. Here is your AI-generated salary prediction report.</p>
                    
                    <div class="details">
                        <h4>📊 Your Input Details:</h4>
                        <ul style="list-style-type: none; padding-left: 0;">
                            <li> <strong>Experience:</strong> {data['experience']} years</li>
                            <li> <strong>Education:</strong> {edu_map.get(data['education'], 'Unknown')}</li>
                            <li> <strong>Skills Score:</strong> {data['skills_score']}/10</li>
                            <li> <strong>Interview Score:</strong> {data['interview_score']}/10</li>
                            <li> <strong>Previous Companies:</strong> {data['previous_companies']}</li>
                            <li> <strong>Certifications:</strong> {data['certifications']}</li>
                            <li> <strong>English Level:</strong> {english_map.get(data['english_level'], 'Good')}</li>
                            <li> <strong>Age:</strong> {data['age']} years</li>
                        </ul>
                        
                        <h4> Predicted Salary:</h4>
                        <p class="salary">₹{data['predicted_salary']:,.2f}</p>
                        
                        <p style="font-size: 14px; color: #666;">This prediction is based on market data and AI algorithms using Random Forest model.</p>
                    </div>
                </div>
                <div class="footer">
                    <p>This is an automated email from Salary Predictor. Please do not reply.</p>
                    <p>Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        # Plain Text Backup
        text_body = f"""
Hello {session['username']},

Your Salary Prediction Report:

📅 Experience: {data['experience']} years
🎓 Education: {edu_map.get(data['education'], 'Unknown')}
💪 Skills Score: {data['skills_score']}/10
🎯 Interview Score: {data['interview_score']}/10
🏢 Previous Companies: {data['previous_companies']}
📜 Certifications: {data['certifications']}
🌐 English Level: {english_map.get(data['english_level'], 'Good')}
🎂 Age: {data['age']} years

💰 Predicted Salary: ₹{data['predicted_salary']:,.2f}

---
This is an automated email from AI Salary Predictor.
        """
        
        # Create message
        msg = Message(
            subject="Your Salary Prediction Report",
            recipients=[session['email']],
            html=html_content,
            body=text_body
        )
        
        # Send email
        mail.send(msg)
        
        return jsonify({
            'success': True,
            'message': '✅ Email sent successfully! Please check your inbox (or spam folder).'
        })
        
    except Exception as e:
        print(f"Email Error: {e}")
        return jsonify({
            'success': False,
            'error': f'Failed to send email: {str(e)}'
        }), 500

# ============ DELETE PREDICTION ============
@app.route('/api/delete/<int:pred_id>', methods=['DELETE'])
@login_required
def delete_pred(pred_id):
    try:
        delete_prediction(pred_id, session['user_id'])
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    print("\n" + "="*60)
    print(" SALARY PREDICTOR - COMPLETE EDITION (Real Email)")
    print("="*60)
    print("📊 Features:")
    print("   ✅ User Login/Register")
    print("   ✅ ML Predictions (8 features)")
    print("   ✅ Chart/Graph (Chart.js)")
    print("   ✅ PDF Report Download")
    print("   ✅ Real Email (Gmail SMTP)")
    print("   ✅ History with Delete")
    print("   ✅ Statistics Dashboard")
    print("="*60)
    print("🌐 Open: http://127.0.0.1:5000")
    print("="*60 + "\n")
    app.run(debug=True, port=5000)