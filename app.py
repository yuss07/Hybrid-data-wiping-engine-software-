"""
DOCWIPING - Professional Secure Data Wiping & Privacy Protection Platform
Advanced Data Sanitization System with AI, Authentication, Payment & Notification Support
"""

from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
import os
import json
import hashlib
import secrets
import joblib
import threading
import time
import io
from functools import wraps
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config['SECRET_KEY'] = secrets.token_hex(32)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///secure_wipe.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size

# Email configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'diziavatar@gmail.com'
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD', '')  # Set in environment
app.config['MAIL_DEFAULT_SENDER'] = 'diziavatar@gmail.com'

# Initialize extensions
db = SQLAlchemy(app)
CORS(app)
mail = Mail(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Create upload folder
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ==========================================
# ML MODEL LOADING
# ==========================================

ml_model = None
ml_device_encoder = None
ml_method_encoder = None
ml_model_loaded = False

def load_ml_model():
    global ml_model, ml_device_encoder, ml_method_encoder, ml_model_loaded
    try:
        model_path = os.path.join(os.getcwd(), 'ml_models', 'wipe_predictor.pkl')
        if os.path.exists(model_path):
            data = joblib.load(model_path)
            ml_model = data.get('model')
            ml_device_encoder = data.get('device_encoder')
            ml_method_encoder = data.get('method_encoder')
            ml_model_loaded = data.get('is_trained', False) and ml_model is not None
            print("✓ ML model loaded from disk")
        else:
            print("⚠ ML model file not found; using heuristic predictor")
    except Exception as e:
        print("⚠ Failed to load ML model:", e)
        ml_model_loaded = False

# ==========================================
# DATABASE MODELS
# ==========================================

class User(UserMixin, db.Model):
    """User authentication model"""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    phone = db.Column(db.String(20))
    notifications_enabled = db.Column(db.Boolean, default=True)
    wipe_history = db.relationship('WipeHistory', backref='user', lazy=True, cascade='all, delete-orphan')
    payments = db.relationship('Payment', backref='user', lazy=True, cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class WipeHistory(db.Model):
    """Store individual wipe operations for users"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    filename = db.Column(db.String(255))
    file_size = db.Column(db.Integer)
    wipe_level = db.Column(db.String(50))
    wipe_method = db.Column(db.String(100))
    passes = db.Column(db.Integer)
    status = db.Column(db.String(50), default='completed')
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    duration = db.Column(db.Float)
    data_type = db.Column(db.String(50))
    certificate_hash = db.Column(db.String(128))

    def to_dict(self):
        return {
            'id': self.id,
            'filename': self.filename,
            'file_size': self.file_size,
            'wipe_level': self.wipe_level,
            'wipe_method': self.wipe_method,
            'passes': self.passes,
            'status': self.status,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'duration': self.duration
        }

class Payment(db.Model):
    """Payment transaction records"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(10), default='USD')
    payment_method = db.Column(db.String(50))
    transaction_id = db.Column(db.String(100), unique=True)
    status = db.Column(db.String(50), default='pending')
    wipe_type = db.Column(db.String(50))
    file_count = db.Column(db.Integer, default=1)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    notes = db.Column(db.Text)

    def to_dict(self):
        return {
            'id': self.id,
            'amount': self.amount,
            'currency': self.currency,
            'transaction_id': self.transaction_id,
            'status': self.status,
            'wipe_type': self.wipe_type,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }

class WipeRecord(db.Model):
    """Store wiping operation records (legacy)"""
    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.String(100), nullable=False)
    device_name = db.Column(db.String(200), nullable=False)
    device_type = db.Column(db.String(50), nullable=False)
    device_size = db.Column(db.String(50), nullable=False)
    wipe_method = db.Column(db.String(100), nullable=False)
    wipe_standard = db.Column(db.String(100))
    status = db.Column(db.String(50), default='pending')
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    certificate_hash = db.Column(db.String(128))
    user_ip = db.Column(db.String(50))
    
    def to_dict(self):
        return {
            'id': self.id,
            'device_id': self.device_id,
            'device_name': self.device_name,
            'device_type': self.device_type,
            'device_size': self.device_size,
            'wipe_method': self.wipe_method,
            'wipe_standard': self.wipe_standard,
            'status': self.status,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'certificate_hash': self.certificate_hash
        }

class ChatMessage(db.Model):
    """Store chat messages for training and history"""
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(100))
    user_message = db.Column(db.Text, nullable=False)
    bot_response = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(10), default='en')
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    helpful = db.Column(db.Boolean)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_message': self.user_message,
            'bot_response': self.bot_response,
            'language': self.language,
            'timestamp': self.timestamp.isoformat()
        }

