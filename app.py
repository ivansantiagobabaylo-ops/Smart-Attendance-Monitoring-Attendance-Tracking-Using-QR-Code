from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import qrcode
import io
import base64

app = Flask(__name__)
app.secret_key = 'super_secret_key'


app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/eduscan_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False)

class StudentProfile(db.Model):
    __tablename__ = 'student_profiles'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    full_name = db.Column(db.String(100))
    course = db.Column(db.String(100)) 
    section = db.Column(db.String(50))  
    gender = db.Column(db.String(20))
    date_of_birth = db.Column(db.String(50))
    place_of_birth = db.Column(db.String(200))
    citizenship = db.Column(db.String(50))
    religion = db.Column(db.String(50))
    student_mobile = db.Column(db.String(20))
    facebook_name = db.Column(db.String(100))
    facebook_link = db.Column(db.String(200))
    student_id_number = db.Column(db.String(50))
    mother_name = db.Column(db.String(100))
    guardian_name = db.Column(db.String(100))
    bio = db.Column(db.Text)

class Attendance(db.Model):
    __tablename__ = 'my_attendance' 
    id = db.Column(db.Integer, primary_key=True)
    student_email = db.Column(db.String(100)) 
    student_name = db.Column(db.String(100))
    student_id_number = db.Column(db.String(50))
    section = db.Column(db.String(50)) 
    date = db.Column(db.DateTime, default=db.func.current_timestamp())
    status = db.Column(db.String(100), default="Present")



@app.route('/')
def index():
    return render_template('index.html')


@app.route('/rfid_scan', methods=['POST'])
def rfid_scan():
    data = request.json
    uid = data.get('uid')
    
    if not uid:
        return jsonify({"status": "error", "message": "No UID provided"}), 400

    try:
        today = datetime.now().date()
        
        
        student = StudentProfile.query.filter_by(student_id_number=uid).first()
        student_email = None
        if student:
            user = User.query.get(student.user_id)
            student_email = user.email if user else None

        
        existing = Attendance.query.filter(
            db.func.date(Attendance.date) == today,
            ((Attendance.student_id_number == uid) | (Attendance.student_email == student_email if student_email else False))
        ).first()

        if existing:
            return jsonify({"status": "notice", "message": "Already scanned today"}), 200

        if student:
            new_attendance = Attendance(
                student_email=student_email or "N/A",
                student_name=student.full_name,
                student_id_number=uid,
                section=student.section,
                status="Present (RFID Scan)"
            )
        else:
            new_attendance = Attendance(
                student_email="Unknown",
                student_name="Unknown RFID Tag",
                student_id_number=uid,
                section="N/A",
                status="Present (Unregistered RFID)"
            )

        db.session.add(new_attendance)
        db.session.commit()
        return jsonify({"status": "success", "message": f"Logged: {uid}"}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    user = User.query.filter_by(email=data['email']).first()
    if user and user.password == data['password']:
        session['user_id'] = user.id
        session['email'] = user.email
        session['role'] = user.role
        return jsonify({"status": "success", "role": user.role})
    return jsonify({"status": "error", "message": "Invalid Credentials"}), 401

@app.route('/register', methods=['POST'])
def register():
    data = request.json
    email = data.get('email')
    password = data.get('password')
    role = data.get('role', 'student')

    if User.query.filter_by(email=email).first():
        return jsonify({"status": "error", "message": "Email already registered"}), 400

    try:
        new_user = User(email=email, password=password, role=role)
        db.session.add(new_user)
        db.session.commit()
        return jsonify({"status": "success", "message": "Account created! You can now login."})
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/forgot_password', methods=['POST'])
def forgot_password():
    data = request.json
    email = data.get('email')
    user = User.query.filter_by(email=email).first()
    if user:
        return jsonify({"status": "success", "message": "Password reset instructions sent to your email."})
    return jsonify({"status": "error", "message": "Email not found."}), 404

@app.route('/student_dashboard')
def student_dashboard():
    if session.get('role') != 'student':
        return redirect(url_for('index'))
    records = Attendance.query.filter_by(student_email=session['email']).all()
    return render_template('students.html', records=records, segment='dashboard')

@app.route('/teacher_dashboard')
def teacher_dashboard():
    if session.get('role') != 'teacher':
        return redirect(url_for('index'))
    all_records = Attendance.query.order_by(Attendance.date.desc()).all()
    return render_template('teachers.html', records=all_records) 

@app.route('/update_attendance_status', methods=['POST'])
@app.route('/edit_attendance', methods=['POST']) 
def update_attendance_status():
    data = request.get_json()
    record_id = data.get('id')
    new_status = data.get('status')
    try:
        record = Attendance.query.get(record_id)
        if record:
            record.status = new_status
            db.session.commit()
            return jsonify({'status': 'success', 'success': True})
        return jsonify({'status': 'error', 'success': False, 'message': 'Record not found'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'status': 'error', 'success': False, 'message': str(e)})

@app.route('/delete_attendance', methods=['POST'])
def delete_attendance():
    if session.get('role') != 'teacher':
        return jsonify({"status": "error", "message": "Unauthorized"}), 403
    data = request.get_json()
    record_id = data.get('id')
    try:
        record = Attendance.query.get(record_id)
        if record:
            db.session.delete(record)
            db.session.commit()
            return jsonify({"status": "success"})
        return jsonify({"status": "error", "message": "Record not found"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)})

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    user_data = db.session.query(User, StudentProfile).outerjoin(
        StudentProfile, User.id == StudentProfile.user_id
    ).filter(User.id == session['user_id']).first()
    return render_template('students.html', data=user_data, segment='profile')

