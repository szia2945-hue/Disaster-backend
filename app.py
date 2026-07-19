import os
import sys
import io
import uuid
import requests
import qrcode
import geocoder
from flask import (
    Flask, render_template, request,
    jsonify, send_from_directory, send_file,
    session, redirect, url_for
)
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from datetime import datetime, UTC
from functools import wraps
import re
import secrets
import string

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from qr_generator import generate_qr, get_local_ip
from ai_analysis import cascade_predict
from sensor_data import (
    analyze_sensors, get_sensor_readings,
    analyze_weather_for_storm
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alert_module

load_dotenv()

SEVERITY_MAP = {
    "Critical": "National Disaster",
    "High":     "Emergency",
    "Medium":   "Risk",
    "Low":      "Warning"
}

# ============================================================
# CONFIRM-BEFORE-SEND ALERT FEATURE
# ============================================================
# When the AI flags a disaster with confidence >= CONFIRM_THRESHOLD,
# we no longer fire SMS/Email immediately. Instead we stash the alert
# in `pending_alerts` and wait for a human to hit Confirm or Reject
# on the dashboard. Only /confirm-alert/<id> actually calls
# send_authority_alerts() — /reject-alert/<id> just cancels it.
CONFIRM_THRESHOLD = 70  # percent confidence required to even queue an alert

# In-memory store: alert_id -> alert payload + status ("pending"/"confirmed"/"rejected")
# NOTE: this resets if the Flask process restarts. For production you'd
# persist this in MongoDB/SQL instead — for the FYP demo an in-memory
# dict keeps things simple and dependency-free.
pending_alerts = {}


# ============================================================
# GET REAL LOCATION — IP Based
# ============================================================
def get_real_location():
    """
    Returns real city/location based on current IP address.
    Works anywhere in Pakistan automatically!
    """
    try:
        # Method 1 — ipapi.co (most accurate)
        resp = requests.get(
            "https://ipapi.co/json/",
            timeout=5
        )
        if resp.status_code == 200:
            data = resp.json()
            city    = data.get("city", "Pakistan")
            region  = data.get("region", "")
            country = data.get("country_name", "Pakistan")
            lat     = data.get("latitude",  30.3753)
            lng     = data.get("longitude", 69.3451)
            return {
                "lat":      lat,
                "lng":      lng,
                "city":     city,
                "region":   region,
                "country":  country,
                "display":  f"{city}, {region}, {country}"
            }
    except Exception:
        pass

    try:
        # Method 2 — geocoder fallback
        g = geocoder.ip('me')
        if g.ok:
            return {
                "lat":     g.latlng[0],
                "lng":     g.latlng[1],
                "city":    g.city    or "Pakistan",
                "region":  g.state   or "",
                "country": g.country or "Pakistan",
                "display": f"{g.city}, {g.state}, Pakistan"
            }
    except Exception:
        pass

    # Default fallback
    return {
        "lat":     30.3753,
        "lng":     69.3451,
        "city":    "Pakistan",
        "region":  "",
        "country": "Pakistan",
        "display": "Pakistan"
    }


# ============================================================
# MongoDB
# ============================================================
try:
    from pymongo import MongoClient
    mongo_client      = MongoClient(os.getenv("MONGO_URI"))
    mongo_db          = mongo_client["disaster_response"]
    alerts_collection = mongo_db["alerts"]
    print("✅ MongoDB connected!")
except Exception as e:
    print(f"⚠️ MongoDB not connected: {e}")
    mongo_db          = None
    alerts_collection = None

# ============================================================
# Firebase
# ============================================================
try:
    import firebase_admin
    from firebase_admin import credentials, db
    cred = credentials.Certificate("firebase-key.json")
    firebase_admin.initialize_app(cred, {
        'databaseURL': (
            'https://disaster-response-system-5c6c3'
            '-default-rtdb.firebaseio.com/'
        )
    })
    print("✅ Firebase connected!")
except Exception as e:
    print(f"⚠️ Firebase not connected: {e}")
    firebase_admin = None

# ============================================================
# scikit-learn
# ============================================================
try:
    import sklearn
    print("✅ scikit-learn ready!")
except ImportError:
    print("⚠️ Installing scikit-learn...")
    os.system(f"{sys.executable} -m pip install scikit-learn")

# ============================================================
# Flask App
# ============================================================
app = Flask(__name__)
app.config['UPLOAD_FOLDER']       = 'uploads'
app.config['MAX_CONTENT_LENGTH']  = 16 * 1024 * 1024
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# --- Auth config ---
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'change-this-to-a-random-secret-key-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# --- Secure session cookies ---
# SESSION_COOKIE_SECURE controls whether the login cookie requires HTTPS.
# Default is off, so login works over plain http:// (local network, LAN IP,
# localhost testing). Set SESSION_COOKIE_SECURE=true in your .env once this
# is deployed behind real HTTPS, for stronger protection.
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = os.getenv('SESSION_COOKIE_SECURE', 'false').lower() == 'true'
app.config['PERMANENT_SESSION_LIFETIME'] = 60 * 60 * 8  # 8 hours

from flask_sqlalchemy import SQLAlchemy
db_sql = SQLAlchemy(app)

# --- Rate limiting (protects login/signup from brute force, /predict from abuse) ---
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per hour"],
    storage_uri="memory://"
)

ALLOWED_EXTENSIONS = {
    'jpg', 'jpeg', 'png', 'webp', 'bmp',
    'gif', 'tiff', 'tif', 'ico', 'jfif', 'pjpeg', 'pjp'
}

def allowed_file(filename):
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# ============================================================
# AUTH — User model, routes, and login-required decorator
# ============================================================

ROLES = ["Admin", "NDMA", "Rescue 1122", "Public User"]
ADMIN_ROLES = ["Admin"]                         # full system control
STAFF_ROLES = ["Admin", "NDMA", "Rescue 1122"]  # can access /admin tooling

