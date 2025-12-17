#!/bin/bash
# setup-linux.sh

echo "========================================="
echo "ArchiveVault - Linux Setup Script"
echo "========================================="

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed"
    echo "Please install Docker: https://docs.docker.com/engine/install/"
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed"
    echo "Please install Docker Compose: https://docs.docker.com/compose/install/"
    exit 1
fi

echo "✅ Docker and Docker Compose are installed"

# Create necessary directories
echo "Creating directories..."
mkdir -p uploads keys exploits

# Generate RSA keys
echo "Generating RSA keys..."
python3 generate_keys.py

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file..."
    cat > .env << 'EOF'
# Flask
SECRET_KEY=dev-secret-key-change-in-production
FLASK_DEBUG=1

# Database
DATABASE_URL=sqlite:///instance/archivevault.db

# MinIO/S3
S3_ENDPOINT=minio:9000
S3_ACCESS_KEY=minioadmin
S3_SECRET_KEY=minioadmin
S3_BUCKET=archivevault
S3_SECURE=false

# Vulnerabilities
VULNERABILITIES_ENABLED=1
S3_PUBLIC_ACCESS=1
NO_OWNERSHIP_VALIDATION=1
EOF
fi

# Build and run with Docker Compose
echo "Building and starting containers..."
docker-compose up --build -d

echo ""
echo "========================================="
echo "✅ Setup Complete!"
echo "========================================="
echo ""
echo "📊 Services running:"
echo "   ArchiveVault App: http://localhost:5000"
echo "   MinIO Console:    http://localhost:9001"
echo "   MinIO API:        http://localhost:9000"
echo ""
echo "🔑 Default Credentials:"
echo "   MinIO Console: minioadmin / minioadmin"
echo "   ArchiveVault Admin: admin@archive.org / AdminSuperSecure789!"
echo "   ArchiveVault User:  alice@archive.org / AliceSecurePass123!"
echo ""
echo "⚠️  WARNING: This setup contains intentional vulnerabilities!"
echo "   DO NOT expose to the internet."
echo ""
echo "To stop the application:"
echo "   docker-compose down"
echo ""
echo "To view logs:"
echo "   docker-compose logs -f"
echo ""
echo "To run exploit scripts:"
echo "   python3 exploits/s3_exploit.py"
echo "========================================="