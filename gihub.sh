# Di folder project Anda (~/PROJECT-X/trustdverify)
cd ~/PROJECT-X/trustdverify

# Inisialisasi git (jika belum)
git init

# Buat .gitignore
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/
ENV/
*.egg-info/
dist/
build/

# Flask
instance/
.webassets-cache

# Uploads & generated files (jangan upload ke git)
uploads/*
!uploads/.gitkeep
static/qr_codes/*
!static/qr_codes/.gitkeep
static/certificates/*
!static/certificates/.gitkeep
static/ela_results/*
!static/ela_results/.gitkeep
ledger/*.json

# Environment
.env
.env.local

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db
EOF

# Buat folder uploads dan static jika belum ada
mkdir -p uploads static/qr_codes static/certificates static/ela_results

# Buat file .gitkeep untuk folder kosong
touch uploads/.gitkeep static/qr_codes/.gitkeep static/certificates/.gitkeep static/ela_results/.gitkeep

# Add semua file
git add .

# Commit
git commit -m "Initial commit for Render deployment"

# Buat repository di GitHub dulu, lalu push (ganti URL dengan milik Anda)
# git remote add origin https://github.com/username/trustdverify.git
# git branch -M main
# git push -u origin main

git config --global user.email "dtimer356@gmail.com"
git config --global user.name "dtimer"
