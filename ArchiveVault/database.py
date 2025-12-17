"""
Database models for ArchiveVault
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
import bcrypt

db = SQLAlchemy()

class User(db.Model):
    """User model with authentication and authorization"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default='user')  # 'user' or 'admin'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    def check_password(self, password):
        """Verify password"""
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))
    
    def is_admin(self):
        """Check if user is admin"""
        return self.role == 'admin'
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'email': self.email,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'is_active': self.is_active
        }

class File(db.Model):
    """File model for uploaded files"""
    __tablename__ = 'files'
    
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)  # in bytes
    mime_type = db.Column(db.String(100), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    is_public = db.Column(db.Boolean, default=True)
    
    # Foreign keys - using Integer instead of ForeignKey to avoid relationship issues
    owner_id = db.Column(db.Integer, nullable=False)
    uploader_id = db.Column(db.Integer, nullable=False)
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'filename': self.filename,
            'original_filename': self.original_filename,
            'file_size': self.file_size,
            'mime_type': self.mime_type,
            'upload_date': self.upload_date.isoformat() if self.upload_date else None,
            'is_public': self.is_public,
            'owner_id': self.owner_id,
            'uploader_id': self.uploader_id
        }

def init_db(app):
    """Initialize database with default data"""
    with app.app_context():
        db.create_all()
        
        # Create admin user if not exists
        admin = User.query.filter_by(email='admin@archive.org').first()
        if not admin:
            admin = User(
                email='admin@archive.org',
                role='admin',
                is_active=True
            )
            admin.set_password('AdminSuperSecure789!')
            db.session.add(admin)
            print("✅ Admin user created")
        
        # Create regular users
        users_data = [
            {'email': 'alice@archive.org', 'password': 'AliceSecurePass123!'},
            {'email': 'bob@archive.org', 'password': 'BobSecurePass456!'},
            {'email': 'charlie@archive.org', 'password': 'CharlieSecurePass789!'}
        ]
        
        for user_data in users_data:
            user = User.query.filter_by(email=user_data['email']).first()
            if not user:
                user = User(
                    email=user_data['email'],
                    role='user',
                    is_active=True
                )
                user.set_password(user_data['password'])
                db.session.add(user)
                print(f"✅ User {user_data['email']} created")
        
        db.session.commit()
        print("✅ Database initialized with default users")