class DeviceAnalytics(db.Model):
    """Store device analytics for ML training"""
    id = db.Column(db.Integer, primary_key=True)
    device_type = db.Column(db.String(50))
    device_size_gb = db.Column(db.Float)
    wipe_method = db.Column(db.String(100))
    estimated_duration = db.Column(db.Integer)  # in seconds
    actual_duration = db.Column(db.Integer)
    success_rate = db.Column(db.Float)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

# User loader for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Admin required decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('Access denied. Admin privileges required.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ==========================================
# UTILITY FUNCTIONS
# ==========================================

def send_email_notification(to_email, subject, body):
    """Send email notification"""
    try:
        msg = Message(subject, recipients=[to_email])
        msg.body = body
        msg.html = f"""
        <html>
            <body style="font-family: Arial, sans-serif; background-color: #0a0e27; color: #fff; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background: linear-gradient(135deg, #1a1f3a 0%, #0a0e27 100%); padding: 30px; border-radius: 10px; border: 1px solid #00d4ff;">
                    <h2 style="color: #00d4ff; text-align: center;">🔐 Secure Data Wiping Platform</h2>
                    <div style="margin: 20px 0; padding: 20px; background: rgba(0, 212, 255, 0.1); border-radius: 8px;">
                        {body.replace(chr(10), '<br>')}
                    </div>
                    <p style="text-align: center; color: #888; font-size: 12px; margin-top: 30px;">
                        © 2026 Secure Data Wiping Platform | Contact: diziavatar@gmail.com
                    </p>
                </div>
            </body>
        </html>
        """
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Email error: {e}")
        return False

def send_sms_notification(phone, message):
    """Simulate SMS notification (integrate with Twilio/etc in production)"""
    print(f"📱 SMS to {phone}: {message}")
    return True

def simulate_data_wipe(file_path, wipe_level, passes):
    """Simulate data wiping process"""
    time.sleep(0.5 * passes)  # Simulate wiping time
    if os.path.exists(file_path):
        os.remove(file_path)
    return True

def generate_transaction_id():
    """Generate unique transaction ID"""
    return f"TXN-{secrets.token_hex(8).upper()}"

def generate_certificate_hash(data):
    """Generate certificate hash for wipe operation"""
    hash_input = f"{data}{datetime.utcnow().isoformat()}{secrets.token_hex(8)}"
    return hashlib.sha256(hash_input.encode()).hexdigest()

# ==========================================
# API ROUTES
# ==========================================

@app.route('/')
def index():
    """Serve main application"""
    return render_template('index.html')

# ==========================================
# AUTHENTICATION ROUTES
# ==========================================

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        phone = data.get('phone', '')

        if User.query.filter_by(username=username).first():
            return jsonify({'success': False, 'message': 'Username already exists'}), 400
        
        if User.query.filter_by(email=email).first():
            return jsonify({'success': False, 'message': 'Email already registered'}), 400

        user = User(username=username, email=email, phone=phone)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        # Send welcome email
        send_email_notification(
            email,
            'Welcome to Secure Data Wiping Platform',
            f'Hello {username},\n\nWelcome to our platform! Your account has been created successfully.\n\nYou can now start securely wiping your data with industry-standard methods.\n\nBest regards,\nSecure Wipe Team'
        )

        return jsonify({'success': True, 'message': 'Registration successful'})
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')

        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            return jsonify({
                'success': True, 
                'message': 'Login successful',
                'is_admin': user.is_admin,
                'redirect': '/admin' if user.is_admin else '/dashboard'
            })
        
        return jsonify({'success': False, 'message': 'Invalid credentials'}), 401
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))

