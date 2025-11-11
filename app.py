# app.py
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import mysql.connector
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = os.environ.get('APP_SECRET', 'change_this_secret')

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Alfadotik#23102004',  # your MySQL password
    'database': 'hospital_queue'
}

# ------------------- DB CONNECTION -------------------
def get_db():
    conn = mysql.connector.connect(**DB_CONFIG)
    return conn

# ------------------- AUTH DECORATORS -------------------
def login_required(fn):
    def wrapper(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return fn(*args, **kwargs)
    wrapper.__name__ = fn.__name__
    return wrapper

def role_required(roles):
    def deco(fn):
        def wrapper(*args, **kwargs):
            if 'user' not in session:
                return redirect(url_for('login'))
            if session.get('role') not in roles and session.get('role') != 'admin':
                return "Forbidden", 403
            return fn(*args, **kwargs)
        wrapper.__name__ = fn.__name__
        return wrapper
    return deco

# ------------------- LOGIN -------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        u = request.form.get('username')
        p = request.form.get('password')
        conn = get_db(); cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE username=%s AND password=%s", (u, p))
        user = cur.fetchone()
        cur.close(); conn.close()
        if user:
            session['user'] = user['username']
            session['role'] = user['role']
            return redirect(url_for('index'))
        else:
            return render_template('login.html', error='Invalid credentials')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ------------------- HOME -------------------
@app.route('/')
@login_required
def index():
    return render_template('index.html', user=session.get('user'), role=session.get('role'))

# ------------------- REGISTER PATIENT (single, correct route) -------------------
@app.route('/register_patient', methods=['GET', 'POST'])
@login_required
@role_required(['nurse', 'admin'])
def register_patient():
    # If someone visits the URL with GET, show a simple form
    if request.method == 'GET':
        return render_template('register_patient.html')

    # If form submission (normal HTML form)
    if request.form:
        name = request.form.get('name')
        age = request.form.get('age') or None
        # Some DB versions may not have gender column — we still capture it if front-end sends it
        gender = request.form.get('gender') if 'gender' in request.form else None
        reason = request.form.get('reason') or ''
    else:
        # If JSON (from fetch/AJAX)
        data = request.get_json() or {}
        name = data.get('name')
        age = data.get('age') or None
        gender = data.get('gender')
        reason = data.get('reason') or ''

    # Basic validation
    if not name:
        if request.form:
            return render_template('register_patient.html', error="Name is required")
        return jsonify({'status':'error','message':'Name required'}), 400

    # Insert into patients. Adjust columns to your DB schema.
    conn = get_db()
    cur = conn.cursor()

    # We try to insert into commonly used columns. If your DB differs, adjust here.
    try:
        # If your patients table has columns (name, age, gender, reason/disease, severity, status)
        # we will insert name, age, disease (use reason), severity default 1, status 'waiting'
        cur.execute(
            "INSERT INTO patients (name, age, disease, severity, status) VALUES (%s, %s, %s, %s, %s)",
            (name, age, reason, 1, 'waiting')
        )
        conn.commit()
        pid = cur.lastrowid

        # Set queue_no to the id so queue ordering works
        try:
            cur.execute("UPDATE patients SET queue_no=%s WHERE id=%s", (pid, pid))
            conn.commit()
        except Exception:
            # ignore if queue_no column doesn't exist
            pass

    except mysql.connector.Error as e:
        cur.close()
        conn.close()
        # If insert fails because columns don't match, return useful message
        msg = f"DB insert error: {e}"
        if request.form:
            return render_template('register_patient.html', error=msg)
        return jsonify({'status':'error','message':msg}), 500

    cur.close(); conn.close()

    # If HTML form -> redirect to queue page
    if request.form:
        return redirect(url_for('queue_view'))

    # If API call -> return JSON
    return jsonify({'status': 'ok', 'patient_id': pid, 'queue_no': pid})

# ------------------- PATIENT DETAIL -------------------
@app.route('/patient/<int:pid>')
@login_required
@role_required(['nurse', 'admin'])
def patient_detail(pid):
    return render_template('patient_detail.html', patient_id=pid)

# ------------------- QUEUE VIEW -------------------
@app.route('/queue')
@login_required
def queue_view():
    return render_template('queue.html')

@app.route('/api/queue_data')
@login_required
def api_queue_data():
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute("SELECT id,name,age,queue_no,reason,severity,status,disease_name,symptoms,created_at as arrival_time FROM patients ORDER BY severity DESC, queue_no ASC")
    rows = cur.fetchall()
    cur.close(); conn.close()
    for r in rows:
        at = r.get('arrival_time')
        if isinstance(at, datetime):
            r['arrival_time'] = at.strftime("%Y-%m-%d %H:%M:%S")
    return jsonify(rows)

# ------------------- ADMIN DASHBOARD -------------------
@app.route('/admin/dashboard')
@login_required
@role_required(['admin', 'nurse', 'doctor'])
def admin_dashboard():
    return render_template('admin_dashboard.html')

@app.route('/api/patients')
@login_required
@role_required(['admin', 'nurse', 'doctor'])
def api_patients_all():
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM patients ORDER BY id DESC")
    rows = cur.fetchall()
    cur.close(); conn.close()
    for r in rows:
        at = r.get('created_at')
        if isinstance(at, datetime):
            r['created_at'] = at.strftime("%Y-%m-%d %H:%M:%S")
    return jsonify(rows)

# ------------------- DOCTOR LOGIN & DASHBOARD -------------------
@app.route('/doctor/login', methods=['GET', 'POST'])
def doctor_login():
    if request.method == 'POST':
        u = request.form.get('username')
        p = request.form.get('password')
        conn = get_db(); cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE username=%s AND password=%s AND role='doctor'", (u, p))
        doc = cur.fetchone()
        cur.close(); conn.close()
        if doc:
            session['user'] = doc['username']; session['role'] = 'doctor'
            return redirect(url_for('doctor_dashboard'))
        else:
            return render_template('doctor_login.html', error='Invalid')
    return render_template('doctor_login.html')

@app.route('/doctor/logout')
def doctor_logout():
    session.clear()
    return redirect(url_for('doctor_login'))

@app.route('/doctor/dashboard')
@login_required
@role_required(['doctor', 'admin'])
def doctor_dashboard():
    return render_template('doctor_dashboard.html', doctor=session.get('user'))

# ------------------- ANNOUNCEMENT & UTIL -------------------
@app.route('/announcement')
def announcement():
    return render_template('announcement.html')

@app.route('/api/current_serving')
def api_current_serving():
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute("SELECT queue_no FROM patients WHERE status='called' ORDER BY queue_no ASC LIMIT 1")
    row = cur.fetchone()
    cur.close(); conn.close()
    return jsonify({'serving': row['queue_no'] if row else None})

@app.route('/patient_wait')
def patient_wait():
    return render_template('patient_wait.html')

@app.route('/add_patient', methods=['GET'])
@login_required
@role_required(['nurse', 'admin'])
def add_patient():
    return render_template('add_patient.html')

# ------------------- RUN SERVER -------------------
if __name__ == '__main__':
    app.run(debug=True)