class User(db_sql.Model):
    id = db_sql.Column(db_sql.Integer, primary_key=True)
    name = db_sql.Column(db_sql.String(120), nullable=False)
    email = db_sql.Column(db_sql.String(120), unique=True, nullable=False)
    password_hash = db_sql.Column(db_sql.String(255), nullable=False)
    role = db_sql.Column(db_sql.String(30), nullable=False, default="Public User")
    active = db_sql.Column(db_sql.Boolean, default=True)
    created_at = db_sql.Column(db_sql.DateTime, default=datetime.utcnow)
    last_login = db_sql.Column(db_sql.DateTime, nullable=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class RescueTeam(db_sql.Model):
    id = db_sql.Column(db_sql.Integer, primary_key=True)
    name = db_sql.Column(db_sql.String(120), nullable=False)
    area = db_sql.Column(db_sql.String(120), nullable=False)
    members_count = db_sql.Column(db_sql.Integer, default=0)
    contact = db_sql.Column(db_sql.String(60))
    status = db_sql.Column(db_sql.String(20), default="Available")  # Available / Deployed / Off-duty
    created_at = db_sql.Column(db_sql.DateTime, default=datetime.utcnow)


AUTHORITY_TYPES = ["Disaster Management Authority", "Rescue Services", "Police", "Hospital", "Army", "Media"]

class Authority(db_sql.Model):
    """Real-world contacts that get SMS/email alerts when a disaster is
    confirmed. Configurable from the admin panel instead of hardcoded,
    matching the proposal's 'Authorities Alerted' requirement."""
    id = db_sql.Column(db_sql.Integer, primary_key=True)
    name = db_sql.Column(db_sql.String(150), nullable=False)
    type = db_sql.Column(db_sql.String(50), nullable=False)  # one of AUTHORITY_TYPES
    role = db_sql.Column(db_sql.String(200))                  # short description, e.g. "Overall coordination"
    phone = db_sql.Column(db_sql.String(30))
    email = db_sql.Column(db_sql.String(120))
    active = db_sql.Column(db_sql.Boolean, default=True)
    created_at = db_sql.Column(db_sql.DateTime, default=datetime.utcnow)


class Notification(db_sql.Model):
    id = db_sql.Column(db_sql.Integer, primary_key=True)
    title = db_sql.Column(db_sql.String(200), nullable=False)
    message = db_sql.Column(db_sql.Text, nullable=False)
    severity = db_sql.Column(db_sql.String(20), default="Info")  # Info / Warning / Critical
    created_by = db_sql.Column(db_sql.String(120))
    created_at = db_sql.Column(db_sql.DateTime, default=datetime.utcnow)


class AuditLog(db_sql.Model):
    id = db_sql.Column(db_sql.Integer, primary_key=True)
    user_email = db_sql.Column(db_sql.String(120))
    action = db_sql.Column(db_sql.String(200), nullable=False)
    details = db_sql.Column(db_sql.Text)
    ip_address = db_sql.Column(db_sql.String(50))
    timestamp = db_sql.Column(db_sql.DateTime, default=datetime.utcnow)


class PredictionRecord(db_sql.Model):
    id = db_sql.Column(db_sql.Integer, primary_key=True)
    label = db_sql.Column(db_sql.String(100))
    confidence = db_sql.Column(db_sql.Float)
    is_disaster = db_sql.Column(db_sql.Boolean, default=False)
    severity = db_sql.Column(db_sql.String(30))
    location = db_sql.Column(db_sql.String(200))
    image_path = db_sql.Column(db_sql.String(300))
    timestamp = db_sql.Column(db_sql.DateTime, default=datetime.utcnow)


with app.app_context():
    db_sql.create_all()


def log_action(action, details=""):
    """Writes an audit log entry. Safe to call even if nobody is logged in."""
    try:
        user = current_user()
        entry = AuditLog(
            user_email=user.email if user else "anonymous",
            action=action,
            details=details,
            ip_address=request.remote_addr
        )
        db_sql.session.add(entry)
        db_sql.session.commit()
    except Exception as e:
        print(f"⚠️ audit log failed: {e}")


EMAIL_RE = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')

def is_valid_email(email):
    return bool(EMAIL_RE.match(email or ''))

def current_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    return User.query.get(user_id)

def get_csrf_token():
    """One CSRF token per browser session, used for all state-changing requests."""
    if '_csrf_token' not in session:
        session['_csrf_token'] = secrets.token_hex(16)
    return session['_csrf_token']


@app.context_processor
def inject_csrf_token():
    return {'csrf_token': get_csrf_token()}


def csrf_protect(view_func):
    """Requires a matching X-CSRF-Token header on state-changing requests.
    Login/signup are intentionally exempt — there's no session to protect yet,
    and they're already rate-limited against abuse."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        sent = request.headers.get('X-CSRF-Token', '')
        expected = session.get('_csrf_token', '')
        if not expected or not secrets.compare_digest(sent, expected):
            return jsonify({'error': 'Invalid or missing security token. Please refresh the page.'}), 403
        return view_func(*args, **kwargs)
    return wrapped


def login_required(view_func):
    """Protects a route — redirects to /login if nobody is signed in."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        user = current_user()
        if not user:
            return redirect(url_for('login_page'))
        if not user.active:
            session.pop('user_id', None)
            return redirect(url_for('login_page'))
        return view_func(*args, **kwargs)
    return wrapped


def role_required(*allowed_roles):
    """Protects a route to specific roles. Usage: @role_required('Admin', 'NDMA')"""
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            user = current_user()
            if not user:
                return redirect(url_for('login_page'))
            if not user.active or user.role not in allowed_roles:
                return jsonify({'error': 'You do not have permission to access this.'}), 403
            return view_func(*args, **kwargs)
        return wrapped
    return decorator


@app.route('/login')
def login_page():
    user = current_user()
    if user:
        return redirect(url_for('admin_home') if user.role in STAFF_ROLES else url_for('dashboard'))
    return render_template('login.html')


@app.route('/api/signup', methods=['POST'])
@limiter.limit("10 per hour")
def api_signup():
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''

    if not name or len(name) > 120:
        return jsonify({'error': 'Enter your name.'}), 400
    if not is_valid_email(email) or len(email) > 120:
        return jsonify({'error': 'Enter a valid email address.'}), 400
    if len(password) < 8 or len(password) > 200:
        return jsonify({'error': 'Use at least 8 characters.'}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'An account with that email already exists.'}), 409

    # Bootstrap: the very first account created becomes Admin automatically.
    # Every account after that is a Public User by default — an Admin must
    # promote staff (NDMA / Rescue 1122) from the User Management screen.
    is_first_user = User.query.count() == 0
    user = User(name=name, email=email, role="Admin" if is_first_user else "Public User")
    user.set_password(password)
    db_sql.session.add(user)
    db_sql.session.commit()

    session['user_id'] = user.id
    log_action("signup", f"New account created ({user.role})")
    return jsonify({'name': user.name, 'email': user.email, 'role': user.role}), 201


