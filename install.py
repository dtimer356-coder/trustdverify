#!/usr/bin/env python3
"""
Installation script for TrustDverify Global - Compatible with Python 3.13
"""
import os
import sys
import subprocess
import importlib.util

def check_python_version():
    """Check Python version"""
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro} detected")
    
    # Python 3.13 might have compatibility issues
    if sys.version_info >= (3, 13):
        print("⚠️  Python 3.13 detected - using compatible package versions")
    return True

def install_requirements():
    """Install required packages compatible with Python 3.13"""
    print("\n📦 Installing dependencies (Python 3.13 compatible)...")
    
    # Packages compatible with Python 3.13
    packages = [
        "Flask==2.3.3",
        "Werkzeug==2.3.7", 
        "qrcode==7.4.2",
        "reportlab==4.0.4",
        "PyPDF2==3.0.1",
        "gunicorn==20.1.0",
        "python-dotenv==1.0.0"
    ]
    
    # Try different Pillow versions for Python 3.13
    pillow_versions = ["Pillow==9.5.0", "Pillow==9.4.0", "Pillow==9.3.0", "pillow-simd"]
    
    success = False
    for pillow_version in pillow_versions:
        print(f"\n   Trying {pillow_version}...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", pillow_version])
            print(f"   ✅ {pillow_version} installed")
            success = True
            break
        except subprocess.CalledProcessError:
            print(f"   ❌ {pillow_version} failed, trying next...")
            continue
    
    if not success:
        print("   ⚠️  Could not install Pillow. Some image features may be limited.")
        print("   ℹ️  You can still use PDF features.")
    
    # Install other packages
    for package in packages:
        print(f"\n   Installing {package}...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
            print(f"   ✅ {package} installed")
        except subprocess.CalledProcessError as e:
            print(f"   ❌ Failed to install {package}: {e}")
            if package == "numpy":
                print("   ℹ️  numpy is optional for this application")
            else:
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
    
    # Create default ledger files
    if not os.path.exists('ledger/certificates.json'):
        with open('ledger/certificates.json', 'w') as f:
            f.write('[]')
        print("   ✅ ledger/certificates.json")
    
    if not os.path.exists('ledger/creators.json'):
        with open('ledger/creators.json', 'w') as f:
            f.write('{}')
        print("   ✅ ledger/creators.json")
    
    # Create placeholder logo using ASCII if Pillow fails
    if not os.path.exists('static/logo.png'):
        try:
            # Try using Pillow if available
            from PIL import Image, ImageDraw, ImageFont
            img = Image.new('RGB', (200, 200), color='#0A0A0F')
            draw = ImageDraw.Draw(img)
            # Simple logo design
            draw.rectangle([50, 50, 150, 150], outline='#00FFFF', width=5)
            draw.rectangle([60, 60, 140, 140], fill='#9D4EDD')
            
            # Try to add text
            try:
                font = ImageFont.truetype("arial.ttf", 30)
                draw.text((70, 85), "TDV", fill='#FFFFFF', font=font)
            except:
                # If font fails, draw simple text
                draw.text((70, 85), "TDV", fill='#FFFFFF')
            
            img.save('static/logo.png')
            print("   ✅ static/logo.png (created with Pillow)")
        except ImportError:
            # Create a text file explaining logo is missing
            with open('static/logo.png.txt', 'w') as f:
                f.write("Logo placeholder - install Pillow for proper logo")
            print("   ⚠️  static/logo.png (placeholder - Pillow not available)")
    
    # Create __init__.py files
    if not os.path.exists('core/__init__.py'):
        with open('core/__init__.py', 'w') as f:
            f.write('# TrustDverify Core Module\n')
        print("   ✅ core/__init__.py")
    
    return True

def create_core_modules():
    """Create simplified core modules that don't require numpy/Pillow"""
    print("\n🛠️  Creating core modules...")
    
    # Create hashing.py (no external dependencies)
    hashing_code = '''"""
Hashing utilities for content fingerprinting
"""
import hashlib
import os

def generate_hash(file_path, algorithm='sha256'):
    """
    Generate cryptographic hash for a file
    """
    hash_func = getattr(hashlib, algorithm)()
    
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b''):
            hash_func.update(chunk)
    
    return hash_func.hexdigest()

def verify_hash(file_path, expected_hash, algorithm='sha256'):
    """
    Verify file hash matches expected hash
    """
    actual_hash = generate_hash(file_path, algorithm)
    return actual_hash == expected_hash
'''
    
    with open('core/hashing.py', 'w') as f:
        f.write(hashing_code)
    print("   ✅ core/hashing.py")
    
    # Create ledger.py
    ledger_code = '''"""
Ledger management for certificate storage
"""
import json
import os
from datetime import datetime
from typing import List, Dict, Optional
import uuid

class LedgerManager:
    """Manage the certificate ledger"""
    
    def __init__(self, ledger_dir='ledger'):
        self.ledger_dir = ledger_dir
        self.certificates_file = os.path.join(ledger_dir, 'certificates.json')
        self.creators_file = os.path.join(ledger_dir, 'creators.json')
        
        # Initialize files if they don't exist
        self._initialize_ledger()
    
    def _initialize_ledger(self):
        """Initialize ledger files if they don't exist"""
        os.makedirs(self.ledger_dir, exist_ok=True)
        
        if not os.path.exists(self.certificates_file):
            with open(self.certificates_file, 'w') as f:
                json.dump([], f)
        
        if not os.path.exists(self.creators_file):
            with open(self.creators_file, 'w') as f:
                json.dump({}, f)
    
    def _read_certificates(self) -> List[Dict]:
        """Read all certificates from ledger"""
        try:
            with open(self.certificates_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    def _write_certificates(self, certificates: List[Dict]):
        """Write certificates to ledger"""
        with open(self.certificates_file, 'w') as f:
            json.dump(certificates, f, indent=2)
    
    def add_certificate(self, certificate_data: Dict) -> str:
        """
        Add a certificate to the ledger
        """
        certificates = self._read_certificates()
        
        # Ensure certificate ID is unique
        cert_id = certificate_data.get('certificate_id')
        if any(c['certificate_id'] == cert_id for c in certificates):
            raise ValueError(f"Certificate ID {cert_id} already exists")
        
        # Add timestamp if not present
        if 'registration_date' not in certificate_data:
            certificate_data['registration_date'] = datetime.utcnow().isoformat()
        
        # Add verification count
        if 'verification_count' not in certificate_data:
            certificate_data['verification_count'] = 0
        
        certificates.append(certificate_data)
        self._write_certificates(certificates)
        
        return cert_id
    
    def get_certificate(self, certificate_id: str) -> Optional[Dict]:
        """
        Get certificate by ID
        """
        certificates = self._read_certificates()
        for cert in certificates:
            if cert['certificate_id'] == certificate_id:
                return cert
        return None
    
    def get_certificate_by_hash(self, file_hash: str) -> Optional[Dict]:
        """
        Get certificate by file hash
        """
        certificates = self._read_certificates()
        for cert in certificates:
            if cert.get('file_hash') == file_hash:
                return cert
        return None
    
    def get_all_certificates(self) -> List[Dict]:
        """
        Get all certificates
        """
        return self._read_certificates()
    
    def search_certificates(self, query: str) -> List[Dict]:
        """
        Search certificates
        """
        certificates = self._read_certificates()
        query = query.lower()
        
        results = []
        for cert in certificates:
            if (query in cert.get('certificate_id', '').lower() or
                query in cert.get('creator_name', '').lower() or
                query in cert.get('content_title', '').lower()):
                results.append(cert)
        
        return results
    
    def increment_verification_count(self, certificate_id: str) -> bool:
        """
        Increment verification count for a certificate
        """
        certificates = self._read_certificates()
        
        for cert in certificates:
            if cert['certificate_id'] == certificate_id:
                cert['verification_count'] = cert.get('verification_count', 0) + 1
                cert['last_verification'] = datetime.utcnow().isoformat()
                self._write_certificates(certificates)
                return True
        
        return False
    
    def get_statistics(self) -> Dict:
        """
        Get system statistics
        """
        certificates = self._read_certificates()
        
        total_certificates = len(certificates)
        total_verifications = sum(c.get('verification_count', 0) for c in certificates)
        
        return {
            'total_certificates': total_certificates,
            'total_verifications': total_verifications,
            'average_verifications': total_verifications / max(total_certificates, 1)
        }
'''
    
    with open('core/ledger.py', 'w') as f:
        f.write(ledger_code)
    print("   ✅ core/ledger.py")
    
    # Create simplified manifest.py
    manifest_code = '''"""
Manifest creation for content provenance
"""
import json
import hashlib
from datetime import datetime
import uuid

def create_manifest(metadata):
    """
    Create a simple manifest
    """
    manifest = {
        "manifest_id": f"trustdverify:{uuid.uuid4()}",
        "version": "1.0.0",
        "type": "trustdverify",
        "metadata": metadata,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    return manifest
'''
    
    with open('core/manifest.py', 'w') as f:
        f.write(manifest_code)
    print("   ✅ core/manifest.py")
    
    return True

def test_imports():
    """Test if all modules can be imported"""
    print("\n🧪 Testing module imports...")
    
    # Core Python modules
    core_modules = [
        ('json', 'json'),
        ('hashlib', 'hashlib'),
        ('uuid', 'uuid'),
        ('datetime', 'datetime'),
        ('os', 'os'),
        ('sys', 'sys')
    ]
    
    # External modules
    external_modules = [
        ('Flask', 'flask'),
        ('Werkzeug', 'werkzeug'),
        ('qrcode', 'qrcode'),
        ('reportlab', 'reportlab'),
        ('PyPDF2', 'PyPDF2')
    ]
    
    print("   Core modules:")
    all_good = True
    for name, module in core_modules:
        try:
            importlib.import_module(module)
            print(f"     ✅ {name}")
        except ImportError:
            print(f"     ❌ {name} not found (should never happen)")
            all_good = False
    
    print("\n   External modules:")
    for name, module in external_modules:
        spec = importlib.util.find_spec(module)
        if spec is None:
            print(f"     ❌ {name} not found")
            all_good = False
        else:
            print(f"     ✅ {name}")
    
    # Try to import Pillow
    try:
        import PIL
        print(f"     ✅ Pillow")
    except ImportError:
        print(f"     ⚠️  Pillow not found (image features limited)")
    
    return all_good

def main():
    """Main installation function"""
    print("""
    ╔═══════════════════════════════════════════════╗
    ║     TrustDverify Global - Installation        ║
    ╚═══════════════════════════════════════════════╝
    """)
    
    # Check Python version
    check_python_version()
    
    # Create directories first
    create_directories()
    
    # Create core modules
    create_core_modules()
    
    # Install requirements
    install_requirements()
    
    # Create default files
    create_default_files()
    
    # Test imports
    test_imports()
    
    print("""
    🎉 Installation Complete!
    
    Next steps:
    1. Run the application: python app.py
    2. Open browser to: http://localhost:5000
    3. Test the system: http://localhost:5000/test
    
    Note: If Pillow installation failed, PDF generation will still work,
    but some image features may be limited.
    """)

if __name__ == '__main__':
    main()
