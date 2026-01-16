import os
import re
import sqlite3
import textwrap
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import bcrypt
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash
from flask_migrate import Migrate
import pandas as pd
from datetime import datetime, timedelta
from flask import Flask, request, redirect, render_template, session, jsonify
from flask_login import LoginManager, login_required, logout_user, current_user

# Initialize Flask application
app = Flask(__name__)
app.secret_key = os.urandom(24)  # Set a secure random secret key for session management

# SQLAlchemy configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///CampusGuardianDB.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)
migrate = Migrate(app, db)


# Define SQLAlchemy models
class Student(db.Model):
    __tablename__ = 'Students'
    Student_Email = db.Column(db.String, primary_key=True)
    Name = db.Column(db.String, nullable=False)
    Surname = db.Column(db.String, nullable=False)
    Password = db.Column(db.String, nullable=False)
    Faculty_ID = db.Column(db.String, nullable=False)
    Faculty_Name = db.Column(db.String, nullable=False)


class Parent(db.Model):
    __tablename__ = 'Parents'
    ID = db.Column(db.String, primary_key=True)
    Name = db.Column(db.String, nullable=False)
    Surname = db.Column(db.String, nullable=False)
    Contact_Number = db.Column(db.String, nullable=False)
    Email_Address = db.Column(db.String, nullable=False)
    Relationship = db.Column(db.String, nullable=False)
    Child_Name = db.Column(db.String, nullable=False)
    Child_Student_Email = db.Column(db.String, nullable=False)
    Password = db.Column(db.String, nullable=False)


class AccessLog(db.Model):
    __tablename__ = 'Access_Log'
    id = db.Column(db.Integer, primary_key=True)
    Student_Email = db.Column(db.String(50), nullable=False)
    In_Time = db.Column(db.Time, nullable=False)
    Out_Time = db.Column(db.Time)
    Date = db.Column(db.Date, nullable=False)
    Campus_Name = db.Column(db.String(50), nullable=False)
    Gate_Number = db.Column(db.String(10), nullable=False)
    Gate_ID = db.Column(db.String(10), nullable=False)
    Mode_of_Transport = db.Column(db.String(20), nullable=False)
    Bus_ID = db.Column(db.String(10))
    From_Destination = db.Column(db.String(100))
    To_Destination = db.Column(db.String(100))


class BusSchedule(db.Model):
    __tablename__ = 'Bus_Schedules'
    Bus_ID = db.Column(db.String, primary_key=True)
    Days = db.Column(db.String, nullable=False)
    Times = db.Column(db.String, nullable=False)
    No_Of_Buses = db.Column(db.Integer, nullable=False)
    From_Location = db.Column(db.String, nullable=False)
    To_Location = db.Column(db.String, nullable=False)


class Faculty(db.Model):
    __tablename__ = 'Faculty'
    Faculty_ID = db.Column(db.String, primary_key=True)
    Faculty_Name = db.Column(db.String, nullable=False)


class CampusGate(db.Model):
    __tablename__ = 'Campus_Gates'
    Gate_ID = db.Column(db.String, primary_key=True)
    Campus_Name = db.Column(db.String, nullable=False)
    Gate_Number = db.Column(db.String, nullable=False)


class NoticeBoard(db.Model):
    __tablename__ = 'Notice_Board'
    Title = db.Column(db.String, primary_key=True)
    Notice = db.Column(db.Text, nullable=False)


class Complaint(db.Model):
    __tablename__ = 'Complaints'
    ID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    Email = db.Column(db.String, nullable=False)
    Complaint = db.Column(db.Text, nullable=False)


class EmergencyContact(db.Model):
    __tablename__ = 'Emergency_Contacts'
    ID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    Contact_Name = db.Column(db.String, nullable=False)
    Contact_Number = db.Column(db.String(15), nullable=False)
    Address = db.Column(db.Text, nullable=False)


class EmergencyAlert(db.Model):
    __tablename__ = 'Emergency_Alerts'
    ID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    Student_Email = db.Column(db.String, nullable=False)
    Alert_Type = db.Column(db.String, nullable=False)
    Send_To = db.Column(db.String, nullable=False)


# Email configuration
GMAIL_USERNAME = 'campusguardianassisstant@gmail.com'
GMAIL_PASSWORD = 'DUTCampusGuardian2'


# Function to send email
def send_email(to_email, password):
    subject = "Campus Guardian Login Details"
    body = f"Welcome to Campus Guardian! Your account has been created successfully. Your password is: {password}"

    msg = MIMEMultipart()
    msg['From'] = GMAIL_USERNAME
    msg['To'] = to_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(GMAIL_USERNAME, GMAIL_PASSWORD)
        text = msg.as_string()
        server.sendmail(GMAIL_USERNAME, to_email, text)
        server.quit()
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False


# Route for home page
@app.route('/')
def home():
    return redirect(url_for('signup'))