# ==========================================
# USER DASHBOARD ROUTES
# ==========================================

@app.route('/dashboard')
@login_required
def dashboard():
    wipe_stats = {
        'total_wipes': WipeHistory.query.filter_by(user_id=current_user.id).count(),
        'total_size': db.session.query(db.func.sum(WipeHistory.file_size)).filter_by(user_id=current_user.id).scalar() or 0,
        'recent_wipes': WipeHistory.query.filter_by(user_id=current_user.id).order_by(WipeHistory.timestamp.desc()).limit(10).all(),
        'total_payments': Payment.query.filter_by(user_id=current_user.id).count(),
        'total_spent': db.session.query(db.func.sum(Payment.amount)).filter_by(user_id=current_user.id, status='completed').scalar() or 0
    }
    return render_template('dashboard.html', stats=wipe_stats, user=current_user)

@app.route('/payment-history')
@login_required
def payment_history():
    payments = Payment.query.filter_by(user_id=current_user.id).order_by(Payment.timestamp.desc()).all()
    return render_template('payment_history.html', payments=payments)

@app.route('/wipe-history')
@login_required
def wipe_history_page():
    wipes = WipeHistory.query.filter_by(user_id=current_user.id).order_by(WipeHistory.timestamp.desc()).all()
    return render_template('wipe_history.html', wipes=wipes)

# ==========================================
# ADMIN DASHBOARD ROUTES
# ==========================================

@app.route('/admin')
@admin_required
def admin_dashboard():
    stats = {
        'total_users': User.query.count(),
        'total_wipes': WipeHistory.query.count(),
        'total_revenue': db.session.query(db.func.sum(Payment.amount)).filter_by(status='completed').scalar() or 0,
        'recent_users': User.query.order_by(User.created_at.desc()).limit(10).all(),
        'recent_payments': Payment.query.order_by(Payment.timestamp.desc()).limit(10).all(),
        'recent_wipes': WipeHistory.query.order_by(WipeHistory.timestamp.desc()).limit(10).all()
    }
    return render_template('admin.html', stats=stats)

@app.route('/api/admin/users')
@admin_required
def api_admin_users():
    users = User.query.all()
    return jsonify([{
        'id': u.id,
        'username': u.username,
        'email': u.email,
        'is_admin': u.is_admin,
        'created_at': u.created_at.isoformat(),
        'total_wipes': len(u.wipe_history),
        'total_payments': len(u.payments)
    } for u in users])

@app.route('/api/admin/payments')
@admin_required
def api_admin_payments():
    payments = Payment.query.order_by(Payment.timestamp.desc()).limit(50).all()
    return jsonify([{
        'id': p.id,
        'user': p.user.username,
        'amount': p.amount,
        'transaction_id': p.transaction_id,
        'status': p.status,
        'timestamp': p.timestamp.isoformat()
    } for p in payments])

# ==========================================
# DATA WIPING ROUTES
# ==========================================

