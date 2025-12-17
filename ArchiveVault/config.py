import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Production configuration with real MinIO"""
    
    # Use absolute path for SQLite in Docker
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL', 
        'sqlite:////app/instance/archivevault.db'  # Note: Four slashes
    )
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False


    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')

    
    # JWT
    JWT_ALGORITHM = "RS256"
    JWT_EXPIRATION = timedelta(hours=int(os.getenv('JWT_EXPIRATION_HOURS', '24')))
    
    # MinIO/S3 Configuration
    S3_ENDPOINT = os.getenv('S3_ENDPOINT', 'localhost:9000')
    S3_ACCESS_KEY = os.getenv('S3_ACCESS_KEY', 'minioadmin')
    S3_SECRET_KEY = os.getenv('S3_SECRET_KEY', 'minioadmin')
    S3_BUCKET = os.getenv('S3_BUCKET', 'archivevault')
    S3_SECURE = os.getenv('S3_SECURE', 'false').lower() == 'true'
    
    # File Upload
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    ALLOWED_EXTENSIONS = {
        'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 
        'doc', 'docx', 'zip', 'tar', 'gz', 'php',  
        'html', 'js', 'css', 'py', 'sh'
    }
    
    # RSA Keys
    RSA_PRIVATE_KEY_PATH = 'keys/private.pem'
    RSA_PUBLIC_KEY_PATH = 'keys/public.pem'
    
    # Vulnerabilities Configuration (for display)
    VULNERABILITIES_ENABLED = os.getenv('VULNERABILITIES_ENABLED', '1') == '1'
    S3_PUBLIC_ACCESS = os.getenv('S3_PUBLIC_ACCESS', '1') == '1'
    NO_OWNERSHIP_VALIDATION = os.getenv('NO_OWNERSHIP_VALIDATION', '1') == '1'
    
    # S3 Bucket Policy (Intentionally Vulnerable)
    BUCKET_POLICY = {
        'allow_overwrite': True,
        'path_validation': False,
        'admin_only': False,
        'public_read': True,
        'public_write': True,
        'no_encryption': True,
        'versioning_disabled': True
    }