# Route for signup
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        user_type = request.form['user_type']

        if user_type == 'student':
            student_email = request.form['student_email']
            name = request.form['name']
            surname = request.form['surname']
            faculty = request.form['faculty']
            faculty_id = request.form['faculty_id']

            # Generate password
            password = name[0].upper() + surname[0].upper() + student_email[:8]
            hashed_password = generate_password_hash(password, method='sha256')

            conn = get_db_connection()
            cursor = conn.cursor()

            # Check if student already exists
            cursor.execute("SELECT * FROM Students WHERE Student_Email = ?", (student_email,))
            existing_student = cursor.fetchone()

            if existing_student:
                flash('User already exists. Please login.', 'error')
                return redirect(url_for('login'))

            # Insert new student
            cursor.execute("""
                INSERT INTO Students (Student_Email, Name, Surname, Password, Faculty_ID, Faculty_Name)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (student_email, name, surname, hashed_password, faculty_id, faculty))

            conn.commit()
            conn.close()

            flash('Campus Guardian Student Account created successfully', 'success')
            return redirect(url_for('login'))

        elif user_type == 'parent':
            parent_email = request.form['parent_email']
            name = request.form['parent_name']
            surname = request.form['parent_surname']
            id_number = request.form['parent_id']
            contact_number = request.form['contact_number']
            relationship = request.form['relationship']
            child_name = request.form['child_name']
            child_email = request.form['child_email']
            password = request.form['parent_password']

            conn = get_db_connection()
            cursor = conn.cursor()

            # Check if parent already exists
            cursor.execute("SELECT * FROM Parents WHERE Email_Address = ?", (parent_email,))
            existing_parent = cursor.fetchone()

            if existing_parent:
                flash('Account already exists. Please login.', 'error')
                return redirect(url_for('login'))

            hashed_password = generate_password_hash(password, method='sha256')

            # Insert new parent
            cursor.execute("""
                INSERT INTO Parents (ID, Name, Surname, Contact_Number, Email_Address, Relationship, Child_Name, Child_Student_Email, Password)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (id_number, name, surname, contact_number, parent_email, relationship, child_name, child_email,
                  hashed_password))

            conn.commit()
            conn.close()

            flash('Campus Guardian Parent Account created successfully', 'success')
            return redirect(url_for('login'))

    return render_template('signup.html')


#
# login_manager = LoginManager()
# login_manager.init_app(app)
# login_manager.login_view = 'login'
#
# @login_manager.user_loader
# def load_user(user_id):
#     # Implement this function to load a user from your database
#     pass
#
# @app.route('/logout', methods=['POST'])
# @login_required
# def logout():
#     if request.method == 'POST':
#         try:
#             logout_user()
#             return jsonify({"success": True, "redirect": url_for('login')}), 200
#         except Exception as e:
#             app.logger.error(f"Logout error: {str(e)}")
#             return jsonify({"success": False, "message": "An error occurred during logout"}), 500
#     else:
#         return jsonify({"success": False, "message": "Invalid request method"}), 405


def get_db_connection():
    conn = sqlite3.connect('CampusGuardianDB.db')
    conn.row_factory = sqlite3.Row
    return conn


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user_type = request.form['user_type']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor()

        if user_type == 'student':
            student_email = request.form['student_email']
            cursor.execute("SELECT * FROM Students WHERE Student_Email = ?", (student_email,))
            user = cursor.fetchone()

            if user and bcrypt.checkpw(password.encode('utf-8'), user['Password'].encode('utf-8')):
                session['user_id'] = user['Student_Email']
                session['user_type'] = 'student'
                flash('Login successful', 'success')
                return redirect(url_for('student_dashboard'))
            else:
                flash('Student not found. If you do not have an account, please Sign Up.', 'error')

        elif user_type == 'parent':
            parent_id = request.form['parent_id']
            cursor.execute("SELECT * FROM Parents WHERE ID_Number = ?", (parent_id,))
            user = cursor.fetchone()

            if user and bcrypt.checkpw(password.encode('utf-8'), user['Password'].encode('utf-8')):
                session['user_id'] = user['ID_Number']
                session['user_type'] = 'parent'
                flash('Login successful', 'success')
                return redirect(url_for('parent_dashboard'))
            else:
                flash('No user found. If you do not have an account, please Sign Up.', 'error')

        conn.close()

    return render_template('login.html')


# @app.route('/login', methods=['GET', 'POST'])
# def login():
#     if request.method == 'POST':
#         user_type = request.form.get('user_type')
#         password = request.form.get('password')
#
#         try:
#             conn = get_db_connection()
#             cursor = conn.cursor()
#
#             if user_type == 'student':
#                 student_email = request.form.get('student_email')
#                 if not student_email:
#                     flash('Student email is required', 'error')
#                     return render_template('login.html')
#
#                 cursor.execute("SELECT * FROM Students WHERE Student_Email = ?", (student_email,))
#                 user = cursor.fetchone()
#
#                 if user and bcrypt.checkpw(password.encode('utf-8'), user['Password'].encode('utf-8')):
#                     session['user_id'] = user['Student_Email']
#                     session['user_type'] = 'student'
#                     flash('Login successful', 'success')
#                     return redirect(url_for('student_dashboard'))
#                 else:
#                     flash('Invalid email or password', 'error')
#
#             elif user_type == 'parent':
#                 parent_id = request.form.get('parent_id')
#                 if not parent_id:
#                     flash('Parent ID is required', 'error')
#                     return render_template('login.html')
#
#                 cursor.execute("SELECT * FROM Parents WHERE ID_Number = ?", (parent_id,))
#                 user = cursor.fetchone()
#
#                 if user and bcrypt.checkpw(password.encode('utf-8'), user['Password'].encode('utf-8')):
#                     session['user_id'] = user['ID_Number']
#                     session['user_type'] = 'parent'
#                     flash('Login successful', 'success')
#                     return redirect(url_for('parent_dashboard'))
#                 else:
#                     flash('Invalid ID or password', 'error')
#
#             else:
#                 flash('Invalid user type', 'error')
#
#         except Exception as e:
#             app.logger.error(f"Login error: {str(e)}")
#             flash('An error occurred. Please try again.', 'error')
#         finally:
#             conn.close()
#
#     return render_template('login.html')

# @app.route('/student_dashboard')
# def student_dashboard():
#     if 'user_id' not in session or session['user_type'] != 'student':
#         return redirect(url_for('login'))
#     student_email = session['user_id']  # Assuming you store the email as user_id in the session
#     return render_template('student_dashboard.html', student_email=student_email)

