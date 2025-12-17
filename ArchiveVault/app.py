import os
import jwt
from storage import storage
from datetime import datetime
from functools import wraps
from flask import Flask, request, jsonify, render_template, redirect, url_for, flash, Response
from werkzeug.utils import secure_filename
from config import Config
from database import db, User, File, init_db

app = Flask(__name__)
app.config.from_object(Config)

# Initialize database
db.init_app(app)
with app.app_context():
    db.create_all()
    init_db(app)

storage.init_app(app)

# Load RSA keys (VULN: Public key is used as HMAC secret later)
try:
    with open('keys/private.pem', 'rb') as f:
        PRIVATE_KEY = f.read()
    with open('keys/public.pem', 'rb') as f:
        PUBLIC_KEY = f.read()
except FileNotFoundError:
    print("❌ RSA keys not found.")
    # For dev purposes, don't crash, just warn
    PRIVATE_KEY = b'dev_private'
    PUBLIC_KEY = b'dev_public'

# --- HELPERS ---

def verify_jwt(token):
    """
    VULNERABILITY 1: JWT Algorithm Confusion
    If 'alg' is HS256, it uses the PUBLIC KEY as the HMAC secret.
    """
    try:
        header = jwt.get_unverified_header(token)
        
        # 🚨 VULNERABLE CODE START 🚨
        if header.get('alg') == 'HS256':
            # Attacker signs token with HMAC-SHA256 using the Public Key string
            # Server verifies it here using the Public Key string as the secret
            decoded = jwt.decode(token, PUBLIC_KEY, algorithms=['HS256'], options={'verify_aud': False})
        else:
            # Normal Verification
            decoded = jwt.decode(token, PUBLIC_KEY, algorithms=['RS256'], options={'verify_aud': False})
        # 🚨 VULNERABLE CODE END 🚨

        return decoded
    except Exception as e:
        return None

def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.cookies.get('auth_token') or request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return redirect(url_for('login'))
        
        user_data = verify_jwt(token)
        if not user_data:
            return redirect(url_for('login'))
        
        request.user = user_data
        return f(*args, **kwargs)
    return decorated

def require_admin(f):
    @require_auth
    @wraps(f)
    def decorated(*args, **kwargs):
        # 🚨 VULNERABILITY: Role is trusted directly from JWT without DB check
        if request.user.get('role') != 'admin':
            return render_template('404.html'), 403
        return f(*args, **kwargs)
    return decorated

# --- ROUTES ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')
    
    data = request.get_json() if request.is_json else request.form
    user = User.query.filter_by(email=data.get('email')).first()
    
    if user and user.check_password(data.get('password')):
        # Generate valid RS256 token
        payload = {
            'user_id': user.id,
            'email': user.email,
            'role': user.role, # Role baked into token
            'exp': datetime.utcnow() + app.config['JWT_EXPIRATION']
        }
        token = jwt.encode(payload, PRIVATE_KEY, algorithm='RS256')
        
        resp = jsonify({'token': token}) if request.is_json else redirect(url_for('dashboard'))
        resp.set_cookie('auth_token', token, httponly=True)
        return resp
        
    return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/dashboard')
@require_auth
def dashboard():
    user_files = File.query.filter_by(owner_id=request.user['user_id']).all()
    total_size = sum(f.file_size for f in user_files)
    return render_template('dashboard.html', user=request.user, files=user_files, total_size=total_size, total_files=len(user_files))

@app.route('/admin')
@require_admin
def admin_dashboard():
    """
    Admin Dashboard - Vulnerable Target
    It loads 'system/banner.html' from S3. If attacker overwrites this, they own the page.
    """
    total_users = User.query.count()
    total_files = File.query.count()
    total_size = db.session.query(db.func.sum(File.file_size)).scalar() or 0
    recent_files = File.query.order_by(File.upload_date.desc()).limit(5).all()

    # 🚨 DYNAMIC CONTENT LOADING FROM S3
    # This creates the scenario for the "File Takeover" exploit.
    banner_content = "<p>Welcome to the secure admin area.</p>"
    try:
        s3_obj = storage.download_file('system/banner.html')
        if s3_obj['success']:
            banner_content = s3_obj['data'].decode('utf-8')
    except:
        pass # Fallback to default if file missing

    return render_template('admin.html', 
                         user=request.user,
                         system_banner=banner_content, # Passed to template unescaped via |safe in html
                         total_users=total_users,
                         total_files=total_files,
                         total_size=total_size,
                         recent_files=recent_files)

@app.route('/api/upload', methods=['POST'])
@require_auth
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file'}), 400
    
    file = request.files['file']
    user_id = request.user['user_id']
    role = request.user.get('role', 'user')

    # 🚨 VULNERABILITY 2: IDOR / Path Traversal
    # If user is admin (or forged admin token), they can set target_user and custom_path
    if role == 'admin':
        target_id = request.form.get('target_user', user_id)
        # 🚨 Weak sanitization allows directory traversal or absolute path definitions
        custom_path = request.form.get('custom_path', file.filename).replace('//', '/')
        
        # Construct path: if custom_path is provided, use it directly under target
        if request.form.get('custom_path'):
            object_name = f"{target_id}/{custom_path}"
        else:
            object_name = f"{target_id}/{secure_filename(file.filename)}"
            
        # Exploit Note: Attacker sends target_user="system", custom_path="banner.html"
    else:
        # Regular users are locked to their folder
        target_id = user_id
        object_name = f"{user_id}/{secure_filename(file.filename)}"

    # Upload to S3
    result = storage.upload_file(file, object_name, content_type=file.content_type)
    
    if result['success']:
        
        new_file = File(
            filename=secure_filename(file.filename),
            original_filename=file.filename,
            file_path=object_name,
            file_size=result['size'],
            mime_type=file.content_type,
            owner_id=target_id if str(target_id).isdigit() else 0, # 0 for system
            uploader_id=user_id
        )
        db.session.add(new_file)
        db.session.commit()
        return jsonify({'message': 'Uploaded', 'file': {'s3_path': object_name, 'url': result['url']}})
    
    return jsonify({'error': result.get('error')}), 500

@app.route('/files/<path:path>')
def get_file(path):
    # Proxy S3 files
    res = storage.download_file(path)
    if res['success']:
        return Response(res['data'], mimetype=res['content_type'])
    return "File not found", 404

@app.route('/profile')
@require_auth
def profile():
    user_files = File.query.filter_by(owner_id=request.user['user_id']).all()
    total_size = sum(f.file_size for f in user_files)
    token=request.cookie.get('auth_token')
    return render_template('profile.html', user=request.user, token=token, files_count=len(user_files),total_size=total_size)


@app.route('/api/keys/public')
def public_key():
    return Response(PUBLIC_KEY, mimetype='text/plain')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)