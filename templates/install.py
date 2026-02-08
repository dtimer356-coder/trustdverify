#!/usr/bin/env python3
"""
Installation script for TrustDverify Global
"""
import os
import sys
import subprocess
import importlib.util

def check_python_version():
    """Check Python version"""
    if sys.version_info < (3, 8):
        print("❌ Error: Python 3.8 or higher is required")
        print(f"   Current version: {sys.version_info.major}.{sys.version_info.minor}")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    return True

def install_requirements():
    """Install required packages"""
    print("\n📦 Installing dependencies...")
    
    # List of packages to install
    packages = [
        "Flask==2.3.3",
        "Werkzeug==2.3.7", 
        "Pillow==10.1.0",
        "qrcode==7.4.2",
        "reportlab==4.0.4",
        "numpy==1.24.3",
        "PyPDF2==3.0.1",
        "gunicorn==20.1.0",
        "python-dotenv==1.0.0"
    ]
    
    for package in packages:
        print(f"   Installing {package}...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
            print(f"   ✅ {package} installed")
        except subprocess.CalledProcessError as e:
            print(f"   ❌ Failed to install {package}: {e}")
            return False
    
    return True

def create_directories():
    """Create necessary directories"""
    print("\n📁 Creating directories...")
    
    directories = [
        'uploads',
        'ledger',
        'static/qr_codes',
        'static/ela_results',
        'static/certificates',
        'core'  # Ensure core directory exists
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"   ✅ {directory}/")
    
    return True

def create_default_files():
    """Create default configuration files"""
    print("\n📄 Creating default files...")
    
    # Create default ledger files
    if not os.path.exists('ledger/certificates.json'):
        with open('ledger/certificates.json', 'w') as f:
            f.write('[]')
        print("   ✅ ledger/certificates.json")
    
    if not os.path.exists('ledger/creators.json'):
        with open('ledger/creators.json', 'w') as f:
            f.write('{}')
        print("   ✅ ledger/creators.json")
    
    # Create a simple logo
    if not os.path.exists('static/logo.png'):
        try:
            from PIL import Image, ImageDraw
            img = Image.new('RGB', (200, 200), color='#0A0A0F')
            draw = ImageDraw.Draw(img)
            # Draw TrustDverify logo (TDV in a circle)
            draw.ellipse([50, 50, 150, 150], outline='#00FFFF', width=5)
            draw.text((70, 85), "TDV", fill='#00FFFF', font_size=40)
            img.save('static/logo.png')
            print("   ✅ static/logo.png")
        except ImportError:
            # Create empty file if Pillow not available
            with open('static/logo.png', 'wb') as f:
                f.write(b'')
            print("   ⚠️  static/logo.png (placeholder)")
    
    return True

def test_imports():
    """Test if all modules can be imported"""
    print("\n🧪 Testing module imports...")
    
    modules_to_test = [
        ('Flask', 'flask'),
        ('Pillow', 'PIL'),
        ('qrcode', 'qrcode'),
        ('reportlab', 'reportlab'),
        ('numpy', 'numpy'),
        ('PyPDF2', 'PyPDF2')
    ]
    
    all_good = True
    for name, module in modules_to_test:
        spec = importlib.util.find_spec(module)
        if spec is None:
            print(f"   ❌ {name} not found")
            all_good = False
        else:
            print(f"   ✅ {name}")
    
    return all_good

def main():
    """Main installation function"""
    print("""
    ╔═══════════════════════════════════════════════╗
    ║     TrustDverify Global - Installation        ║
    ╚═══════════════════════════════════════════════╝
    """)
    
    # Check Python version
    if not check_python_version():
        return
    
    # Create directories first
    if not create_directories():
        return
    
    # Install requirements
    if not install_requirements():
        return
    
    # Create default files
    create_default_files()
    
    # Test imports
    if not test_imports():
        print("\n⚠️  Some modules failed to import. Application may not work correctly.")
    
    print("""
    🎉 Installation Complete!
    
    Next steps:
    1. Run the application: python app.py
    2. Open browser to: http://localhost:5000
    3. Test the system: http://localhost:5000/test
    
    For production:
    1. Set SECRET_KEY environment variable
    2. Use gunicorn: gunicorn app:app
    3. Configure reverse proxy (nginx/apache)
    """)

if __name__ == '__main__':
    main()