# Route for student dashboard
@app.route("/student_dashboard")
def student_dashboard():
    return render_template("student_dashboard.html")


# Route for parent dashboard
@app.route("/parent_dashboard")
def parent_dashboard():
    # if 'user_type' in session and session['user_type'] == 'parent':
    #     recent_logs = AccessLog.query.filter_by(Student_Email=session['child_email']).order_by(AccessLog.Date.desc(),
    #                                                                                            AccessLog.In_Time.desc()).limit(
    #         5).all()
    return render_template("parent_dashboard.html")


@app.route("/admin_dashboard")
def admin_dashboard():
    return render_template("admin_dashboard.html")


def get_db_connection():
    conn = sqlite3.connect('CampusGuardianDB.db')  # Replace with your actual database name
    conn.row_factory = sqlite3.Row
    return conn


# Route for logging in time
@app.route('/log_in_time', methods=['GET', 'POST'])
def log_in_time():
    if request.method == 'POST':
        student_email = request.form['student_email']
        campus = request.form['campus']
        gate_number = request.form['gate_number']
        gate_id = request.form['gate_id']
        date = datetime.now().strftime("%Y-%m-%d")
        in_time = datetime.now().strftime("%H:%M")  # Changed to HH:MM format
        out_time = '00/00'  # Set to None (NULL in database)
        mode_of_transport = request.form['mode_of_transport']
        bus_id = request.form.get('bus_id')
        from_destination = request.form.get('from')
        to_destination = request.form.get('to')

        if mode_of_transport != 'Bus':
            bus_id = None
            from_destination = "Home Address"
            to_destination = campus

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                INSERT INTO Access_Log (
                    Student_Email, In_Time, Out_Time, Date, Campus_Name, 
                    Gate_Number, Gate_ID, Mode_of_Transport, 
                    Bus_ID, From_Destination, To_Destination
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                student_email, in_time, out_time, date, campus,
                gate_number, gate_id, mode_of_transport,
                bus_id, from_destination, to_destination
            ))
            conn.commit()
            flash('In-Time has been saved successfully', 'success')
        except sqlite3.Error as e:
            conn.rollback()
            flash(f'An error occurred: {str(e)}', 'error')
        finally:
            cursor.close()
            conn.close()

        return render_template('log_in_time.html')  # New template for the popup

    return render_template('log_in_time.html',
                           current_date=datetime.now().strftime("%d/%m/%Y"),
                           current_time=datetime.now().strftime("%H:%M"))


# Route for logging out time
@app.route('/log_out_time', methods=['GET', 'POST'])
def log_out_time():
    # if 'student_email' not in session:
    #     flash("Please log in to access this page.", "warning")
    #     return redirect(url_for('login'))

    if request.method == 'POST':
        student_email = session['student_email']
        current_date = datetime.now().strftime("%Y-%m-%d")
        current_time = datetime.now().strftime("%H:%M:%S")

        log = AccessLog.query.filter_by(Student_Email=student_email, Date=current_date, Out_Time=None).first()
        if log:
            log.Out_Time = current_time
            db.session.commit()
            flash('Log Out Time recorded successfully!', 'success')
        else:
            flash('No matching Log In record found for today.', 'error')

        return redirect(url_for('dashboard'))

    return render_template('log_out_time.html', current_date=datetime.now().strftime("%d/%m/%Y"),
                           current_time=datetime.now().strftime("%H:%M"))


@app.route('/view_access_logs_student', methods=['GET', 'POST'])
def view_access_logs_student():
    conn = get_db_connection()
    cursor = conn.cursor()

    student_email = request.form.get('student_email', '')
    filter_option = request.form.get('filter_option', 'all')

    if request.method == 'POST':
        if filter_option == 'week':
            date_limit = (datetime.now() - timedelta(days=7)).strftime('%d/%m/%Y')
        elif filter_option == 'month':
            date_limit = (datetime.now() - timedelta(days=30)).strftime('%d/%m/%Y')
        else:
            date_limit = '01/01/1900'  # A date far in the past to include all records

        cursor.execute('''
            SELECT Student_Email, In_Time, Out_Time, Date, Campus_Name, Gate_Number, Gate_ID
            FROM Access_Log
            WHERE Student_Email = ? AND Date(substr(Date, 7, 4) || '-' || substr(Date, 4, 2) || '-' || substr(Date, 1, 2)) >= Date(substr(?, 7, 4) || '-' || substr(?, 4, 2) || '-' || substr(?, 1, 2))
            ORDER BY Date(substr(Date, 7, 4) || '-' || substr(Date, 4, 2) || '-' || substr(Date, 1, 2)) DESC, in_time DESC
        ''', (student_email, date_limit, date_limit, date_limit))

        logs = cursor.fetchall()
        conn.close()

        return render_template('view_access_log_student.html', logs=logs, student_email=student_email,
                               filter_option=filter_option)

    conn.close()
    return render_template('view_access_log_student.html', student_email=student_email, filter_option=filter_option)


