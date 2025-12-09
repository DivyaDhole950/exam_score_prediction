import flask
from flask import Flask, render_template, request, session, redirect, url_for, flash
import pandas as pd
import numpy as np
import pickle
import sqlite3
import smtplib
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import datetime
import os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'rxdz mbpg kcyz nlfu' # Change this in production

# --- Database Setup ---
DB_NAME = "student_predictions.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            gender TEXT,
            study_hours REAL,
            attendance REAL,
            past_scores REAL,
            parental_edu TEXT,
            internet TEXT,
            extra_activities TEXT,
            pass_fail_status TEXT,
            predicted_score REAL,
            user_email TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            mobile_number TEXT
        )
    ''')
    
    # Simple migration: Try adding the column if it doesn't exist
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN mobile_number TEXT")
    except sqlite3.OperationalError:
        pass # Column likely already exists
        
    conn.commit()
    conn.close()

# Initialize DB on start
init_db()

# --- Load Artifacts ---
model = None
scaler = None
encoder = None

def load_artifacts():
    global model, scaler, encoder
    try:
        with open('model.pkl', 'rb') as f:
            model = pickle.load(f)
        with open('scaler.pkl', 'rb') as f:
            scaler = pickle.load(f)
        with open('encoder.pkl', 'rb') as f:
            encoder = pickle.load(f)
        print("Artifacts loaded successfully.")
    except Exception as e:
        print(f"Error loading artifacts: {e}")

load_artifacts()

# --- Helper Dictionaries ---
gender_map = {'Male': 0, 'Female': 1}
education_map = {
    'High School': 0, 
    'College': 1, 
    'Bachelor': 2, 
    'Master': 3
}
binary_map = {'No': 0, 'Yes': 1}

# --- Email Function ---
def send_email(to_email, prediction_score, student_data):
    # NOTE: Replace with your actual email credentials
    sender_email = "divyadhole950@gmail.com"  
    sender_password = "rxdz mbpg kcyz nlfu" 
    smtp_server = "smtp.gmail.com"
    smtp_port = 587

    subject = "Student Performance Prediction Result"
    body = f"""
    Hello,

    Here is the prediction result for the student details provided:

    Predicted Score: {prediction_score:.2f}

    Details:
    - Student ID: {student_data['student_id']}
    - Study Hours: {student_data['study_hours']}
    - Attendance: {student_data['attendance']}%
    
    Best regards,
    Prediction Team
    """

    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = to_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))

    try:
        # Check if credentials are placeholders
        if sender_email == "your_email@gmail.com":
            print("Email not sent: Placeholder credentials detected.")
            return

        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()
        print(f"Email sent successfully to {to_email}")
    except Exception as e:
        print(f"Failed to send email: {e}")

# --- Routes ---
@app.route('/')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    user = session.get('username')
    return render_template('home.html', user=user)

@app.route('/about')
def about():
    user = session.get('username')
    return render_template('about.html', user=user)

@app.route('/contact')
def contact():
    user = session.get('username')
    return render_template('contact.html', user=user)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        # Username removed from form, derived from email
        email = request.form['email']
        password = request.form['password']
        mobile = request.form['mobile'] # Now mandatory
        
        # Auto-generate username (part before @)
        username = email.split('@')[0]
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # Check if user exists
            cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
            if cursor.fetchone():
                flash('Email already exists', 'error')
                conn.close()
                return redirect(url_for('signup'))
            conn.close()
            
            # OTP Generation
            otp = str(random.randint(100000, 999999))
            
            # Store in session (temp storage)
            session['signup_data'] = {
                'username': username,
                'email': email,
                'password_hash': generate_password_hash(password),
                'mobile': mobile
            }
            session['otp'] = otp
            
            # Send Email
            try:
                # Reusing existing sender config - ideally refactor into a config object
                sender_email = "divyadhole950@gmail.com"  
                sender_password = "rxdz mbpg kcyz nlfu" 
                smtp_server = "smtp.gmail.com"
                smtp_port = 587
                
                msg = MIMEMultipart()
                msg['From'] = sender_email
                msg['To'] = email
                msg['Subject'] = "Your Verification Code - EduPredict"
                body = f"Your OTP is: {otp}"
                msg.attach(MIMEText(body, 'plain'))
                
                server = smtplib.SMTP(smtp_server, smtp_port)
                server.starttls()
                server.login(sender_email, sender_password)
                server.send_message(msg)
                server.quit()
                
                print(f"OTP Sent to {email}: {otp}") # Console log for debug/simulation
                
                # Simulate SMS Sending
                if mobile:
                    print(f"SIMULATION - Sending SMS to {mobile}: Your OTP is {otp}")
                
            except Exception as e:
                print(f"Failed to send email: {e}")
                # For dev purposes, we might want to continue even if email fails, 
                # but in prod we would show an error.
                # flash('Failed to verify email address', 'error')
                # return redirect(url_for('signup'))

            flash(f'OTP sent to {email} and mobile number. Please verify.', 'info')
            return redirect(url_for('verify_otp'))
            
        except Exception as e:
            flash(f'An error occurred: {e}', 'error')
            return redirect(url_for('signup'))
            
    return render_template('signup.html')

@app.route('/verify_otp', methods=['GET', 'POST'])
def verify_otp():
    if 'otp' not in session or 'signup_data' not in session:
        return redirect(url_for('signup'))
        
    if request.method == 'POST':
        user_otp = request.form['otp']
        if user_otp == session['otp']:
            # Create User
            data = session['signup_data']
            try:
                conn = sqlite3.connect(DB_NAME)
                cursor = conn.cursor()
                cursor.execute("INSERT INTO users (username, email, password_hash, mobile_number) VALUES (?, ?, ?, ?)", 
                               (data['username'], data['email'], data['password_hash'], data['mobile']))
                conn.commit()
                conn.close()
                
                # Cleanup session
                session.pop('otp', None)
                session.pop('signup_data', None)
                
                flash('Account verified and created! Please login.', 'success')
                return redirect(url_for('login'))
            except Exception as e:
                flash(f'Database error: {e}', 'error')
        else:
            flash('Invalid OTP. Please try again.', 'error')
            
    return render_template('verify_otp.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        user_data = cursor.fetchone()
        conn.close()
        
        if user_data and check_password_hash(user_data[3], password): # id, user, email, hash
            session['user_id'] = user_data[0]
            session['username'] = user_data[1]
            flash('Logged in successfully!', 'success')
            return redirect(url_for('home'))
        else:
            flash('Invalid email or password', 'error')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))

@app.route('/predict', methods=['POST'])
def predict():
    if request.method == 'POST':
        try:
            # Extract data from form
            student_id = int(request.form['student_id'])
            gender = request.form['gender']
            study_hours = float(request.form['study_hours'])
            attendance = float(request.form['attendance'])
            past_scores = float(request.form['past_scores'])
            parental_edu = request.form['parental_edu']
            internet = request.form['internet']
            extra_activities = request.form['extra_activities']
            pass_fail_input = request.form['pass_fail_input']
            user_email = request.form['user_email']

            # Encoding
            gender_enc = gender_map.get(gender, 0)
            edu_enc = education_map.get(parental_edu, 0)
            internet_enc = binary_map.get(internet, 0)
            activity_enc = binary_map.get(extra_activities, 0)
            
            # Pass/Fail encoding
            # Try to use encoder if available and robust, else manual fallback
            try:
                pass_fail_enc = encoder.transform([pass_fail_input])[0]
            except:
                pass_fail_enc = 1 if pass_fail_input == 'Pass' else 0

            # Prepare features
            features = np.array([
                student_id,
                gender_enc,
                study_hours,
                attendance,
                past_scores,
                edu_enc,
                internet_enc,
                activity_enc,
                pass_fail_enc
            ]).reshape(1, -1)

            # Scale and Predict
            features_scaled = scaler.transform(features)
            prediction = model.predict(features_scaled)[0]

            # Save to Database
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO predictions (
                    student_id, gender, study_hours, attendance, past_scores, 
                    parental_edu, internet, extra_activities, pass_fail_status, 
                    predicted_score, user_email
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                student_id, gender, study_hours, attendance, past_scores,
                parental_edu, internet, extra_activities, pass_fail_input,
                prediction, user_email
            ))
            conn.commit()
            conn.close()

            # Send Email
            student_data = {
                'student_id': student_id,
                'study_hours': study_hours,
                'attendance': attendance
            }
            # Run in background ideally, but synchronous for this simple app
            send_email(user_email, prediction, student_data)

            # Prepare data for visualization
            input_data = {
                'study_hours': study_hours,
                'attendance': attendance,
                'past_scores': past_scores
            }
            
            return render_template('home.html', 
                                   prediction=f"{prediction:.2f}", 
                                   email=user_email,
                                   input_data=input_data)

        except Exception as e:
            return f"An error occurred: {e}"

if __name__ == '__main__':
    app.run(debug=True)