@app.route('/api/login', methods=['POST'])
@limiter.limit("8 per minute")
def api_login():
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''

    if not is_valid_email(email) or not password:
        return jsonify({'error': 'Enter a valid email and password.'}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({'error': 'Incorrect email or password.'}), 401
    if not user.active:
        return jsonify({'error': 'This account has been deactivated.'}), 403

    user.last_login = datetime.utcnow()
    db_sql.session.commit()

    session['user_id'] = user.id
    log_action("login", "User logged in")
    return jsonify({'name': user.name, 'email': user.email, 'role': user.role}), 200


@app.route('/api/forgot-password', methods=['POST'])
@limiter.limit("5 per hour")
def api_forgot_password():
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip().lower()

    if not is_valid_email(email):
        return jsonify({'error': 'Enter a valid email address.'}), 400

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({'ok': True, 'message': 'If that email exists, a new password has been sent.'})

    alphabet = string.ascii_letters + string.digits
    new_password = ''.join(secrets.choice(alphabet) for _ in range(10))

    user.set_password(new_password)
    db_sql.session.commit()

    try:
        alert_module.send_email(
            user.email,
            "🔑 Your Password Has Been Reset",
            f"Hello {user.name},\n\nYour new password is: {new_password}\n\nPlease log in and change it immediately.\n\nIf you didn't request this, contact support immediately."
        )
    except Exception as e:
        print(f"⚠️ Could not send reset email: {e}")
        return jsonify({'error': 'Could not send email. Try again later.'}), 500

    log_action("password_reset", f"Password reset for {user.email}")
    return jsonify({'ok': True, 'message': 'If that email exists, a new password has been sent.'})


@app.route('/api/logout', methods=['POST'])
@csrf_protect
def api_logout():
    log_action("logout", "User logged out")
    session.pop('user_id', None)
    return jsonify({'ok': True}), 200


@app.route('/api/me')
def api_me():
    user = current_user()
    if not user:
        return jsonify({'user': None}), 200
    return jsonify({'user': {'name': user.name, 'email': user.email, 'role': user.role}}), 200


# ============================================================
# SEND ALERTS — with real location
# ============================================================
def send_authority_alerts(
    disaster_type, severity_key,
    severity_display, info, location
):
    if not info:
        return

    # Prevent duplicate alerts within the last 10 minutes for the same city & disaster
    if alerts_collection is not None:
        try:
            from datetime import timedelta
            ten_minutes_ago = datetime.now(UTC) - timedelta(minutes=10)
            duplicate = alerts_collection.find_one({
                "disaster": disaster_type,
                "city": location.get("city", "Pakistan"),
                "timestamp": {"$gte": ten_minutes_ago}
            })
            if duplicate:
                print(f"⚠️ Duplicate alert for {disaster_type} in {location.get('city')} detected. Skipping notifications.")
                return
        except Exception as e:
            print(f"⚠️ Duplicate alert check failed: {e}")

    authorities = info.get("authorities", [])
    impact      = info.get("impact", {})
    icon        = info.get("icon", "🚨")
    name        = info.get("name", disaster_type)

    # Real location display
    loc_display = location.get("display", "Pakistan")
    lat         = location.get("lat",  30.3753)
    lng         = location.get("lng",  69.3451)

    message = (
        f"{icon} DISASTER ALERT — {name}\n"
        f"Severity: {severity_display}\n"
        f"Affected Radius: "
        f"{impact.get('affected_radius', 'Unknown')}\n"
        f"Est. Displaced: "
        f"{impact.get('estimated_displaced', 'Unknown')}\n"
        f"Help Needed: "
        f"{', '.join(impact.get('help_needed', []))}\n"
        f"📍 Location: {loc_display}\n"
        f"🗺️ GPS: {lat:.4f}, {lng:.4f}\n"
        f"⏰ Time: "
        f"{datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')}\n"
        f"Immediate response required!"
    )

    subject = (
        f"{icon} {severity_display}: {name} detected "
        f"in {location.get('city', 'Pakistan')} "
        f"— Immediate Action Required"
    )

    # Admin SMS + Email
    alert_module.send_sms("+923074352525", message)
    alert_module.send_email(
        "szia2945@gmail.com", subject, message
    )

    # Authority alerts — print for the hardcoded, AI-supplied list (kept as-is)
    if severity_key in ("Critical", "High"):
        for auth in authorities:
            print(
                f"📢 Alerting {auth['name']} "
                f"({auth['number']}): {auth['role']}"
            )

    # Real, admin-managed authorities (Admin Panel → Authorities) — these
    # actually receive SMS/email, not just a console log.
    try:
        active_authorities = Authority.query.filter_by(active=True).all()
        for auth in active_authorities:
            if auth.phone:
                try:
                    alert_module.send_sms(auth.phone, message)
                except Exception as e:
                    print(f"⚠️ Could not SMS {auth.name}: {e}")
            if auth.email:
                try:
                    alert_module.send_email(auth.email, subject, message)
                except Exception as e:
                    print(f"⚠️ Could not email {auth.name}: {e}")
    except Exception as e:
        print(f"⚠️ Authority lookup failed: {e}")


# ============================================================
# PWA
# ============================================================
@app.errorhandler(429)
def ratelimit_handler(e):
    return jsonify({'error': 'Too many requests. Please wait a moment and try again.'}), 429


@app.route('/service-worker.js')
def service_worker():
    response = send_from_directory('.', 'sw.js')
    response.headers['Service-Worker-Allowed'] = '/'
    response.headers['Cache-Control']          = 'no-cache'
    return response

@app.route('/manifest.json')
def manifest():
    response = send_from_directory('static', 'manifest.json')
    response.headers['Content-Type'] = 'application/manifest+json'
    return response

@app.after_request
def add_headers(response):
    response.headers['ngrok-skip-browser-warning'] = 'true'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    return response


# ============================================================
# QR CODE
# ============================================================
@app.route('/qr')
def qr_page():
    ip, url = generate_qr(port=5000)
    return render_template('qr.html', ip=ip, url=url)

@app.route('/qr-image')
def qr_image():
    ip  = get_local_ip()
    url = f"http://{ip}:5000"
    qr  = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(
        fill_color="#e94560",
        back_color="#0a0a14"
    )
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return send_file(buf, mimetype='image/png')


# ============================================================
# MAIN PAGES
# ============================================================
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/detect')
def detect():
    return render_template('detect.html')

@app.route('/emergency')
def emergency():
    return render_template('emergency.html')

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', user=current_user())


# ============================================================
# ADMIN PANEL — role-gated management console
# ============================================================

@app.route('/admin')
@role_required(*STAFF_ROLES)
def admin_home():
    user = current_user()
    total_users = User.query.count()
    total_teams = RescueTeam.query.count()
    try:
        total_alerts = alerts_collection.count_documents({}) if alerts_collection is not None else 0
    except Exception:
        total_alerts = 0
    total_notifications = Notification.query.count()
    return render_template(
        'admin/overview.html', user=user,
        total_users=total_users, total_teams=total_teams,
        total_alerts=total_alerts, total_notifications=total_notifications
    )


# ---- User management (Admin only) ----

@app.route('/admin/users')
@role_required(*ADMIN_ROLES)
def admin_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', user=current_user(), users=users, roles=ROLES)


@app.route('/api/admin/users/<int:user_id>/role', methods=['POST'])
@role_required(*ADMIN_ROLES)
@csrf_protect
def api_update_user_role(user_id):
    data = request.get_json(silent=True) or {}
    new_role = data.get('role')
    if new_role not in ROLES:
        return jsonify({'error': 'Invalid role.'}), 400
    target = User.query.get_or_404(user_id)
    old_role = target.role
    target.role = new_role
    db_sql.session.commit()
    log_action("role_change", f"{target.email}: {old_role} → {new_role}")
    return jsonify({'ok': True})


@app.route('/api/admin/users/<int:user_id>/toggle-active', methods=['POST'])
@role_required(*ADMIN_ROLES)
@csrf_protect
def api_toggle_user_active(user_id):
    target = User.query.get_or_404(user_id)
    if target.id == current_user().id:
        return jsonify({'error': "You can't deactivate your own account."}), 400
    target.active = not target.active
    db_sql.session.commit()
    log_action("user_toggle_active", f"{target.email}: active={target.active}")
    return jsonify({'ok': True, 'active': target.active})


# ---- Rescue team management ----

@app.route('/admin/teams')
@role_required(*STAFF_ROLES)
def admin_teams():
    teams = RescueTeam.query.order_by(RescueTeam.created_at.desc()).all()
    return render_template('admin/teams.html', user=current_user(), teams=teams)


@app.route('/api/admin/teams', methods=['POST'])
@role_required(*STAFF_ROLES)
@csrf_protect
def api_create_team():
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    area = (data.get('area') or '').strip()
    if not name or not area:
        return jsonify({'error': 'Team name and area are required.'}), 400
    team = RescueTeam(
        name=name, area=area,
        members_count=int(data.get('members_count') or 0),
        contact=data.get('contact', ''),
        status=data.get('status', 'Available')
    )
    db_sql.session.add(team)
    db_sql.session.commit()
    log_action("team_created", f"{team.name} ({team.area})")
    return jsonify({'ok': True, 'id': team.id}), 201


@app.route('/api/admin/teams/<int:team_id>/status', methods=['POST'])
@role_required(*STAFF_ROLES)
@csrf_protect
def api_update_team_status(team_id):
    data = request.get_json(silent=True) or {}
    status = data.get('status')
    if status not in ('Available', 'Deployed', 'Off-duty'):
        return jsonify({'error': 'Invalid status.'}), 400
    team = RescueTeam.query.get_or_404(team_id)
    team.status = status
    db_sql.session.commit()
    log_action("team_status_change", f"{team.name} → {status}")
    return jsonify({'ok': True})


@app.route('/api/admin/teams/<int:team_id>', methods=['DELETE'])
@role_required(*STAFF_ROLES)
@csrf_protect
def api_delete_team(team_id):
    team = RescueTeam.query.get_or_404(team_id)
    db_sql.session.delete(team)
    db_sql.session.commit()
    log_action("team_deleted", team.name)
    return jsonify({'ok': True})


# ---- Authorities management (who gets alerted on confirmed disasters) ----

@app.route('/admin/authorities')
@role_required(*STAFF_ROLES)
def admin_authorities():
    authorities = Authority.query.order_by(Authority.created_at.desc()).all()
    return render_template('admin/authorities.html', user=current_user(),
                            authorities=authorities, authority_types=AUTHORITY_TYPES)


@app.route('/api/admin/authorities', methods=['POST'])
@role_required(*STAFF_ROLES)
@csrf_protect
def api_create_authority():
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    auth_type = data.get('type', '')
    phone = (data.get('phone') or '').strip()
    email = (data.get('email') or '').strip()

    if not name:
        return jsonify({'error': 'Authority name is required.'}), 400
    if auth_type not in AUTHORITY_TYPES:
        return jsonify({'error': 'Invalid authority type.'}), 400
    if not phone and not email:
        return jsonify({'error': 'Provide at least a phone number or an email.'}), 400

    authority = Authority(
        name=name, type=auth_type,
        role=data.get('role', ''),
        phone=phone, email=email
    )
    db_sql.session.add(authority)
    db_sql.session.commit()
    log_action("authority_created", f"{authority.name} ({authority.type})")
    return jsonify({'ok': True, 'id': authority.id}), 201


@app.route('/api/admin/authorities/<int:authority_id>/toggle-active', methods=['POST'])
@role_required(*STAFF_ROLES)
@csrf_protect
def api_toggle_authority_active(authority_id):
    authority = Authority.query.get_or_404(authority_id)
    authority.active = not authority.active
    db_sql.session.commit()
    log_action("authority_toggle_active", f"{authority.name}: active={authority.active}")
    return jsonify({'ok': True, 'active': authority.active})


@app.route('/api/admin/authorities/<int:authority_id>', methods=['DELETE'])
@role_required(*STAFF_ROLES)
@csrf_protect
def api_delete_authority(authority_id):
    authority = Authority.query.get_or_404(authority_id)
    db_sql.session.delete(authority)
    db_sql.session.commit()
    log_action("authority_deleted", authority.name)
    return jsonify({'ok': True})


# ---- Notification center ----

@app.route('/admin/notifications')
@role_required(*STAFF_ROLES)
def admin_notifications():
    notifications = Notification.query.order_by(Notification.created_at.desc()).limit(100).all()
    return render_template('admin/notifications.html', user=current_user(), notifications=notifications)


@app.route('/api/admin/notifications', methods=['POST'])
@role_required(*STAFF_ROLES)
@csrf_protect
def api_create_notification():
    data = request.get_json(silent=True) or {}
    title = (data.get('title') or '').strip()
    message = (data.get('message') or '').strip()
    severity = data.get('severity', 'Info')
    if not title or not message:
        return jsonify({'error': 'Title and message are required.'}), 400
    note = Notification(
        title=title, message=message, severity=severity,
        created_by=current_user().email
    )
    db_sql.session.add(note)
    db_sql.session.commit()
    log_action("notification_broadcast", title)
    return jsonify({'ok': True, 'id': note.id}), 201


@app.route('/api/notifications/recent')
@login_required
def api_recent_notifications():
    """Lightweight feed any logged-in user can poll for the bell icon."""
    notes = Notification.query.order_by(Notification.created_at.desc()).limit(10).all()
    return jsonify([{
        'id': n.id, 'title': n.title, 'message': n.message,
        'severity': n.severity,
        'timestamp': n.created_at.strftime('%Y-%m-%d %H:%M')
    } for n in notes])


# ---- Disaster history (from MongoDB alerts, paginated) ----

@app.route('/admin/history')
@role_required(*STAFF_ROLES)
def admin_history():
    return render_template('admin/history.html', user=current_user())


@app.route('/api/admin/history-data')
@role_required(*STAFF_ROLES)
def api_history_data():
    if alerts_collection is None:
        return jsonify({'items': [], 'total': 0})
    try:
        page = int(request.args.get('page', 1))
        per_page = 20
        skip = (page - 1) * per_page
        total = alerts_collection.count_documents({})
        items = list(
            alerts_collection.find()
            .sort("timestamp", -1)
            .skip(skip).limit(per_page)
        )
        for it in items:
            it["_id"] = str(it["_id"])
            if isinstance(it.get("timestamp"), datetime):
                it["timestamp"] = it["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
        return jsonify({'items': items, 'total': total, 'page': page, 'per_page': per_page})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ---- Analytics ----

@app.route('/admin/analytics')
@role_required(*STAFF_ROLES)
def admin_analytics():
    return render_template('admin/analytics.html', user=current_user())


@app.route('/api/admin/analytics-data')
@role_required(*STAFF_ROLES)
def api_analytics_data():
    if alerts_collection is None:
        return jsonify({'by_severity': {}, 'by_type': {}, 'by_day': {}})
    try:
        alerts = list(alerts_collection.find())
        by_severity, by_type, by_day = {}, {}, {}
        for a in alerts:
            sev = a.get('severity', 'Unknown')
            by_severity[sev] = by_severity.get(sev, 0) + 1
            typ = a.get('disaster', 'Unknown')
            by_type[typ] = by_type.get(typ, 0) + 1
            ts = a.get('timestamp')
            day = ts.strftime('%Y-%m-%d') if isinstance(ts, datetime) else 'Unknown'
            by_day[day] = by_day.get(day, 0) + 1
        return jsonify({'by_severity': by_severity, 'by_type': by_type, 'by_day': by_day})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ---- AI prediction history ----

@app.route('/admin/predictions')
@role_required(*STAFF_ROLES)
def admin_predictions():
    records = PredictionRecord.query.order_by(PredictionRecord.timestamp.desc()).limit(100).all()
    return render_template('admin/predictions.html', user=current_user(), records=records)


# ---- Weather forecasting (wraps existing /storm-check) ----

@app.route('/admin/weather')
@role_required(*STAFF_ROLES)
def admin_weather():
    return render_template('admin/weather.html', user=current_user())


# ---- Satellite monitoring (wraps existing /satellite-data) ----

@app.route('/admin/satellite-monitor')
@role_required(*STAFF_ROLES)
def admin_satellite_monitor():
    return render_template('admin/satellite_monitor.html', user=current_user())


# ---- Image gallery (uploaded disaster images) ----

@app.route('/admin/gallery')
@role_required(*STAFF_ROLES)
def admin_gallery():
    upload_dir = app.config['UPLOAD_FOLDER']
    files = []
    try:
        for fname in sorted(os.listdir(upload_dir), reverse=True)[:60]:
            if allowed_file(fname):
                files.append(fname)
    except Exception:
        pass
    return render_template('admin/gallery.html', user=current_user(), files=files)


@app.route('/uploads/<path:filename>')
@login_required
def serve_upload(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


# ---- Audit logs (Admin only) ----

@app.route('/admin/audit-logs')
@role_required(*ADMIN_ROLES)
def admin_audit_logs():
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(200).all()
    return render_template('admin/audit_logs.html', user=current_user(), logs=logs)


# ---- Reports: PDF / Excel export ----

@app.route('/admin/reports')
@role_required(*STAFF_ROLES)
def admin_reports():
    return render_template('admin/reports.html', user=current_user())


@app.route('/admin/reports/pdf')
@role_required(*STAFF_ROLES)
def report_pdf():
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    try:
        alerts = list(alerts_collection.find().sort("timestamp", -1).limit(200)) if alerts_collection is not None else []
    except Exception:
        alerts = []

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph("Disaster Response System — Alert Report", styles['Title']),
        Paragraph(f"Generated: {datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')}", styles['Normal']),
        Spacer(1, 0.5 * cm),
    ]

    table_data = [["Disaster", "Severity", "Location", "Displaced", "Timestamp"]]
    for a in alerts:
        ts = a.get("timestamp")
        ts_str = ts.strftime("%Y-%m-%d %H:%M") if isinstance(ts, datetime) else str(ts or '')
        table_data.append([
            str(a.get("disaster", "N/A")),
            str(a.get("severity", "N/A")),
            str(a.get("affected_area", "N/A"))[:30],
            str(a.get("estimated_displaced", "N/A")),
            ts_str
        ])

    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e94560')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
    ]))
    elements.append(table)
    doc.build(elements)
    buf.seek(0)

    log_action("report_export", "PDF report generated")
    return send_file(buf, mimetype='application/pdf', as_attachment=True,
                      download_name=f'disaster_report_{datetime.now(UTC).strftime("%Y%m%d_%H%M")}.pdf')


