kfrom flask import Blueprint, render_template, request, jsonify, send_file, redirect, url_for
import os
import uuid
from datetime import datetime
import json

from core.hashing import generate_hash
from core.ledger import LedgerManager
from core.manifest import create_manifest
from core.qr_cert import generate_qr_code, create_certificate_pdf
from core.deepfake_engine import analyze_deepfake_risk

creator_bp = Blueprint('creator', __name__, url_prefix='/creator')

ledger = LedgerManager()

@creator_bp.route('/')
def creator_dashboard():
    """Creator registration dashboard"""
    return render_template('creator.html')

@creator_bp.route('/register/<file_id>')
def register_content(file_id):
    """Registration form for new content"""
    return render_template('cert.html', file_id=file_id)

@creator_bp.route('/process-registration', methods=['POST'])
def process_registration():
    """Process content registration"""
    try:
        data = request.json
        file_id = data.get('file_id')
        creator_name = data.get('creator_name', 'Anonymous')
        creator_email = data.get('creator_email', '')
        content_title = data.get('content_title', 'Untitled')
        description = data.get('description', '')
        original_filename = data.get('original_filename')
        
        if not file_id:
            return jsonify({'error': 'File ID is required'}), 400
        
        # Find the uploaded file
        upload_folder = 'uploads'
        file_path = None
        for filename in os.listdir(upload_folder):
            if filename.startswith(file_id):
                file_path = os.path.join(upload_folder, filename)
                break
        
        if not file_path:
            return jsonify({'error': 'File not found'}), 404
        
        # Generate hash
        file_hash = generate_hash(file_path)
        
        # Check if already registered
        existing = ledger.get_certificate_by_hash(file_hash)
        if existing:
            return jsonify({
                'error': 'Content already registered',
                'certificate_id': existing['certificate_id']
            }), 400
        
        # Generate certificate ID
        certificate_id = f"TDV-{uuid.uuid4().hex[:12].upper()}"
        
        # Create manifest
        manifest = create_manifest({
            'certificate_id': certificate_id,
            'creator_name': creator_name,
            'creator_email': creator_email,
            'content_title': content_title,
            'description': description,
            'original_filename': original_filename,
            'file_hash': file_hash,
            'file_size': os.path.getsize(file_path),
            'timestamp': datetime.utcnow().isoformat()
        })
        
        # Generate QR code
        verification_url = f"{request.host_url}verify/{certificate_id}"
        qr_path = generate_qr_code(certificate_id, verification_url)
        
        # Generate PDF certificate
        pdf_path = create_certificate_pdf(
            certificate_id=certificate_id,
            creator_name=creator_name,
            content_title=content_title,
            file_hash=file_hash,
            timestamp=datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC'),
            qr_path=qr_path
        )
        
        # Perform deepfake analysis
        deepfake_analysis = analyze_deepfake_risk(file_path)
        
        # Register in ledger
        certificate_data = {
            'certificate_id': certificate_id,
            'creator_name': creator_name,
            'creator_email': creator_email,
            'content_title': content_title,
            'description': description,
            'original_filename': original_filename,
            'file_hash': file_hash,
            'file_path': file_path,
            'qr_path': qr_path,
            'pdf_path': pdf_path,
            'manifest': manifest,
            'deepfake_analysis': deepfake_analysis,
            'registration_date': datetime.utcnow().isoformat(),
            'verification_count': 0
        }
        
        ledger.add_certificate(certificate_data)
        
        return jsonify({
            'success': True,
            'certificate_id': certificate_id,
            'pdf_url': url_for('creator.download_certificate', certificate_id=certificate_id),
            'verification_url': verification_url,
            'deepfake_risk_score': deepfake_analysis.get('risk_score', 0)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@creator_bp.route('/certificate/<certificate_id>/download')
def download_certificate(certificate_id):
    """Download PDF certificate"""
    certificate = ledger.get_certificate(certificate_id)
    if not certificate:
        return "Certificate not found", 404
    
    pdf_path = certificate.get('pdf_path')
    if pdf_path and os.path.exists(pdf_path):
        return send_file(
            pdf_path,
            as_attachment=True,
            download_name=f"TrustDverify_Certificate_{certificate_id}.pdf",
            mimetype='application/pdf'
        )
    return "Certificate file not found", 404

@creator_bp.route('/certificate/<certificate_id>/qr')
def download_qr(certificate_id):
    """Download QR code image"""
    certificate = ledger.get_certificate(certificate_id)
    if not certificate:
        return "Certificate not found", 404
    
    qr_path = certificate.get('qr_path')
    if qr_path and os.path.exists(qr_path):
        return send_file(
            qr_path,
            as_attachment=True,
            download_name=f"TrustDverify_QR_{certificate_id}.png",
            mimetype='image/png'
        )
    return "QR code not found", 404