@app.route('/view_access_logs_parent', methods=['GET', 'POST'])
def view_access_logs_parent():
    conn = get_db_connection()
    cursor = conn.cursor()

    student_email = request.form.get('student_email', '')
    filter_option = request.form.get('filter_option', 'all')

    if request.method == 'POST':
        if filter_option == 'week':
            date_limit = (datetime.now() - timedelta(days=7)).strftime('%d/%m/%Y')
        elif filter_option == 'month':
            date_limit = (datetime.now() - timedelta(days=30)).strftime('%d/%m/%Y')
        else:
            date_limit = '01/01/1900'  # A date far in the past to include all records

        cursor.execute('''
            SELECT Student_Email, In_Time, Out_Time, Date, Campus_Name, Gate_Number, Gate_ID
            FROM Access_Log
            WHERE Student_Email = ? AND Date(substr(Date, 7, 4) || '-' || substr(Date, 4, 2) || '-' || substr(Date, 1, 2)) >= Date(substr(?, 7, 4) || '-' || substr(?, 4, 2) || '-' || substr(?, 1, 2))
            ORDER BY Date(substr(Date, 7, 4) || '-' || substr(Date, 4, 2) || '-' || substr(Date, 1, 2)) DESC, in_time DESC
        ''', (student_email, date_limit, date_limit, date_limit))

        logs = cursor.fetchall()
        conn.close()

        return render_template('view_access_log_parent.html', logs=logs, student_email=student_email,
                               filter_option=filter_option)

    conn.close()
    return render_template('view_access_log_parent.html', student_email=student_email, filter_option=filter_option)


@app.route('/view_access_logs_admin', methods=['GET', 'POST'])
def view_access_logs_admin():
    conn = get_db_connection()
    cursor = conn.cursor()

    student_email = request.form.get('student_email', '')
    filter_option = request.form.get('filter_option', 'all')

    if request.method == 'POST':
        if filter_option == 'week':
            date_limit = (datetime.now() - timedelta(days=7)).strftime('%d/%m/%Y')
        elif filter_option == 'month':
            date_limit = (datetime.now() - timedelta(days=30)).strftime('%d/%m/%Y')
        else:
            date_limit = '01/01/1900'  # A date far in the past to include all records

        cursor.execute('''
            SELECT Student_Email, In_Time, Out_Time, Date, Campus_Name, Gate_Number, Gate_ID
            FROM Access_Log
            WHERE Student_Email = ? AND Date(substr(Date, 7, 4) || '-' || substr(Date, 4, 2) || '-' || substr(Date, 1, 2)) >= Date(substr(?, 7, 4) || '-' || substr(?, 4, 2) || '-' || substr(?, 1, 2))
            ORDER BY Date(substr(Date, 7, 4) || '-' || substr(Date, 4, 2) || '-' || substr(Date, 1, 2)) DESC, in_time DESC
        ''', (student_email, date_limit, date_limit, date_limit))

        logs = cursor.fetchall()
        conn.close()

        return render_template('view_access_log_admin.html', logs=logs, student_email=student_email,
                               filter_option=filter_option)

    conn.close()
    return render_template('view_access_log_admin.html', student_email=student_email, filter_option=filter_option)


# Route for viewing emergency contacts
@app.route('/view_emergency_contacts_student')
def view_emergency_contacts_student():
    conn = sqlite3.connect('CampusGuardianDB.db')
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT Contact_Name, Contact_Number, Address FROM Emergency_Contacts LIMIT 10")
        contacts = cursor.fetchall()
        conn.close()
        return render_template('view_emergency_contacts_student.html', contacts=contacts)
    except sqlite3.Error as e:
        conn.close()
        print(f"An error occurred: {e}")
        return "An error occurred while fetching the contacts.", 500


@app.route('/view_emergency_contacts_parent')
def view_emergency_contacts_parent():
    conn = sqlite3.connect('CampusGuardianDB.db')
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT Contact_Name, Contact_Number, Address FROM Emergency_Contacts LIMIT 10")
        contacts = cursor.fetchall()
        conn.close()
        return render_template('view_emergency_contacts_parent.html', contacts=contacts)
    except sqlite3.Error as e:
        conn.close()
        print(f"An error occurred: {e}")
        return "An error occurred while fetching the contacts.", 500


@app.route('/log_a_complaint', methods=['GET', 'POST'])
def log_a_complaint():
    if request.method == 'POST':
        user_type = request.form['user_type']
        email = request.form['email']
        complaint_text = request.form['complaint']

        new_complaint = Complaint(Email=email, Complaint=complaint_text)
        db.session.add(new_complaint)
        db.session.commit()

        flash("Complaint Logged Successfully, Thank you for your Feedback", "success")
        if user_type == 'student':
            return redirect(url_for('student_dashboard'))
        else:
            return redirect(url_for('parent_dashboard'))

    return render_template('log_a_complaint.html')


def get_db_connection():
    try:
        db_path = os.path.join(app.root_path, 'CampusGuardianDB.db')
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error as e:
        print(f"Database connection error: {e}")
        return None


# @app.route('/view_emergency_alerts', methods=['GET', 'POST'])
# def view_emergency_alerts():
#     if request.method == 'POST':
#         student_email = request.form['student_email']
#         alert_type = request.form['alert_type']
#         send_to = request.form['send_to']
#
#         # Server-side email validation
#         if not re.match(r'^\d{8}@dut4life\.ac\.za$', student_email):
#             flash('Invalid email format. Please use 22225312@dut4life.ac.za', 'error')
#             return redirect(url_for('emergency_alert'))
#
#         # Insert data into the database
#         conn = sqlite3.connect('CampusGuardianDB.db')
#         cursor = conn.cursor()
#         try:
#             cursor.execute('''
#                 INSERT INTO Emergency_Alerts (Student_Email, Alert_Type, Send_To)
#                 VALUES (?, ?, ?)
#             ''', (student_email, alert_type, send_to))
#             conn.commit()
#             flash('Emergency Alert has been sent successfully!', 'success')
#             return redirect(url_for('student_dashboard'))
#         except sqlite3.Error as e:
#             flash(f'An error occurred: {str(e)}', 'error')
#         finally:
#             conn.close()
#
#     return render_template('view_emergency_alerts.html')