@app.route('/update_profile', methods=['POST'])
def update_profile():
    if 'user_id' not in session:
        return jsonify({"status": "error", "message": "Unauthorized"}), 401
    user_id = session['user_id']
    profile = StudentProfile.query.filter_by(user_id=user_id).first()
    if not profile:
        profile = StudentProfile(user_id=user_id)
        db.session.add(profile)
    profile.student_id_number = request.form.get('student_id_number') 
    profile.full_name = request.form.get('full_name')
    profile.course = request.form.get('course')
    profile.section = request.form.get('section')
    profile.gender = request.form.get('gender')
    profile.date_of_birth = request.form.get('date_of_birth')
    profile.place_of_birth = request.form.get('place_of_birth')
    profile.citizenship = request.form.get('citizenship')
    profile.religion = request.form.get('religion')
    profile.student_mobile = request.form.get('student_mobile')
    profile.facebook_name = request.form.get('facebook_name')
    profile.facebook_link = request.form.get('facebook_link')
    profile.mother_name = request.form.get('mother_name')
    profile.guardian_name = request.form.get('guardian_name')
    try:
        db.session.commit()
        return jsonify({"status": "success"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/attendance_form')
def attendance_form():
    return render_template('external_attendance.html')

@app.route('/submit_external_attendance', methods=['POST'])
def submit_external_attendance():
    full_name = request.form.get('full_name')
    section = request.form.get('section') 
    student_id = request.form.get('student_id')
    student_email = request.form.get('student_email')
    today = datetime.now().date()
    
    
    existing = Attendance.query.filter(
        db.func.date(Attendance.date) == today,
        ((Attendance.student_email == student_email) | (Attendance.student_id_number == student_id))
    ).first()

    if existing:
        return "<h1>Notice</h1><p>Attendance already submitted for today.</p><a href='/attendance_form'>Go Back</a>"
    status_str = f"Present (Manual)"
    try:
        new_attendance = Attendance(
            student_email=student_email, 
            student_name=full_name, 
            student_id_number=student_id, 
            section=section, 
            date=datetime.now(), 
            status=status_str
        )
        db.session.add(new_attendance)
        db.session.commit()
        return "<h1>Success</h1><p>Attendance Recorded Successfully.</p>"
    except Exception as e:
        db.session.rollback()
        return f"<h1>Error</h1><p>{str(e)}</p>", 500


@app.route('/scan/<email>')
def scan_qr_attendance(email):
    try:
        today = datetime.now().date()
        
        
        student_data = db.session.query(StudentProfile).join(User).filter(User.email == email).first()
        id_num = student_data.student_id_number if student_data else "N/A"

        
        existing = Attendance.query.filter(
            db.func.date(Attendance.date) == today,
            ((Attendance.student_email == email) | (Attendance.student_id_number == id_num if id_num != "N/A" else False))
        ).first()

        if existing:
            return "<h1>Notice</h1><p>Attendance for this student was already scanned today.</p>"
        
        sec = "N/A"
        if student_data:
            display_name = student_data.full_name or email
            sec = student_data.section or "N/A" 
            status_str = "Present (QR Scan)"
        else:
            status_str = "Present (QR Scan)"
            display_name = email

        new_attendance = Attendance(
            student_email=email, student_name=display_name, 
            student_id_number=id_num, section=sec, 
            date=datetime.now(), status=status_str
        )
        db.session.add(new_attendance)
        db.session.commit()
        return f"<h1>Success</h1><p>Attendance logged for {display_name}.</p>"
    except Exception as e:
        db.session.rollback()
        return f"<h1>Error</h1><p>{str(e)}</p>", 500

@app.route('/get_qr')
def get_qr():
    if 'email' not in session:
        return "Unauthorized", 401
    student_email = session['email']
    server_address = request.host 
    data = f"http://{server_address}/scan/{student_email}"
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf)
    img_base64 = base64.b64encode(buf.getvalue()).decode('utf-8')
    return jsonify({"qr_code": img_base64})

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5000, debug=True)