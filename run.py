#!/usr/bin/env python3
"""
Run script for TrustDverify Global
"""
import os
import sys
from app import app

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('DEBUG', 'False').lower() == 'true'
    
    print(f"""
    ╔═══════════════════════════════════════════════╗
    ║     TrustDverify Global - Starting Server     ║
    ╚═══════════════════════════════════════════════╝
    
    🌐 Server: http://localhost:{port}
    🚀 Mode: {'Development' if debug else 'Production'}
    📁 Upload folder: uploads/
    📊 Ledger: ledger/certificates.json
    
    Press Ctrl+C to stop the server
    """)
    
    app.run(host='0.0.0.0', port=port, debug=debug)