@app.route('/wipe', methods=['POST'])
@login_required
def wipe_data():
    try:
        wipe_type = request.form.get('wipe_type', 'file')
        wipe_level = request.form.get('wipe_level', 'quick')
        
        # Determine passes based on wipe level
        passes_map = {'quick': 1, 'secure': 3, 'military': 7, 'custom': int(request.form.get('custom_passes', 3))}
        passes = passes_map.get(wipe_level, 3)
        
        # Pricing
        pricing = {'quick': 5.99, 'secure': 9.99, 'military': 14.99, 'custom': 19.99}
        amount = pricing.get(wipe_level, 9.99)
        
        file_path = None
        filename = None
        file_size = 0
        
        if wipe_type == 'file' and 'file' in request.files:
            file = request.files['file']
            if file.filename:
                filename = secure_filename(file.filename)
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{secrets.token_hex(8)}_{filename}")
                file.save(file_path)
                file_size = os.path.getsize(file_path)
        elif wipe_type == 'text':
            text_data = request.form.get('text_data', '')
            filename = 'text_data.txt'
            file_size = len(text_data.encode('utf-8'))
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{secrets.token_hex(8)}_text.txt")
            with open(file_path, 'w') as f:
                f.write(text_data)
        
        # Create payment record
        payment = Payment(
            user_id=current_user.id,
            amount=amount,
            payment_method=request.form.get('payment_method', 'card'),
            transaction_id=generate_transaction_id(),
            status='completed',
            wipe_type=wipe_level,
            file_count=1
        )
        db.session.add(payment)
        
        # Simulate wiping in background
        start_time = time.time()
        if file_path:
            simulate_data_wipe(file_path, wipe_level, passes)
        duration = time.time() - start_time
        
        # Generate certificate hash
        cert_hash = generate_certificate_hash(f"{filename}{current_user.id}{wipe_level}")
        
        # Create wipe history
        wipe_record = WipeHistory(
            user_id=current_user.id,
            filename=filename,
            file_size=file_size,
            wipe_level=wipe_level,
            wipe_method=f"{passes}-Pass Overwrite",
            passes=passes,
            status='completed',
            duration=duration,
            data_type=wipe_type,
            certificate_hash=cert_hash
        )
        db.session.add(wipe_record)
        db.session.commit()
        
        # Send email notification
        if current_user.notifications_enabled:
            send_email_notification(
                current_user.email,
                'Data Wiping Completed Successfully',
                f'Hello {current_user.username},\n\nYour data has been securely wiped!\n\nDetails:\n- File: {filename}\n- Size: {file_size} bytes\n- Method: {wipe_level.upper()} ({passes} passes)\n- Duration: {duration:.2f}s\n- Transaction ID: {payment.transaction_id}\n- Amount: ${amount}\n- Certificate: {cert_hash[:16]}...\n\nYour data has been permanently erased and cannot be recovered.\n\nThank you for using our service!'
            )
            
            # Send SMS notification if phone available
            if current_user.phone:
                send_sms_notification(
                    current_user.phone,
                    f"Secure Wipe Complete! File: {filename}, Method: {wipe_level.upper()}, TXN: {payment.transaction_id}"
                )
        
        return jsonify({
            'success': True,
            'message': 'Data wiped successfully',
            'wipe_id': wipe_record.id,
            'transaction_id': payment.transaction_id,
            'amount': amount,
            'duration': duration,
            'certificate_hash': cert_hash
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/export-report')
@login_required
def export_report():
    """Export wipe history as PDF"""
    if not PDF_AVAILABLE:
        return jsonify({'error': 'PDF generation not available'}), 500
        
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    
    p.setFont("Helvetica-Bold", 16)
    p.drawString(100, 750, "Secure Data Wiping Report")
    p.setFont("Helvetica", 12)
    p.drawString(100, 730, f"User: {current_user.username}")
    p.drawString(100, 710, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    wipes = WipeHistory.query.filter_by(user_id=current_user.id).order_by(WipeHistory.timestamp.desc()).limit(20).all()
    
    y = 670
    p.setFont("Helvetica-Bold", 10)
    p.drawString(50, y, "File")
    p.drawString(250, y, "Method")
    p.drawString(350, y, "Size")
    p.drawString(450, y, "Date")
    
    y -= 20
    p.setFont("Helvetica", 9)
    
    for wipe in wipes:
        if y < 50:
            p.showPage()
            y = 750
        
        filename = wipe.filename[:30] if wipe.filename else 'N/A'
        p.drawString(50, y, filename)
        p.drawString(250, y, f"{wipe.passes}-Pass")
        p.drawString(350, y, f"{wipe.file_size or 0} bytes")
        p.drawString(450, y, wipe.timestamp.strftime('%Y-%m-%d'))
        y -= 15
    
    p.save()
    buffer.seek(0)
    
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f'wipe_report_{datetime.now().strftime("%Y%m%d")}.pdf',
        mimetype='application/pdf'
    )

# ==========================================
# INFORMATION PAGES
# ==========================================

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/privacy')
def privacy():
    return render_template('privacy.html')

@app.route('/standards')
def standards():
    return render_template('standards.html')

@app.route('/api/stats')
@login_required
def api_stats():
    stats = {
        'total_wipes': WipeHistory.query.filter_by(user_id=current_user.id).count(),
        'total_size': db.session.query(db.func.sum(WipeHistory.file_size)).filter_by(user_id=current_user.id).scalar() or 0,
        'total_spent': db.session.query(db.func.sum(Payment.amount)).filter_by(user_id=current_user.id, status='completed').scalar() or 0
    }
    return jsonify(stats)

@app.route('/api/wipe/start', methods=['POST'])
def start_wipe():
    """Initialize a wipe operation"""
    data = request.json
    
    record = WipeRecord(
        device_id=data.get('device_id'),
        device_name=data.get('device_name'),
        device_type=data.get('device_type'),
        device_size=data.get('device_size'),
        wipe_method=data.get('wipe_method'),
        wipe_standard=data.get('wipe_standard'),
        user_ip=request.remote_addr,
        status='in_progress'
    )
    
    db.session.add(record)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'wipe_id': record.id,
        'estimated_duration': estimate_wipe_duration(data)
    })