@app.route('/view_student_bus_schedules', methods=['GET', 'POST'])
def view_student_bus_schedules():
    try:
        conn = get_db_connection()
        if conn is None:
            return "Database connection failed", 500

        cursor = conn.cursor()

        # Get distinct values for filters
        days = cursor.execute("SELECT DISTINCT Days FROM Bus_Schedules").fetchall()
        times = cursor.execute("SELECT DISTINCT Time FROM Bus_Schedules").fetchall()
        from_locations = cursor.execute("SELECT DISTINCT [From] FROM Bus_Schedules").fetchall()
        to_locations = cursor.execute("SELECT DISTINCT [To] FROM Bus_Schedules").fetchall()

        # Get filter parameters
        day = request.args.get('day', '')
        time = request.args.get('time', '')
        from_location = request.args.get('from', '')
        to_location = request.args.get('to', '')

        # Check if any filter is applied
        is_filtered = any([day, time, from_location, to_location])

        # Build the SQL query with filters
        query = "SELECT * FROM Bus_Schedules WHERE 1=1"
        params = []
        if day:
            query += " AND Days LIKE ?"
            params.append(f"%{day}%")
        if time:
            query += " AND Time LIKE ?"
            params.append(f"%{time}%")
        if from_location:
            query += " AND [From] LIKE ?"
            params.append(f"%{from_location}%")
        if to_location:
            query += " AND [To] LIKE ?"
            params.append(f"%{to_location}%")

        cursor.execute(query, params)
        bus_schedules = cursor.fetchall()

        print(f"Query executed: {query}")
        print(f"Parameters: {params}")
        print(f"Number of schedules found: {len(bus_schedules)}")

        return render_template(
            'view_student_bus_schedules.html',
            schedules=bus_schedules,
            days=days,
            times=times,
            from_locations=from_locations,
            to_locations=to_locations,
            selected_day=day,
            selected_time=time,
            selected_from=from_location,
            selected_to=to_location,
            is_filtered=is_filtered
        )
    except Exception as e:
        print(f"An error occurred: {e}")
        return f"An error occurred: {e}", 500
    finally:
        if conn:
            conn.close()


@app.route('/view_parent_bus_schedules', methods=['GET', 'POST'])
def view_parent_bus_schedules():
    try:
        conn = get_db_connection()
        if conn is None:
            return "Database connection failed", 500

        cursor = conn.cursor()

        # Get distinct values for filters
        days = cursor.execute("SELECT DISTINCT Days FROM Bus_Schedules").fetchall()
        times = cursor.execute("SELECT DISTINCT Time FROM Bus_Schedules").fetchall()
        from_locations = cursor.execute("SELECT DISTINCT [From] FROM Bus_Schedules").fetchall()
        to_locations = cursor.execute("SELECT DISTINCT [To] FROM Bus_Schedules").fetchall()

        # Get filter parameters
        day = request.args.get('day', '')
        time = request.args.get('time', '')
        from_location = request.args.get('from', '')
        to_location = request.args.get('to', '')

        # Check if any filter is applied
        is_filtered = any([day, time, from_location, to_location])

        # Build the SQL query with filters
        query = "SELECT * FROM Bus_Schedules WHERE 1=1"
        params = []
        if day:
            query += " AND Days LIKE ?"
            params.append(f"%{day}%")
        if time:
            query += " AND Time LIKE ?"
            params.append(f"%{time}%")
        if from_location:
            query += " AND [From] LIKE ?"
            params.append(f"%{from_location}%")
        if to_location:
            query += " AND [To] LIKE ?"
            params.append(f"%{to_location}%")

        cursor.execute(query, params)
        bus_schedules = cursor.fetchall()

        print(f"Query executed: {query}")
        print(f"Parameters: {params}")
        print(f"Number of schedules found: {len(bus_schedules)}")

        return render_template(
            'view_parent_bus_schedules.html',
            schedules=bus_schedules,
            days=days,
            times=times,
            from_locations=from_locations,
            to_locations=to_locations,
            selected_day=day,
            selected_time=time,
            selected_from=from_location,
            selected_to=to_location,
            is_filtered=is_filtered
        )
    except Exception as e:
        print(f"An error occurred: {e}")
        return f"An error occurred: {e}", 500
    finally:
        if conn:
            conn.close()


@app.route('/view_admin_bus_schedules', methods=['GET', 'POST'])
def view_admin_bus_schedules():
    try:
        conn = get_db_connection()
        if conn is None:
            return "Database connection failed", 500

        cursor = conn.cursor()

        # Get distinct values for filters
        days = cursor.execute("SELECT DISTINCT Days FROM Bus_Schedules").fetchall()
        times = cursor.execute("SELECT DISTINCT Time FROM Bus_Schedules").fetchall()
        from_locations = cursor.execute("SELECT DISTINCT [From] FROM Bus_Schedules").fetchall()
        to_locations = cursor.execute("SELECT DISTINCT [To] FROM Bus_Schedules").fetchall()

        # Get filter parameters
        day = request.args.get('day', '')
        time = request.args.get('time', '')
        from_location = request.args.get('from', '')
        to_location = request.args.get('to', '')

        # Check if any filter is applied
        is_filtered = any([day, time, from_location, to_location])

        # Build the SQL query with filters
        query = "SELECT * FROM Bus_Schedules WHERE 1=1"
        params = []
        if day:
            query += " AND Days LIKE ?"
            params.append(f"%{day}%")
        if time:
            query += " AND Time LIKE ?"
            params.append(f"%{time}%")
        if from_location:
            query += " AND [From] LIKE ?"
            params.append(f"%{from_location}%")
        if to_location:
            query += " AND [To] LIKE ?"
            params.append(f"%{to_location}%")

        cursor.execute(query, params)
        bus_schedules = cursor.fetchall()

        print(f"Query executed: {query}")
        print(f"Parameters: {params}")
        print(f"Number of schedules found: {len(bus_schedules)}")

        return render_template(
            'view_admin_bus_schedules.html',
            schedules=bus_schedules,
            days=days,
            times=times,
            from_locations=from_locations,
            to_locations=to_locations,
            selected_day=day,
            selected_time=time,
            selected_from=from_location,
            selected_to=to_location,
            is_filtered=is_filtered
        )
    except Exception as e:
        print(f"An error occurred: {e}")
        return f"An error occurred: {e}", 500
    finally:
        if conn:
            conn.close()


