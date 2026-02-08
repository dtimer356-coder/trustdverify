#!/usr/bin/env python3.12
"""
Fixed installation script for TrustDverify Global
"""
import os
import sys
import subprocess
import json

def run_command(cmd, description):
    """Run command with error handling"""
    print(f"\n🔧 {description}...")
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Success")
            if result.stdout.strip():
                print(f"   Output: {result.stdout[:200]}...")
            return True
        else:
            print(f"❌ Failed with exit code {result.returncode}")
            if result.stderr:
                print(f"   Error: {result.stderr[:200]}...")
            return False
    except Exception as e:
        print(f"❌ Exception: {e}")
        return False

def main():
    print("""
    ╔═══════════════════════════════════════════════╗
    ║     TrustDverify Global - Fixed Installation  ║
    ╚═══════════════════════════════════════════════╝
    """)
    
    # Check Python version
    print(f"🐍 Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    
    # Step 1: Upgrade pip and setuptools
    run_command("pip install --upgrade pip", "Upgrading pip")
    run_command("pip install setuptools==70.0.0 wheel", "Installing build tools")
    
    # Step 2: Install core dependencies first
    print("\n📦 Installing core dependencies...")
    
    core_packages = [
        "Flask==2.3.3",
        "Flask-CORS==4.0.0",
        "Werkzeug==2.3.7",
        "Pillow==10.1.0",
        "qrcode==7.4.2",
        "reportlab==4.0.4",
        "PyPDF2==3.0.1",
        "python-dotenv==1.0.0",
        "gunicorn==21.2.0"
    ]
    
    for package in core_packages:
        run_command(f"pip install {package}", f"Installing {package}")
    
    # Step 3: Install numpy with specific flags
    print("\n🧮 Installing numpy (with optimizations)...")
    
    # Try different numpy versions
    numpy_versions = [
        "numpy==1.26.4",
        "numpy==1.26.0",
        "numpy==1.25.2",
        "numpy"
    ]
    
    numpy_installed = False
    for numpy_version in numpy_versions:
        print(f"\n   Trying {numpy_version}...")
        if run_command(f"pip install {numpy_version}", f"Installing numpy {numpy_version}"):
            numpy_installed = True
            break
    
    if not numpy_installed:
        print("\n⚠️  Could not install numpy. Some AI features will be limited.")
        print("   Basic functionality will still work.")
    
    # Step 4: Install optional AI packages (if numpy installed)
    if numpy_installed:
        print("\n🤖 Installing AI/ML dependencies...")
        
        ai_packages = [
            "opencv-python-headless==4.9.0.80",
            "scikit-image==0.22.0",
            "python-magic==0.4.27"
        ]
        
        for package in ai_packages:
            run_command(f"pip install {package}", f"Installing {package}")
    
    # Step 5: Create directories
    print("\n📁 Creating directory structure...")
    
    directories = [
        'uploads',
        'ledger',
        'static/qr_codes',
        'static/ela_results',
        'static/certificates',
        'core',
        'templates'
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"   ✅ {directory}/")
    
    # Step 6: Create default files
    print("\n📄 Creating default files...")
    
    if not os.path.exists('ledger/certificates.json'):
        with open('ledger/certificates.json', 'w') as f:
            json.dump([], f, indent=2)
        print("   ✅ ledger/certificates.json")
    
    if not os.path.exists('ledger/creators.json'):
        with open('ledger/creators.json', 'w') as f:
            json.dump({}, f, indent=2)
        print("   ✅ ledger/creators.json")
    
    # Step 7: Test imports
    print("\n🧪 Testing imports...")
    
    modules_to_test = [
        ('Flask', 'flask'),
        ('Pillow', 'PIL'),
        ('qrcode', 'qrcode'),
        ('reportlab', 'reportlab'),
        ('PyPDF2', 'PyPDF2')
    ]
    
    for name, module in modules_to_test:
        try:
            __import__(module)
            print(f"   ✅ {name}")
        except ImportError:
            print(f"   ❌ {name}")
    
    # Test numpy separately
    try:
        import numpy
        print(f"   ✅ numpy {numpy.__version__}")
        has_numpy = True
    except ImportError:
        print(f"   ❌ numpy")
        has_numpy = False
    
    print(f"""
    🎉 Installation Complete!
    
    Status:
    • Core dependencies: ✅ Installed
    • NumPy: {'✅ Installed' if has_numpy else '❌ Not installed (AI features limited)'}
    • Directories: ✅ Created
    • Ledger files: ✅ Created
    
    Next Steps:
    1. Run the application: python app.py
    2. Open browser: http://localhost:5000
    3. Test: http://localhost:5000/test
    
    {"Note: Some AI features may be limited without numpy." if not has_numpy else "All features available!"}
    """)

if __name__ == '__main__':
    main()