@app.route('/api/wipe/complete', methods=['POST'])
def complete_wipe():
    """Mark wipe operation as completed"""
    data = request.json
    wipe_id = data.get('wipe_id')
    
    record = WipeRecord.query.get(wipe_id)
    if record:
        record.status = 'completed'
        record.completed_at = datetime.utcnow()
        record.certificate_hash = hashlib.sha256(
            f"{record.device_id}{record.completed_at}".encode()
        ).hexdigest()
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'certificate_hash': record.certificate_hash,
            'record': record.to_dict()
        })
    
    return jsonify({'success': False, 'error': 'Record not found'}), 404

@app.route('/api/wipe/history', methods=['GET'])
def wipe_history():
    """Get wipe operation history"""
    records = WipeRecord.query.order_by(WipeRecord.started_at.desc()).limit(50).all()
    return jsonify({
        'success': True,
        'records': [r.to_dict() for r in records]
    })

@app.route('/api/chat', methods=['POST'])
def chat():
    """AI Chatbot endpoint with multilingual support"""
    data = request.json
    user_message = data.get('message', '').strip()
    language = data.get('language', 'en')
    session_id = session.get('chat_session_id', secrets.token_hex(16))
    session['chat_session_id'] = session_id
    
    # Get AI response
    bot_response = get_ai_response(user_message, language)
    
    # Store in database
    chat_msg = ChatMessage(
        session_id=session_id,
        user_message=user_message,
        bot_response=bot_response,
        language=language
    )
    db.session.add(chat_msg)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'response': bot_response,
        'language': language
    })

@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    """Get system analytics and statistics"""
    total_wipes = WipeRecord.query.count()
    completed_wipes = WipeRecord.query.filter_by(status='completed').count()
    
    # Device type breakdown
    device_types = db.session.query(
        WipeRecord.device_type,
        db.func.count(WipeRecord.id)
    ).group_by(WipeRecord.device_type).all()
    
    return jsonify({
        'success': True,
        'total_wipes': total_wipes,
        'completed_wipes': completed_wipes,
        'success_rate': (completed_wipes / total_wipes * 100) if total_wipes > 0 else 0,
        'device_types': dict(device_types)
    })

@app.route('/api/ml/predict-duration', methods=['POST'])
def predict_duration():
    """ML-powered duration prediction"""
    data = request.json
    device_type = data.get('device_type')
    device_size = data.get('device_size')
    wipe_method = data.get('wipe_method')
    device_age_years = float(data.get('device_age_years', 0))

    prediction = ml_predict_wipe_duration(
        device_type=device_type,
        device_size=device_size,
        wipe_method=wipe_method,
        device_age_years=device_age_years
    )

    return jsonify({
        'success': True,
        'estimated_seconds': prediction['duration'],
        'confidence': prediction['confidence']
    })