def get_attendance_data1(email, filter_type):
    conn = sqlite3.connect('CampusGuardianDB.db')
    current_date = datetime.now().date()

    if filter_type == 'week':
        start_date = current_date - timedelta(days=7)
    elif filter_type == 'month':
        start_date = current_date - timedelta(days=30)
    else:
        start_date = current_date - timedelta(days=30)  # Default to month

    query = """
    SELECT Date FROM Access_Log
    WHERE Student_Email = ? AND Date >= ?
    """

    df = pd.read_sql_query(query, conn, params=(email, start_date))
    conn.close()

    return df


@app.route('/clear_students')
def clear_students():
    return redirect(url_for('view_student_bus_schedules'))


@app.route('/clear_parents')
def clear_parents():
    return redirect(url_for('view_parent_bus_schedules'))


@app.route('/clear_admin')
def clear_admin():
    return redirect(url_for('view_admin_bus_schedules'))


@app.route('/view_student_notice_board')
def view_student_notice_board():
    conn = get_db_connection()
    notices = conn.execute('SELECT Title FROM Notice_Board').fetchall()
    conn.close()
    return render_template('view_student_notice_board.html', notices=notices)


@app.route('/notice/<title>', methods=['GET'])
def get_notice(title):
    conn = get_db_connection()
    notice = conn.execute('SELECT Title, Notice FROM Notice_Board WHERE Title = ?', (title,)).fetchone()
    conn.close()

    if notice is None:
        return jsonify({'error': 'Notice not found'}), 404

    # Wrap the content to 80 characters per line
    wrapped_content = textwrap.fill(notice['Notice'], width=80)

    return jsonify({
        'title': notice['Title'],
        'content': wrapped_content
    })


@app.route('/view_parent_notice_board')
def view_parent_notice_board():
    conn = get_db_connection()
    notices = conn.execute('SELECT Title FROM Notice_Board').fetchall()
    conn.close()
    return render_template('view_parent_notice_board.html', notices=notices)


@app.route('/parent_notice/<title>', methods=['GET'])
def get_parent_notice(title):
    conn = get_db_connection()
    notice = conn.execute('SELECT Title, Notice FROM Notice_Board WHERE Title = ?', (title,)).fetchone()
    conn.close()

    if notice is None:
        return jsonify({'error': 'Notice not found'}), 404

    # Wrap the content to 80 characters per line
    wrapped_content = textwrap.fill(notice['Notice'], width=80)

    return jsonify({
        'title': notice['Title'],
        'content': wrapped_content
    })


@app.route('/send_notice_update', methods=['GET', 'POST'])
def send_notice_update():
    conn = get_db_connection()

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'add':
            title = request.form['title']
            content = request.form['content']
            conn.execute('INSERT INTO Notice_Board (Title, Notice) VALUES (?, ?)', (title, content))
            conn.commit()

        elif action == 'edit':
            notice_id = request.form['notice_id']
            title = request.form['title']
            content = request.form['content']
            conn.execute('UPDATE Notice_Board SET Title = ?, Notice = ? WHERE ID = ?', (title, content, notice_id))
            conn.commit()

    notices = conn.execute('SELECT * FROM Notice_Board').fetchall()
    conn.close()
    return render_template('send_notice_update.html', notices=notices)


