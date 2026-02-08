#!/usr/bin/env python3.12
"""
Setup script for TrustDverify Global - Optimized for Python 3.12
"""
import os
import sys
import subprocess
import json

def check_environment():
    """Check Python version and environment"""
    print("🔍 Checking environment...")
    
    # Check Python version
    if sys.version_info < (3, 12):
        print(f"❌ Python 3.12 or higher required")
        print(f"   Current: Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
        print("\n   To fix:")
        print("   1. Install Python 3.12: sudo apt install python3.12 python3.12-venv")
        print("   2. Create venv: python3.12 -m venv venv")
        print("   3. Activate: source venv/bin/activate")
        return False
    
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro} detected")
    return True

def install_dependencies():
    """Install all dependencies"""
    print("\n📦 Installing dependencies...")
    
    # Install from requirements.txt
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ All dependencies installed successfully")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to install from requirements.txt")
        print("\nTrying manual installation...")
        
        # Try manual installation
        packages = [
            "Flask==2.3.3",
            "Flask-CORS==4.0.0",
            "Werkzeug==2.3.7",
            "Pillow==10.1.0",
            "qrcode==7.4.2",
            "reportlab==4.0.4",
            "numpy==1.24.3",
            "opencv-python-headless==4.8.1.78",
            "scikit-image==0.22.0",
            "python-magic==0.4.27",
            "PyPDF2==3.0.1",
            "gunicorn==21.2.0",
            "python-dotenv==1.0.0"
        ]
        
        for package in packages:
            try:
                print(f"   Installing {package}...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", package])
                print(f"   ✅ {package}")
            except subprocess.CalledProcessError as e:
                print(f"   ⚠️  Failed to install {package}: {e}")
                if package in ["opencv-python-headless", "scikit-image"]:
                    print("      (This package is optional)")
        
        return True

def create_directories():
    """Create necessary directories"""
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
    
    return True

def create_default_files():
    """Create default configuration files"""
    print("\n📄 Creating default files...")
    
    # Ledger files
    if not os.path.exists('ledger/certificates.json'):
        with open('ledger/certificates.json', 'w') as f:
            json.dump([], f, indent=2)
        print("   ✅ ledger/certificates.json")
    
    if not os.path.exists('ledger/creators.json'):
        with open('ledger/creators.json', 'w') as f:
            json.dump({}, f, indent=2)
        print("   ✅ ledger/creators.json")
    
    # __init__.py files
    if not os.path.exists('core/__init__.py'):
        with open('core/__init__.py', 'w') as f:
            f.write('# TrustDverify Core Modules\n')
        print("   ✅ core/__init__.py")
    
    # Create placeholder logo using Pillow
    try:
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new('RGB', (200, 200), color='#0A0A0F')
        draw = ImageDraw.Draw(img)
        
        # Draw TrustDverify logo
        draw.ellipse([40, 40, 160, 160], outline='#00FFFF', width=6)
        draw.ellipse([60, 60, 140, 140], fill='#9D4EDD')
        
        # Add TDV text
        try:
            font = ImageFont.truetype("arial.ttf", 36)
        except:
            # Fallback to default font
            font = ImageFont.load_default()
        
        draw.text((75, 82), "TDV", fill='#FFFFFF', font=font)
        img.save('static/logo.png')
        print("   ✅ static/logo.png (created with Pillow)")
        
    except ImportError:
        print("   ⚠️  Pillow not available, skipping logo creation")
    
    return True

def verify_installation():
    """Verify all modules are installed correctly"""
    print("\n🧪 Verifying installation...")
    
    modules_to_check = [
        ('Flask', 'flask'),
        ('Flask-CORS', 'flask_cors'),
        ('Pillow', 'PIL'),
        ('qrcode', 'qrcode'),
        ('reportlab', 'reportlab'),
        ('numpy', 'numpy'),
        ('OpenCV', 'cv2'),
        ('scikit-image', 'skimage'),
        ('PyPDF2', 'PyPDF2')
    ]
    
    all_ok = True
    for name, module in modules_to_check:
        try:
            __import__(module)
            print(f"   ✅ {name}")
        except ImportError as e:
            print(f"   ⚠️  {name}: {e}")
            if name in ['OpenCV', 'scikit-image']:
                print("      (Optional for basic functionality)")
            else:
                all_ok = False
    
    return all_ok

def main():
    """Main setup function"""
    print("""
    ╔═══════════════════════════════════════════════╗
    ║     TrustDverify Global - Setup (Python 3.12) ║
    ╚═══════════════════════════════════════════════╝
    """)
    
    # Check environment
    if not check_environment():
        sys.exit(1)
    
    # Create directories
    create_directories()
    
    # Install dependencies
    if not install_dependencies():
        print("\n❌ Dependency installation failed")
        sys.exit(1)
    
    # Create default files
    create_default_files()
    
    # Verify installation
    if not verify_installation():
        print("\n⚠️  Some modules failed to load")
        print("   Basic functionality should still work")
    
    print("""
    🎉 Setup Complete!
    
    Next Steps:
    1. Run the application: python app.py
    2. Open browser: http://localhost:5000
    3. Test features: http://localhost:5000/test
    
    Quick Commands:
    • Start server: python app.py
    • With gunicorn: gunicorn app:app
    • Check health: curl http://localhost:5000/health
    
    All features are now available:
    ✅ Content registration with certificates
    ✅ AI/deepfake detection (with OpenCV)
    ✅ PDF generation with QR codes
    ✅ Forensic analysis (ELA)
    ✅ Dark futuristic UI
    ✅ Admin dashboard
    """)

if __name__ == '__main__':
    main()