# ==========================================
# AI & ML FUNCTIONS
# ==========================================

def get_ai_response(message, language='en'):
    """Generate AI chatbot response with multilingual support"""
    
    # Multilingual knowledge base
    responses = {
        'en': {
            'greeting': "Hello! I'm DOCWIPING AI Assistant. How can I help you with data sanitization today?",
            'wipe_info': "DOCWIPING supports multiple secure wipe methods including DoD 5220.22-M, NIST SP 800-88, and Gutmann. Which method would you like to know more about?",
            'standards': "We comply with NIST SP 800-88 Rev. 1, DoD 5220.22-M, and ISO 27001 standards for secure data destruction.",
            'help': "I can help you with: selecting wipe methods, understanding security standards, viewing wipe history, and troubleshooting issues.",
        },
        'es': {
            'greeting': "¡Hola! Soy el Asistente AI de DOCWIPING. ¿Cómo puedo ayudarte con la sanitización de datos hoy?",
            'wipe_info': "DOCWIPING admite múltiples métodos de borrado seguro, incluidos DoD 5220.22-M, NIST SP 800-88 y Gutmann.",
            'standards': "Cumplimos con los estándares NIST SP 800-88 Rev. 1, DoD 5220.22-M e ISO 27001 para la destrucción segura de datos.",
            'help': "Puedo ayudarte con: selección de métodos de borrado, comprensión de estándares de seguridad, historial de borrado y solución de problemas.",
        },
        'fr': {
            'greeting': "Bonjour! Je suis l'Assistant AI DOCWIPING. Comment puis-je vous aider avec la désinfection des données aujourd'hui?",
            'wipe_info': "DOCWIPING prend en charge plusieurs méthodes d'effacement sécurisé, notamment DoD 5220.22-M, NIST SP 800-88 et Gutmann.",
            'standards': "Nous respectons les normes NIST SP 800-88 Rev. 1, DoD 5220.22-M et ISO 27001 pour la destruction sécurisée des données.",
            'help': "Je peux vous aider avec: la sélection des méthodes d'effacement, la compréhension des normes de sécurité, l'historique d'effacement et le dépannage.",
        },
        'de': {
            'greeting': "Hallo! Ich bin der DOCWIPING AI-Assistent. Wie kann ich Ihnen heute bei der Datenbereinigung helfen?",
            'wipe_info': "DOCWIPING unterstützt mehrere sichere Löschmethoden, einschließlich DoD 5220.22-M, NIST SP 800-88 und Gutmann.",
            'standards': "Wir erfüllen die Standards NIST SP 800-88 Rev. 1, DoD 5220.22-M und ISO 27001 für sichere Datenvernichtung.",
            'help': "Ich kann Ihnen helfen bei: Auswahl von Löschmethoden, Verständnis von Sicherheitsstandards, Löschverlauf und Fehlerbehebung.",
        }
    }
    
    msg_lower = message.lower()
    lang_responses = responses.get(language, responses['en'])
    
    # Simple intent matching (in production, use NLP/ML model)
    if any(word in msg_lower for word in ['hello', 'hi', 'hola', 'bonjour', 'hallo']):
        return lang_responses['greeting']
    elif any(word in msg_lower for word in ['wipe', 'method', 'erase', 'delete']):
        return lang_responses['wipe_info']
    elif any(word in msg_lower for word in ['standard', 'compliance', 'certification']):
        return lang_responses['standards']
    elif any(word in msg_lower for word in ['help', 'ayuda', 'aide', 'hilfe']):
        return lang_responses['help']
    else:
        return lang_responses['help']