@app.route('/delete_notice/<int:notice_id>', methods=['POST'])
def delete_notice(notice_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM Notice_Board WHERE ID = ?', (notice_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('send_notice_update'))


def get_attendance_data2(email, filter_type):
    conn = sqlite3.connect('CampusGuardianDB.db')
    cursor = conn.cursor()
    current_date = datetime.now().date()

    if filter_type == 'week':
        start_date = current_date - timedelta(days=7)
    elif filter_type == 'month':
        start_date = current_date - timedelta(days=30)
    else:
        start_date = current_date - timedelta(days=30)  # Default to month

    query = """
    SELECT Date, COUNT(*) as count
    FROM Access_Log
    WHERE Student_Email = ? AND Date >= ?
    GROUP BY Date
    ORDER BY Date
    """

    cursor.execute(query, (email, start_date))
    results = cursor.fetchall()
    conn.close()

    return results


@app.route('/view_attendance_analytics', methods=['GET', 'POST'])
def view_attendance_analytics():
    if request.method == 'POST':
        student_email = request.form['student_email']
        if not re.match(r'^\d{8}@dut4life\.ac\.za$', student_email):
            return jsonify({'error': 'Invalid student email. Please match the requested input.'})

        conn = sqlite3.connect('CampusGuardianDB.db')
        cursor = conn.cursor()
        cursor.execute("SELECT Date FROM Access_Log WHERE Student_Email = ?", (student_email,))
        records = cursor.fetchall()
        conn.close()

        if not records:
            return jsonify({'error': 'No records found. Please try again.'})

        attendance_days = [int(date[0][:2]) if date[0][0] != '0' else int(date[0][1]) for date in records]
        attendance_data = [1 if i in attendance_days else 0 for i in range(1, 32)]

        return jsonify({'attendance_data': attendance_data})

    return render_template('view_attendance_analytics.html')


@app.route('/contact_school')
def contact_school():
    faculties = {
        "Accounting and Informatics": {
            "Email": "faisupport@dut.ac.za",
            "Phone": "+27 (0)31 373 5157",
            "Address": "Faculty of Accounting and Informatics,Ritson Campus Steve Biko Road, Durban, 4001, KwaZulu-Natal,South Africa"
        },
        "Applied Sciences": {
            "Email": "science@dut.ac.za",
            "Phone": "+27 (0)31 373 2506",
            "Address": "Faculty of Applied Sciences, Steve Biko Campus, Steve Biko Road, Durban, 4001, KwaZulu-Natal,South Africa"
        },
        "Arts and Design": {
            "Email": "fad@dut.ac.za",
            "Phone": "+27 (0)31 373 6511",
            "Address": "Faculty of Arts and Design, City Campus,41/43 ML Sultan Road,Durban, 4001,KwaZulu-Natal,South Africa"
        },
        "Engineering and the Built Environment": {
            "Email": "ebesupport@dut.ac.za",
            "Phone": "+27 (0)31 373 2707",
            "Address": "Faculty of Engineering and the Built Environment, Steve Biko Campus,Steve Biko Road,Durban, 4001,KwaZulu-Natal,South Africa"
        },
        "Health Sciences": {
            "Email": "healthsciences@dut.ac.za",
            "Phone": "+27 (0)31 373 2044 ",
            "Address": "Faculty of Health Sciences, Ritson Campus,Ritson Road,Durban, 4001,KwaZulu-Natal,South Africa"
        },
        "Management Sciences": {
            "Email": "managementsciences@dut.ac.za",
            "Phone": "+27 (0)31 373 6868",
            "Address": "Faculty of Management Sciences, ML Sultan Campus,41 ML Sultan Road,Durban, 4001,KwaZulu-Natal,South Africa"
        }
    }

    campuses = {
        "Durban City Campus": {
            "Email": "citycampus@dut.ac.za",
            "Phone": "+27 (0)31 373 2000",
            "Address": "41/43 M.L. Sultan Road, Durban, 4001"
        },
        "Steve Biko Campus": {
            "Email": "info@dut.ac.za",
            "Phone": "+27 (0)31 373 2000",
            "Address": "Steve Biko Road, Durban, 4001"
        },
        "ML Sultan Campus": {
            "Email": "mlsultan@dut.ac.za",
            "Phone": "+27 (0)31 373 2000",
            "Address": "41/43 M.L. Sultan Road, Durban, 4001"
        },
        "Ritson Campus": {
            "Email": "ritson@dut.ac.za",
            "Phone": "+27 (0)31 373 2000",
            "Address": "7 Ritson Road, Durban, 4001"
        },
        "Brickfield Campus": {
            "Email": "brickfield@dut.ac.za",
            "Phone": "+27 31 373 2108",
            "Address": "79 Brickfield Road, Overport, Durban, 4001"
        },
        "Indumiso Campus": {
            "Email": "indumiso@dut.ac.za",
            "Phone": "+27 (0)33 845 8800",
            "Address": "Edendale Road, Pietermaritzburg, 3201"
        },
        "Riverside Campus": {
            "Email": "riverside@dut.ac.za",
            "Phone": "+27 (0)33 845 8900",
            "Address": "Cnr Carbis & Havilland Roads, Pietermaritzburg, 3201"
        }
    }

    finance_office = {
        "email": "studentaccounts@dut.ac.za / studentaccounts@dut.ac.za",
        "phone": "+27 (0)31 373 2653",
        "address": "ML Sultan Campus, 41/43 M.L. Sultan Road, Durban, 4001"
    }

    return render_template('contact_school.html',
                           faculties=faculties,
                           campuses=campuses,
                           finance_office=finance_office)


@app.route('/view_emergency_alerts', methods=['GET', 'POST'])
def view_emergency_alerts():
    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        if 'search' in request.form:
            search_email = request.form['search_email']
            cursor.execute('''
                SELECT Student_Email, Alert_Type, Send_To, Date
                FROM Emergency_Alerts
                WHERE Student_Email LIKE ?
                ORDER BY Date DESC
            ''', ('%' + search_email + '%',))
        elif 'filter' in request.form:
            filter_by = request.form['filter']
            cursor.execute(f'''
                SELECT Student_Email, Alert_Type, Send_To, Date
                FROM Emergency_Alerts
                ORDER BY {filter_by}, Date DESC
            ''')
        elif 'clear' in request.form:
            cursor.execute('''
                SELECT Student_Email, Alert_Type, Send_To, Date
                FROM Emergency_Alerts
                ORDER BY Date DESC
            ''')
    else:
        cursor.execute('''
            SELECT Student_Email, Alert_Type, Send_To, Date
            FROM Emergency_Alerts
            ORDER BY Date DESC
        ''')

    alerts = cursor.fetchall()
    conn.close()

    return render_template('view_emergency_alerts.html', alerts=alerts)


@app.route('/send_emergency_alert', methods=['GET', 'POST'])
def send_emergency_alert():
    if request.method == 'POST':
        student_email = request.form['student_email']
        alert_type = request.form['alert_type']
        send_to = request.form['send_to']
        alert_date = request.form['alert_date']  # Extract date from the form

        # Server-side email validation
        if not re.match(r'^\d{8}@dut4life\.ac\.za$', student_email):
            flash('Invalid email format. Please use 12345678@dut4life.ac.za', 'error')
            return redirect(url_for('send_emergency_alert'))

        # Insert data into the database
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO Emergency_Alerts (Student_Email, Alert_Type, Send_To, Date)
                VALUES (?, ?, ?, ?)
            ''', (student_email, alert_type, send_to, alert_date))
            conn.commit()
            flash('Emergency Alert has been sent successfully!', 'success')
            return redirect(url_for('student_dashboard'))
        except sqlite3.Error as e:
            flash(f'An error occurred: {str(e)}', 'error')
        finally:
            conn.close()

    return render_template('send_emergency_alert.html')


@app.route('/user_management')
def user_management():
    return render_template('user_management.html')


def get_db_connection():
    conn = sqlite3.connect('CampusGuardianDB.db')
    conn.row_factory = sqlite3.Row
    return conn


def is_valid_email(email):
    pattern = r'^\d{8}@dut4life\.ac\.za$'
    return re.match(pattern, email) is not None


# @app.route('/manage_students', methods=['GET', 'POST'])
# def manage_students():
#     conn = get_db_connection()
#     if request.method == 'POST':
#         email = request.form['email']
#         if is_valid_email(email):
#             student = conn.execute('SELECT * FROM Students WHERE Student_Email = ?', (email,)).fetchone()
#             if student:
#                 students = [student]
#                 flash('Student found', 'success')
#             else:
#                 students = []
#                 flash('Student does not exist. Please try again.', 'error')
#         else:
#             students = conn.execute('SELECT * FROM Students').fetchall()
#             flash('Invalid email format. Please use 8 digits followed by @dut4life.ac.za', 'error')
#     else:
#         students = conn.execute('SELECT * FROM Students').fetchall()
#     conn.close()
#     return render_template('manage_students.html', students=students)

@app.route('/manage_students', methods=['GET', 'POST'])
def manage_students():
    conn = get_db_connection()
    if request.method == 'POST':
        email = request.form['email']
        if is_valid_email(email):
            student = conn.execute('SELECT * FROM Students WHERE Student_Email = ?', (email,)).fetchone()
            if student:
                students = [student]
                flash('Student found', 'success')
            else:
                students = []
                flash('Student does not exist. Please try again.', 'error')
        else:
            students = conn.execute('SELECT * FROM Students').fetchall()
            flash('Invalid email format. Please use 8 digits followed by @dut4life.ac.za', 'error')
    else:
        students = conn.execute('SELECT * FROM Students').fetchall()
    conn.close()
    return render_template('manage_students.html', students=students)


@app.route('/edit_student_profile/<email>', methods=['GET', 'POST'])
def edit_student_profile(email):
    conn = get_db_connection()
    if request.method == 'POST':
        name = request.form['name']
        surname = request.form['surname']
        faculty = request.form['faculty']

        if not name or not surname or not faculty:
            flash('All fields are required', 'error')
        else:
            # Map faculty ID to full faculty name
            faculty_names = {
                'ACCINF': 'Accounting and Informatics',
                'ENGBET': 'Engineering and the Built Environment',
                'ARTDES': 'Arts and Design',
                'MANSCI': 'Management Sciences',
                'APPSCI': 'Applied Sciences',
                'HLTSCI': 'Health Sciences'
            }
            full_faculty_name = faculty_names.get(faculty, faculty)

            conn.execute(
                'UPDATE Students SET Name = ?, Surname = ?, Faculty_ID = ?, Faculty_Name = ? WHERE Student_Email = ?',
                (name, surname, faculty, full_faculty_name, email))
            conn.commit()
            flash('Student profile updated successfully', 'success')
            return redirect(url_for('manage_students'))

    student = conn.execute('SELECT * FROM Students WHERE Student_Email = ?', (email,)).fetchone()
    conn.close()

    if student:
        return render_template('edit_student_profile.html', student=student)
    else:
        flash('Student not found', 'error')
        return redirect(url_for('manage_students'))


@app.route('/manage_parents')
def manage_parents():
    return render_template('manage_parents.html')


@app.route('/search_parent', methods=['POST'])
def search_parent():
    email = request.form['email']
    if not re.match(r'^[\w.-]+@gmail\.com$', email):
        return jsonify({'error': 'Invalid email format'})

    conn = sqlite3.connect('CampusGuardianDB.db')
    c = conn.cursor()
    c.execute("SELECT * FROM Parents WHERE Email_Address = ?", (email,))
    parent = c.fetchone()
    conn.close()

    if parent:
        return jsonify({
            'name': parent[1],
            'surname': parent[2],
            'id_number': parent[3],
            'contact_number': parent[4],
            'relationship': parent[5],
            'childs_name': parent[6],
            'childs_email': parent[7],
            'password': parent[8]
        })
    else:
        return jsonify({'error': 'Parent not found'})


@app.route('/check_student', methods=['POST'])
def check_student():
    email = request.form['email']
    conn = sqlite3.connect('CampusGuardianDB.db')
    c = conn.cursor()
    c.execute("SELECT * FROM Students WHERE Student_Email = ?", (email,))
    student = c.fetchone()
    conn.close()

    if student:
        return jsonify({'exists': True})
    else:
        return jsonify({'exists': False})


@app.route('/update_profile', methods=['POST'])
def update_profile():
    data = request.form
    conn = sqlite3.connect('CampusGuardianDB.db')
    c = conn.cursor()
    c.execute('''UPDATE Parents SET Name=?, Surname=?, Contact_Number=?, 
                 Relationship=?, Child_Name=?, Child_Student_Email=? WHERE Email_Address=?''',
              (data['name'], data['surname'], data['contact_number'],
               data['relationship'], data['childs_name'], data['childs_email'],
               data['email']))
    conn.commit()
    conn.close()
    return jsonify({'success': True})


# Run the application
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
