"""
Verification routes and utilities
"""
from flask import Blueprint, render_template, request, jsonify, send_file, redirect, url_for
import os
from datetime import datetime
import uuid

from core.hashing import verify_hash, generate_hash
from core.ledger import LedgerManager
from core.ela_detector import generate_ela_image, get_ela_report
from core.ai_classifier import analyze_ai_risk
from core.deepfake_engine import analyze_deepfake_risk
from core.watermark import watermark_engine

verifier_bp = Blueprint('verifier', __name__, url_prefix='/verify')

ledger = LedgerManager()

@verifier_bp.route('/')
def verify_home():
    """Verification portal home"""
    return render_template('verify.html')

@verifier_bp.route('/process', methods=['POST'])
def process_verification():
    """Process verification request dengan logika ketat"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        certificate_id = request.form.get('certificate_id', '').strip()
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        file_id = str(uuid.uuid4())
        filename = f"{file_id}_{file.filename}"
        upload_path = os.path.join('uploads', filename)
        file.save(upload_path)
        
        uploaded_hash = generate_hash(upload_path)
        
        # Cek watermark
        extracted_cert_id = None
        try:
            extracted_cert_id = watermark_engine.extract_watermark(upload_path)
        except:
            pass
        
        certificate = None
        hash_match = False
        id_match = False
        watermark_match = False
        
        # Logika verifikasi ketat
        if certificate_id:
            certificate = ledger.get_certificate(certificate_id)
            
            if certificate:
                registered_hash = certificate.get('file_hash', '')
                hash_match = (uploaded_hash == registered_hash)
                id_match = True
                
                if extracted_cert_id and extracted_cert_id == certificate_id:
                    watermark_match = True
            else:
                hash_match = False
                id_match = False
        else:
            certificate = ledger.get_certificate_by_hash(uploaded_hash)
            if certificate:
                certificate_id = certificate['certificate_id']
                hash_match = True
                id_match = True
        
        verification_result = {
            'uploaded_file': file.filename,
            'uploaded_hash': uploaded_hash,
            'certificate_found': certificate is not None and hash_match and id_match,
            'certificate_id': certificate_id if (certificate and hash_match) else None,
            'hash_match': hash_match,
            'id_match': id_match,
            'watermark_detected': watermark_match,
            'extracted_certificate_id': extracted_cert_id,
            'verification_timestamp': datetime.utcnow().isoformat()
        }
        
        # Status determination
        if certificate and hash_match and id_match:
            ledger.increment_verification_count(certificate_id)
            
            verification_result.update({
                'creator_name': certificate.get('creator_name', 'Unknown'),
                'content_title': certificate.get('content_title', 'Untitled'),
                'registration_date': certificate.get('registration_date'),
                'verification_count': certificate.get('verification_count', 0) + 1,
                'registered_hash': certificate.get('file_hash', '')
            })
            
            if watermark_match:
                verification_result['status'] = 'authentic_watermarked'
                verification_result['status_icon'] = '🔒✅'
                verification_result['status_message'] = 'Content Verified (Watermarked)'
                verification_result['status_color'] = '#00FF00'
                verification_result['status_details'] = 'File hash matches and digital watermark verified'
            else:
                verification_result['status'] = 'authentic'
                verification_result['status_icon'] = '✅'
                verification_result['status_message'] = 'Content Verified'
                verification_result['status_color'] = '#00FF00'
                verification_result['status_details'] = 'File hash matches registered version'
            
            verification_result['certificate_data'] = {
                'pdf_url': url_for('creator.download_certificate', 
                                 certificate_id=certificate_id),
                'qr_url': url_for('creator.download_qr',
                                certificate_id=certificate_id),
                'signed_url': f"/download/signed/{certificate_id}"
            }
            
        elif certificate and not hash_match:
            verification_result.update({
                'creator_name': certificate.get('creator_name', 'Unknown'),
                'content_title': certificate.get('content_title', 'Untitled'),
                'registered_hash': certificate.get('file_hash', ''),
                'status': 'tampered',
                'status_icon': '❌',
                'status_message': 'Verification Failed - File Mismatch',
                'status_color': '#FF0000',
                'status_details': f'Certificate ID {certificate_id} exists but file hash does not match. File may have been modified.'
            })
            
        elif not certificate and certificate_id:
            verification_result.update({
                'status': 'invalid_id',
                'status_icon': '❌',
                'status_message': 'Verification Failed - Invalid Certificate ID',
                'status_color': '#FF0000',
                'status_details': f'Certificate ID {certificate_id} not found in registry'
            })
            
        else:
            verification_result.update({
                'status': 'not_registered',
                'status_icon': '⚠️',
                'status_message': 'Content Not Registered',
                'status_color': '#FFFF00',
                'status_details': 'This file is not registered in our database'
            })
        
        ai_analysis = analyze_ai_risk(upload_path)
        verification_result['ai_analysis'] = ai_analysis
        
        deepfake_analysis = analyze_deepfake_risk(upload_path)
        verification_result['deepfake_analysis'] = deepfake_analysis
        
        if file.filename.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
            ela_report = get_ela_report(upload_path)
            verification_result['ela_analysis'] = ela_report
            ela_path = generate_ela_image(upload_path, file_id)
            if ela_path:
                verification_result['ela_image'] = f"/{ela_path}"
        
        try:
            os.remove(upload_path)
        except:
            pass
        
        return render_template('verify_result.html', result=verification_result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@verifier_bp.route('/<certificate_id>')
def verify_by_id(certificate_id):
    """Verify content by certificate ID"""
    certificate = ledger.get_certificate(certificate_id)
    
    if not certificate:
        return render_template('verify_result.html', result={
            'status': 'not_found',
            'status_icon': '❌',
            'status_message': 'Certificate Not Found',
            'status_color': '#FF0000',
            'certificate_id': certificate_id,
            'verification_timestamp': datetime.utcnow().isoformat(),
            'status_details': 'This certificate ID does not exist in our registry'
        })
    
    return render_template('verify_result.html', result={
        'certificate_found': True,
        'certificate_id': certificate_id,
        'creator_name': certificate.get('creator_name', 'Unknown'),
        'content_title': certificate.get('content_title', 'Untitled'),
        'registration_date': certificate.get('registration_date'),
        'verification_count': certificate.get('verification_count', 0),
        'status': 'id_valid',
        'status_icon': 'ℹ️',
        'status_message': 'Certificate ID Valid - Upload File to Complete Verification',
        'status_color': '#00FFFF',
        'status_details': 'Certificate ID found. Please upload the file to verify authenticity.',
        'verification_timestamp': datetime.utcnow().isoformat(),
        'certificate_data': {
            'pdf_url': url_for('creator.download_certificate', 
                             certificate_id=certificate_id),
            'qr_url': url_for('creator.download_qr',
                            certificate_id=certificate_id)
        }
    })

@verifier_bp.route('/api/check-hash', methods=['POST'])
def api_check_hash():
    """API endpoint to check hash against ledger"""
    data = request.json
    file_hash = data.get('hash', '')
    
    if not file_hash:
        return jsonify({'error': 'No hash provided'}), 400
    
    certificate = ledger.get_certificate_by_hash(file_hash)
    
    if certificate:
        return jsonify({
            'found': True,
            'certificate_id': certificate['certificate_id'],
            'creator_name': certificate.get('creator_name', 'Unknown'),
            'content_title': certificate.get('content_title', 'Untitled'),
            'registration_date': certificate.get('registration_date')
        })
    else:
        return jsonify({
            'found': False,
            'message': 'Hash not found in registry'
        })

@verifier_bp.route('/api/batch-verify', methods=['POST'])
def api_batch_verify():
    """API endpoint for batch verification"""
    try:
        files = request.files.getlist('files')
        results = []
        
        for file in files:
            if file.filename == '':
                continue
            
            file_id = str(uuid.uuid4())
            filename = f"{file_id}_{file.filename}"
            upload_path = os.path.join('uploads', filename)
            file.save(upload_path)
            
            file_hash = generate_hash(upload_path)
            
            certificate = ledger.get_certificate_by_hash(file_hash)
            
            result = {
                'filename': file.filename,
                'hash': file_hash,
                'registered': certificate is not None
            }
            
            if certificate:
                result.update({
                    'certificate_id': certificate['certificate_id'],
                    'creator_name': certificate.get('creator_name', 'Unknown'),
                    'status': 'registered'
                })
            else:
                result['status'] = 'not_registered'
            
            try:
                os.remove(upload_path)
            except:
                pass
            
            results.append(result)
        
        return jsonify({
            'success': True,
            'results': results,
            'total_files': len(results),
            'registered_count': sum(1 for r in results if r['registered'])
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