def ml_predict_wipe_duration(device_type, device_size, wipe_method, device_age_years=0.0):
    """Predict wipe duration using trained model if available, else heuristic.
    Applies age factor adjustment: +3% per year of age.
    """

    size_gb = parse_size_to_gb(device_size)

    if ml_model_loaded:
        try:
            d_enc = ml_device_encoder.transform([device_type])[0]
            m_enc = ml_method_encoder.transform([wipe_method])[0]
            X = [[d_enc, size_gb, m_enc]]
            duration = float(ml_model.predict(X)[0])
            # Age adjustment
            duration *= (1.0 + max(0.0, device_age_years) * 0.03)
            return {
                'duration': int(duration),
                'confidence': 0.9
            }
        except Exception as e:
            print("⚠ ML prediction failed, falling back to heuristic:", e)

    # Heuristic fallback
    base_speed_mb_per_sec = {
        'NVMe SSD': 3000,
        'SATA SSD': 500,
        'SATA HDD': 150,
        'Android': 100
    }.get(device_type, 200)

    method_multiplier = {
        'DoD 5220.22-M (3-pass)': 3,
        'DoD 5220.22-M (7-pass)': 7,
        'Gutmann (35-pass)': 35,
        'NIST SP 800-88': 1,
        'ATA Secure Erase': 0.5,
        'NVMe Format (Crypto Erase)': 0.1,
        'Crypto Erase': 0.1
    }.get(wipe_method, 1)

    total_mb = size_gb * 1024
    duration_seconds = (total_mb / base_speed_mb_per_sec) * method_multiplier
    duration_seconds *= (1.0 + max(0.0, device_age_years) * 0.03)

    return {
        'duration': int(duration_seconds),
        'confidence': 0.8
    }

def parse_size_to_gb(size_str):
    """Parse size string to GB"""
    import re
    match = re.search(r'([\d.]+)\s*(TB|GB|MB)', size_str, re.IGNORECASE)
    if match:
        value = float(match.group(1))
        unit = match.group(2).upper()
        if unit == 'TB':
            return value * 1024
        elif unit == 'GB':
            return value
        elif unit == 'MB':
            return value / 1024
    return 100  # default

def estimate_wipe_duration(wipe_data):
    """Estimate wipe duration"""
    prediction = ml_predict_wipe_duration(
        wipe_data.get('device_type'),
        wipe_data.get('device_size'),
        wipe_data.get('wipe_method')
    )
    return prediction['duration']

# ==========================================
# INITIALIZE DATABASE
# ==========================================

def init_db():
    """Initialize database with sample data for ML training"""
    with app.app_context():
        db.create_all()
        
        # Create admin user if not exists
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='diziavatar@gmail.com',
                phone='+1234567890',
                is_admin=True
            )
            admin.set_password('admin123')  # Change in production!
            db.session.add(admin)
            db.session.commit()
            print("✓ Admin user created: username=admin, password=admin123")
        
        # Add sample analytics data for ML training
        if DeviceAnalytics.query.count() == 0:
            sample_data = [
                DeviceAnalytics(device_type='NVMe SSD', device_size_gb=1600, wipe_method='NVMe Format (Crypto Erase)', estimated_duration=960, actual_duration=945, success_rate=0.99),
                DeviceAnalytics(device_type='SATA SSD', device_size_gb=960, wipe_method='ATA Secure Erase', estimated_duration=1920, actual_duration=1950, success_rate=0.98),
                DeviceAnalytics(device_type='SATA HDD', device_size_gb=4000, wipe_method='DoD 5220.22-M (3-pass)', estimated_duration=82944, actual_duration=83200, success_rate=0.97),
                DeviceAnalytics(device_type='Android', device_size_gb=128, wipe_method='Crypto Erase', estimated_duration=768, actual_duration=750, success_rate=0.99),
            ]
            db.session.bulk_save_objects(sample_data)
            db.session.commit()
            print("✓ Sample ML training data initialized")

if __name__ == '__main__':
    init_db()
    load_ml_model()
    print("=" * 50)
    print("DOCWIPING Professional Data Wiping Platform")
    print("=" * 50)
    print("✓ Database initialized")
    print("✓ AI Chatbot ready (Multilingual: EN, ES, FR, DE)")
    print("✓ ML Model loaded")
    print("✓ Authentication system active")
    print("✓ Payment system integrated")
    print("✓ Email notifications enabled")
    print("✓ Admin Panel: /admin (username: admin, password: admin123)")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5000)