@app.route('/admin/reports/excel')
@role_required(*STAFF_ROLES)
def report_excel():
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    try:
        alerts = list(alerts_collection.find().sort("timestamp", -1).limit(500)) if alerts_collection is not None else []
    except Exception:
        alerts = []

    wb = Workbook()
    ws = wb.active
    ws.title = "Alerts"

    headers = ["Disaster", "Severity", "City", "Affected Area", "Radius", "Displaced", "Authorities Alerted", "Timestamp"]
    ws.append(headers)
    header_fill = PatternFill(start_color="E94560", end_color="E94560", fill_type="solid")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill

    for a in alerts:
        ts = a.get("timestamp")
        ts_str = ts.strftime("%Y-%m-%d %H:%M:%S") if isinstance(ts, datetime) else str(ts or '')
        ws.append([
            a.get("disaster", "N/A"),
            a.get("severity", "N/A"),
            a.get("city", "N/A"),
            a.get("affected_area", "N/A"),
            a.get("affected_radius", "N/A"),
            a.get("estimated_displaced", "N/A"),
            ", ".join(a.get("authorities_alerted", [])),
            ts_str
        ])

    for col in ws.columns:
        max_len = max(len(str(c.value)) if c.value else 0 for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 40)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    log_action("report_export", "Excel report generated")
    return send_file(buf, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                      as_attachment=True,
                      download_name=f'disaster_report_{datetime.now(UTC).strftime("%Y%m%d_%H%M")}.xlsx')

