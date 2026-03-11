from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os

app = Flask(__name__, template_folder='../frontend/templates')
app.secret_key = 'your_secret_key'  # Required for sessions

# Database Setup
DATABASE = 'lab_database.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    
    # Create Users Table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        age INTEGER,
        gender TEXT,
        phone TEXT,
        email TEXT UNIQUE,
        password TEXT,
        role TEXT DEFAULT 'patient'
    )''')
    
    # Create Bookings Table
    c.execute('''CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        test_name TEXT,
        booking_date TEXT,
        booking_time TEXT,
        status TEXT DEFAULT 'Pending',
        FOREIGN KEY(user_id) REFERENCES users(id)
    )''')
    
    # Create Reports Table
    c.execute('''CREATE TABLE IF NOT EXISTS reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        booking_id INTEGER,
        file_path TEXT,
        uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(booking_id) REFERENCES bookings(id)
    )''')
    
    # Create Admin User if not exists
    c.execute("SELECT * FROM users WHERE email = 'admin@lab.com'")
    if not c.fetchone():
        c.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                  ('Admin', 'admin@lab.com', 'admin123', 'admin'))
    
    conn.commit()
    conn.close()

# Routes
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        phone = request.form['phone']
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db()
        try:
            conn.execute("INSERT INTO users (name, age, gender, phone, email, password) VALUES (?, ?, ?, ?, ?, ?)",
                         (name, age, gender, phone, email, password))
            conn.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Email already exists.', 'error')
        finally:
            conn.close()
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ? AND password = ?", (email, password)).fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user['id']
            session['role'] = user['role']
            session['name'] = user['name']
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('patient_dashboard'))
        else:
            flash('Invalid credentials', 'error')
    return render_template('login.html')

@app.route('/patient_dashboard')
def patient_dashboard():
    if 'user_id' not in session: return redirect(url_for('login'))
    conn = get_db()
    bookings = conn.execute("SELECT * FROM bookings WHERE user_id = ?", (session['user_id'],)).fetchall()
    conn.close()
    return render_template('dashboard.html', bookings=bookings, name=session['name'])

@app.route('/book_test', methods=['GET', 'POST'])
def book_test():
    if 'user_id' not in session: return redirect(url_for('login'))
    if request.method == 'POST':
        test_name = request.form['test_name']
        date = request.form['date']
        time = request.form['time']
        
        conn = get_db()
        conn.execute("INSERT INTO bookings (user_id, test_name, booking_date, booking_time) VALUES (?, ?, ?, ?)",
                     (session['user_id'], test_name, date, time))
        conn.commit()
        conn.close()
        flash('Booking Confirmed!', 'success')
        return redirect(url_for('patient_dashboard'))
    return render_template('book_test.html')

@app.route('/admin_dashboard')
def admin_dashboard():
    if 'role' not in session or session['role'] != 'admin': return redirect(url_for('login'))
    conn = get_db()
    total_patients = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    total_bookings = conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
    pending_reports = conn.execute("SELECT COUNT(*) FROM reports WHERE file_path IS NULL").fetchone()[0]
    bookings = conn.execute("SELECT b.*, u.name as patient_name FROM bookings b JOIN users u ON b.user_id = u.id").fetchall()
    conn.close()
    return render_template('admin_dashboard.html', bookings=bookings, total_patients=total_patients, total_bookings=total_bookings, pending_reports=pending_reports)

@app.route('/upload_report', methods=['GET', 'POST'])
def upload_report():
    if 'role' not in session or session['role'] != 'admin': return redirect(url_for('login'))
    if request.method == 'POST':
        booking_id = request.form['booking_id']
        # In a real app, you'd save the file to a folder. Here we just store the ID.
        conn = get_db()
        conn.execute("UPDATE bookings SET status = 'Completed' WHERE id = ?", (booking_id,))
        conn.execute("INSERT INTO reports (booking_id) VALUES (?)", (booking_id,))
        conn.commit()
        conn.close()
        flash('Report Uploaded!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('upload_report.html')

@app.route('/my_reports')
def my_reports():
    if 'user_id' not in session: return redirect(url_for('login'))
    conn = get_db()
    reports = conn.execute("""
        SELECT r.id, b.test_name, b.booking_date 
        FROM reports r 
        JOIN bookings b ON r.booking_id = b.id 
        WHERE b.user_id = ?
    """, (session['user_id'],)).fetchall()
    conn.close()
    return render_template('my_reports.html', reports=reports)

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('home'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