@app.route('/sensors')
def sensors_page():
    return render_template('sensors.html')

@app.route('/storm')
def storm_page():
    return render_template('storm.html')

@app.route('/nearby')
def nearby():
    return render_template('nearby.html')

@app.route('/offline')
def offline():
    return render_template('offline.html')

@app.route('/fristaid')
def first_aid():
   return render_template('firstaid.html')

# Satellite routes
try:
    from satellite import get_satellite_data

    @app.route('/satellite')
    def satellite_page():
        return render_template('satellite.html')

    @app.route('/satellite-data')
    def satellite_data():
        try:
            data = get_satellite_data()
            return jsonify(data)
        except Exception as e:
            return jsonify({
                "error":       str(e),
                "fires":       [],
                "earthquakes": [],
                "floods":      [],
                "cyclones":    [],
                "disasters":   [],
                "total":       0
            }), 500

    print("✅ Satellite routes registered!")
except ImportError:
    print("⚠️ satellite.py not found — skipping")


# ============================================================
# AI PREDICTION — with real location
# ============================================================
@app.route('/predict', methods=['POST'])
@limiter.limit("20 per hour")
def predict():
    if 'image' not in request.files:
        return jsonify({'error': 'No image uploaded'}), 400

    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    if not allowed_file(file.filename):
        return jsonify({'error': 'Only jpg, jpeg, png allowed'}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(
        app.config['UPLOAD_FOLDER'], filename
    )
    file.save(filepath)

    try:
        # Get real location automatically
        location = get_real_location()
        print(
            f"📍 Location detected: "
            f"{location['display']}"
        )

        result = cascade_predict(filepath)

        top_label   = result["label"]
        confidence  = result["score"]
        is_disaster = result["is_disaster"]
        info        = result.get("disaster_info")

        # Log every prediction (disaster or not) for the AI prediction history screen
        try:
            record = PredictionRecord(
                label=top_label,
                confidence=round(confidence, 2),
                is_disaster=is_disaster,
                severity=result.get("severity_key", "N/A"),
                location=location.get("display", "Unknown"),
                image_path=filename
            )
            db_sql.session.add(record)
            db_sql.session.commit()
        except Exception as e:
            print(f"⚠️ prediction record save failed: {e}")

        if is_disaster and info and confidence >= CONFIRM_THRESHOLD:
            severity_key     = result.get(
                "severity_key", "Medium"
            )
            severity_display = SEVERITY_MAP.get(
                severity_key, severity_key
            )

            # 🔔 CONFIRM-BEFORE-SEND: queue the alert instead of sending it.
            # It only goes out once a human hits /confirm-alert/<id>.
            alert_id = uuid.uuid4().hex[:12]
            pending_alerts[alert_id] = {
                "id":                alert_id,
                "disaster_type":     top_label,
                "severity_key":      severity_key,
                "severity_display":  severity_display,
                "info":              info,
                "location":          location,
                "confidence":        round(confidence, 2),
                "image_path":        filename,
                "created_at":        datetime.now(UTC),
                "status":            "pending"
            }

            decision = {
                "disaster":              info["name"],
                "disaster_type":         top_label,
                "icon":                  info["icon"],
                "severity":              severity_key,
                "severity_display":      severity_display,
                "alert_needed":          True,
                "confirmation_required": True,
                "pending_alert_id":      alert_id,
                "confidence":            round(confidence, 2),
                "affected_radius":       info["affected_radius"],
                "estimated_displaced":   info["estimated_displaced"],
                "help_needed":           info["help_needed"],
                "authorities":           info["authorities"],
                "location":              location["display"],
                "city":                  location["city"],
                "lat":                   location["lat"],
                "lng":                   location["lng"]
            }

            return jsonify({
                'predictions':      [{
                    "label": top_label,
                    "score": confidence
                }],
                'decision':         decision,
                'caption':          (
                    f"{info['icon']} {info['name']} detected — "
                    f"awaiting human confirmation before alerting authorities."
                ),
                'response_text':    (
                    "⏳ Detection queued for confirmation. "
                    "No SMS/Email has been sent yet."
                ),
                'location':         location["display"],
                'pending_alert_id': alert_id
            })

        elif is_disaster and info:
            # Disaster-looking image but confidence is below the confirm
            # threshold — surface it to the user, but don't queue an alert
            # and don't notify anyone.
            severity_key     = result.get("severity_key", "Medium")
            severity_display = SEVERITY_MAP.get(severity_key, severity_key)

            decision = {
                "disaster":              info["name"],
                "disaster_type":         top_label,
                "icon":                  info["icon"],
                "severity":              severity_key,
                "severity_display":      severity_display,
                "alert_needed":          False,
                "confirmation_required": False,
                "confidence":            round(confidence, 2),
                "affected_radius":       info["affected_radius"],
                "estimated_displaced":   info["estimated_displaced"],
                "help_needed":           info["help_needed"],
                "authorities":           info["authorities"],
                "location":              location["display"],
                "city":                  location["city"],
                "lat":                   location["lat"],
                "lng":                   location["lng"]
            }

            return jsonify({
                'predictions':   [{
                    "label": top_label,
                    "score": confidence
                }],
                'decision':      decision,
                'caption':       (
                    f"⚠️ Possible {info['name']} detected, but confidence "
                    f"({confidence:.2f}%) is below the {CONFIRM_THRESHOLD}% "
                    f"threshold — no alert queued."
                ),
                'response_text': "Low-confidence detection. No authorities notified.",
                'location':      location["display"]
            })

        else:
            return jsonify({
                'predictions': [{
                    "label": "Normal (No Disaster)",
                    "score": confidence
                }],
                'decision': {
                    "disaster":            "Normal (No Disaster)",
                    "disaster_type":       "normal",
                    "icon":                "✅",
                    "severity":            "Low",
                    "severity_display":    "Safe",
                    "alert_needed":        False,
                    "confidence":          round(confidence, 2),
                    "affected_radius":     "N/A",
                    "estimated_displaced": "0",
                    "help_needed":         [],
                    "authorities":         [],
                    "location":            location["display"],
                    "city":                location["city"]
                },
                'caption': (
                    f"🟢 No disaster detected. "
                    f"Environment appears normal. "
                    f"(Confidence: {confidence:.2f}%)"
                ),
                'response_text': (
                    "✅ System on standby. "
                    "No emergency response required."
                ),
                'location': location["display"]
            })

    except Exception as e:
        return jsonify(
            {'error': f'AI analysis failed: {str(e)}'}
        ), 500


# ============================================================
# CONFIRM / REJECT PENDING ALERTS
# ============================================================
@app.route('/api/pending-alerts')
def api_pending_alerts():
    """Feed the homepage/dashboard polls to render Confirm/Reject cards."""
    items = []
    for aid, a in pending_alerts.items():
        if a['status'] == 'pending':
            items.append({
                'id':               aid,
                'disaster':         a['info']['name'],
                'disaster_type':    a['disaster_type'],
                'icon':             a['info']['icon'],
                'severity_display': a['severity_display'],
                'confidence':       a['confidence'],
                'location':         a['location']['display'],
                'created_at':       a['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            })
    items.sort(key=lambda x: x['created_at'], reverse=True)
    return jsonify(items)


# NOTE: these two routes actually trigger / cancel a real SMS+Email blast to
# NDMA / Rescue 1122 / Army etc. If you want only staff to be able to do
# that (recommended for a real deployment), uncomment the role_required
# line below on both routes — that requires the confirm/reject UI to live
# behind a login, e.g. on /dashboard instead of the public homepage.
#
# @role_required(*STAFF_ROLES)

@app.route('/confirm-alert/<alert_id>', methods=['POST'])
@limiter.limit("30 per hour")
def confirm_alert(alert_id):
    """Human confirms the AI's detection — THIS is what actually fires
    the SMS/Email to authorities via send_authority_alerts()."""
    alert = pending_alerts.get(alert_id)
    if not alert:
        return jsonify({'error': 'Alert not found or already handled.'}), 404
    if alert['status'] != 'pending':
        return jsonify({'error': f"Alert already {alert['status']}."}), 409

    info     = alert['info']
    location = alert['location']

    send_authority_alerts(
        alert['disaster_type'], alert['severity_key'],
        alert['severity_display'], info, location
    )

    if alerts_collection is not None:
        alert_data = {
            "disaster":            alert['disaster_type'],
            "severity":            alert['severity_display'],
            "timestamp":           datetime.now(UTC),
            "lat":                 location["lat"],
            "lng":                 location["lng"],
            "city":                location["city"],
            "region":              location["region"],
            "affected_area":       location["display"],
            "affected_radius":     info["affected_radius"],
            "estimated_displaced": info["estimated_displaced"],
            "help_needed":         info["help_needed"],
            "authorities_alerted": [a["name"] for a in info["authorities"]],
            "confirmed_by":        (current_user().email if current_user() else "anonymous")
        }
        try:
            alerts_collection.insert_one(alert_data)
            print("✅ Confirmed alert saved to MongoDB!")
        except Exception as e:
            print(f"⚠️ Could not save alert to MongoDB: {e}")

    alert['status'] = 'confirmed'
    log_action("alert_confirmed", f"{alert['disaster_type']} in {location.get('city')}")

    return jsonify({'ok': True, 'status': 'confirmed', 'message': '✅ Alert sent to authorities.'})


@app.route('/reject-alert/<alert_id>', methods=['POST'])
@limiter.limit("30 per hour")
def reject_alert(alert_id):
    """Human rejects the AI's detection — nothing is ever sent."""
    alert = pending_alerts.get(alert_id)
    if not alert:
        return jsonify({'error': 'Alert not found or already handled.'}), 404
    if alert['status'] != 'pending':
        return jsonify({'error': f"Alert already {alert['status']}."}), 409

    alert['status'] = 'rejected'
    log_action("alert_rejected", f"{alert['disaster_type']} in {alert['location'].get('city')}")

    return jsonify({'ok': True, 'status': 'rejected', 'message': '🚫 Alert cancelled — nothing was sent.'})


# ============================================================
# LOCATION API — Frontend se bhi location le sako
# ============================================================
@app.route('/get-location')
def get_location():
    """API to get current real location"""
    location = get_real_location()
    return jsonify(location)


# ============================================================
# SOS
# ============================================================
@app.route('/sos', methods=['POST'])
@limiter.limit("10 per hour")
def sos_alert():
    data     = request.get_json()
    message  = data.get('message', 'SOS Alert!')
    location = get_real_location()

    sos_message = (
        f"🆘 SOS EMERGENCY ALERT!\n"
        f"{message}\n"
        f"📍 Location: {location['display']}\n"
        f"🗺️ GPS: {location['lat']:.4f}, "
        f"{location['lng']:.4f}\n"
        f"⏰ Time: "
        f"{datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')}"
    )

    try:
        alert_module.send_sms("+923074352525", sos_message)
    except Exception:
        pass
    try:
        alert_module.send_email(
            "szia2945@gmail.com",
            f"🆘 SOS Alert from {location['city']}!",
            sos_message
        )
    except Exception:
        pass

    return jsonify({
        "status":   "sos_received",
        "message":  message,
        "location": location["display"]
    })


# ============================================================
# LOCATION TRACKING
# ============================================================
@app.route('/location-update', methods=['POST'])
def location_update():
    data = request.get_json()
    lat  = data.get('lat')
    lng  = data.get('lng')
    ts   = data.get('timestamp')

    if mongo_db is not None:
        try:
            mongo_db["location_tracking"].insert_one({
                "lat":       lat,
                "lng":       lng,
                "timestamp": ts,
                "source":    "emergency_page"
            })
        except Exception:
            pass

    return jsonify({
        "status": "location_saved",
        "lat": lat, "lng": lng
    })

@app.route('/get-location-history')
def get_location_history():
    if mongo_db is not None:
        try:
            locs = list(
                mongo_db["location_tracking"]
                .find().sort("timestamp", -1).limit(20)
            )
            for l in locs:
                l["_id"] = str(l["_id"])
            return jsonify(locs)
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    return jsonify([])


# ============================================================
# DASHBOARD DATA
# ============================================================
@app.route('/dashboard-data')
def dashboard_data():
    try:
        if alerts_collection is not None:
            alerts = list(
                alerts_collection.find()
                .sort("timestamp", -1).limit(10)
            )
            for alert in alerts:
                alert["_id"] = str(alert["_id"])
                if isinstance(
                    alert.get("timestamp"), datetime
                ):
                    alert["timestamp"] = alert[
                        "timestamp"
                    ].strftime("%Y-%m-%d %H:%M:%S")
            return jsonify(alerts)
        return jsonify([])
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============================================================
# SENSORS
# ============================================================
@app.route('/sensor-status')
def sensor_status():
    data     = get_sensor_readings()
    analysis = analyze_sensors(data)
    return jsonify({"readings": data, "analysis": analysis})


# ============================================================
# STORM / WEATHER
# ============================================================
@app.route('/storm-check')
def storm_check():
    try:
        # Get real city
        location = get_real_location()
        city     = location.get("city", "Rawalpindi")

        API_KEY = os.getenv("OPENWEATHER_API_KEY")
        url = (
            f"https://api.openweathermap.org"
            f"/data/2.5/weather"
            f"?q={city}&appid={API_KEY}&units=metric"
        )
        resp = requests.get(url)

        if resp.status_code == 200:
            data        = resp.json()
            wind_speed  = data.get(
                "wind", {}
            ).get("speed", 0)
            description = data.get(
                "weather", [{}]
            )[0].get("description", "")
            storm = analyze_weather_for_storm(data)
            return jsonify({
                "city":        city,
                "wind_speed":  wind_speed,
                "description": description,
                "storm_risk":  storm,
                "location":    location["display"],
                "timestamp":   datetime.now(UTC).strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            })
        return jsonify({
            "error":       "Weather API failed",
            "status_code": resp.status_code
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============================================================
# FIREBASE
# ============================================================
@app.route('/firebase')
def firebase_sync():
    if firebase_admin is None:
        return jsonify(
            {"error": "Firebase not configured"}
        ), 500
    ref = db.reference('/system')
    ref.set({
        'status': 'online',
        'last_alert_timestamp': datetime.now(UTC).isoformat()
    })
    data = ref.get()
    return jsonify({
        "message": "Firebase updated",
        "data":    data
    })


# ============================================================
# PUSH NOTIFICATIONS
# ============================================================
@app.route('/push-notify', methods=['POST'])
def push_notify():
    data     = request.get_json()
    disaster = data.get('disaster', 'Unknown')
    severity = data.get('severity', 'Warning')
    area     = data.get('area', 'Pakistan')

    if mongo_db is not None:
        try:
            mongo_db["notifications"].insert_one({
                "disaster":  disaster,
                "severity":  severity,
                "area":      area,
                "timestamp": datetime.now(UTC)
            })
        except Exception:
            pass

    return jsonify({
        "status":   "notification_sent",
        "disaster": disaster,
        "severity": severity
    })

@app.route('/notification-history')
def notification_history():
    if mongo_db is not None:
        try:
            notifs = list(
                mongo_db["notifications"]
                .find().sort("timestamp", -1).limit(20)
            )
            for n in notifs:
                n["_id"] = str(n["_id"])
                if isinstance(
                    n.get("timestamp"), datetime
                ):
                    n["timestamp"] = n[
                        "timestamp"
                    ].strftime("%Y-%m-%d %H:%M:%S")
            return jsonify(notifs)
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    return jsonify([])


# ============================================================
# RUN SERVER
# ============================================================
if __name__ == '__main__':
    ip, url = generate_qr(port=5000)
    print("🚀 Starting Disaster Response System...")
    print(f"💻 Local:   http://127.0.0.1:5000")
    print(f"📱 Mobile:  {url}")
    print(f"🔳 QR Page: {url}/qr")
    print(f"📌 Scan QR to open on phone!")
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=False,
        use_reloader=False
    )