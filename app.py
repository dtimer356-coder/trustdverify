#!/usr/bin/env python3
"""
TrustDverify Global - Main Application
Complete content authenticity verification platform
"""
import warnings
warnings.filterwarnings('ignore', message='Could not initialize NNPACK')

import os
import sys
from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for
from werkzeug.utils import secure_filename
import json
import uuid
import hashlib
from datetime import datetime, timezone
import qrcode
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as ReportLabImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cv2

# RENDER: Deteksi environment Render
IS_RENDER = os.environ.get('RENDER', False) or os.environ.get('RENDER_SERVICE_ID') or os.environ.get('PORT')

# RENDER: Setup base directory
if IS_RENDER:
    # Di Render, gunakan /tmp untuk file temporary atau current directory
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    # RENDER: Gunakan /tmp untuk uploads karena lebih reliable di Render
    UPLOAD_DIR = '/tmp/trustdverify_uploads'
    LEDGER_DIR = '/tmp/trustdverify_ledger'
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    UPLOAD_DIR = 'uploads'
    LEDGER_DIR = 'ledger'

# Import dari core (semua business logic)
from core import watermark_engine, analyze_ai_risk, generate_ela_image, get_ela_report, analyze_forensic

app = Flask(__name__)

# RENDER: Configuration dengan path yang dinamis
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'trustdverify-global-secure-key-2024')
app.config['UPLOAD_FOLDER'] = UPLOAD_DIR
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'pdf', 'webp'}

# RENDER: Ensure directories exist dengan path yang benar
for dir_path in [UPLOAD_DIR, LEDGER_DIR, 'static/qr_codes', 'static/certificates', 'static/ela_results']:
    os.makedirs(dir_path, exist_ok=True)

# RENDER: Initialize ledger files dengan path dinamis
certs_file = os.path.join(LEDGER_DIR, 'certificates.json')
creators_file = os.path.join(LEDGER_DIR, 'creators.json')

if not os.path.exists(certs_file):
    with open(certs_file, 'w') as f:
        json.dump([], f, indent=2)

if not os.path.exists(creators_file):
    with open(creators_file, 'w') as f:
        json.dump({}, f, indent=2)

# Ledger Management
class LedgerManager:
    # RENDER: Tambahkan parameter ledger_dir
    def __init__(self, ledger_dir=None):
        if ledger_dir:
            self.ledger_dir = ledger_dir
        else:
            self.ledger_dir = LEDGER_DIR
            
        self.certificates_file = os.path.join(self.ledger_dir, 'certificates.json')
        self.creators_file = os.path.join(self.ledger_dir, 'creators.json')
        
        # RENDER: Pastikan directory exists
        os.makedirs(self.ledger_dir, exist_ok=True)
        
        # RENDER: Initialize files if not exist
        if not os.path.exists(self.certificates_file):
            with open(self.certificates_file, 'w') as f:
                json.dump([], f)
        if not os.path.exists(self.creators_file):
            with open(self.creators_file, 'w') as f:
                json.dump({}, f)
    
    def get_all_certificates(self):
        try:
            with open(self.certificates_file, 'r') as f:
                return json.load(f)
        except:
            return []
    
    def get_certificate(self, cert_id):
        for cert in self.get_all_certificates():
            if cert.get('certificate_id') == cert_id:
                return cert
        return None
    
    def get_certificate_by_hash(self, file_hash):
        for cert in self.get_all_certificates():
            if cert.get('file_hash') == file_hash:
                return cert
        return None
    
    def add_certificate(self, certificate_data):
        certificates = self.get_all_certificates()
        certificates.append(certificate_data)
        with open(self.certificates_file, 'w') as f:
            json.dump(certificates, f, indent=2)
        return True
    
    def increment_verification(self, cert_id):
        certificates = self.get_all_certificates()
        for cert in certificates:
            if cert.get('certificate_id') == cert_id:
                cert['verification_count'] = cert.get('verification_count', 0) + 1
                cert['last_verification'] = datetime.now(timezone.utc).isoformat()
                with open(self.certificates_file, 'w') as f:
                    json.dump(certificates, f, indent=2)
                return True
        return False

    def delete_certificate(self, certificate_id):
        """
        Delete certificate by ID - menghapus dari ledger dan file terkait
        """
        certificates = self.get_all_certificates()
        
        # Cari certificate yang akan dihapus
        certificate_to_delete = None
        for cert in certificates:
            if cert.get('certificate_id') == certificate_id:
                certificate_to_delete = cert
                break
        
        if not certificate_to_delete:
            return {
                'success': False,
                'error': f'Certificate {certificate_id} not found',
                'deleted_files': []
            }
        
        # Hapus dari list
        certificates.remove(certificate_to_delete)
        with open(self.certificates_file, 'w') as f:
            json.dump(certificates, f, indent=2)
        
        # Track file yang berhasil dihapus
        deleted_files = []
        failed_files = []
        
        # Hapus file-file terkait
        files_to_delete = [
            ('file_path', 'original upload'),
            ('signed_file_path', 'signed/watermarked file'),
            ('qr_path', 'QR code'),
            ('pdf_path', 'PDF certificate')
        ]
        
        for file_key, file_desc in files_to_delete:
            file_path = certificate_to_delete.get(file_key)
            if file_path and isinstance(file_path, str) and os.path.exists(file_path):
                try:
                    os.remove(file_path)
                    deleted_files.append({
                        'type': file_desc,
                        'path': file_path
                    })
                except Exception as e:
                    failed_files.append({
                        'type': file_desc,
                        'path': file_path,
                        'error': str(e)
                    })
        
        return {
            'success': True,
            'certificate_id': certificate_id,
            'deleted_files': deleted_files,
            'failed_files': failed_files,
            'message': f'Certificate {certificate_id} successfully deleted'
        }
    
    def get_statistics(self):
        certificates = self.get_all_certificates()
        total = len(certificates)
        verifications = sum(c.get('verification_count', 0) for c in certificates)
        
        monthly_counts = {}
        for cert in certificates:
            date = cert.get('registration_date', '')[:7]
            if date:
                monthly_counts[date] = monthly_counts.get(date, 0) + 1
        
        return {
            'total_certificates': total,
            'total_verifications': verifications,
            'average_verifications': verifications / max(total, 1),
            'monthly_counts': monthly_counts
        }

# RENDER: Initialize ledger dengan path yang benar
ledger = LedgerManager(ledger_dir=LEDGER_DIR)

# Helper Functions
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def generate_file_hash(file_path):
    """Generate SHA256 hash of file"""
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b''):
            sha256.update(chunk)
    return sha256.hexdigest()

def generate_qr_code(certificate_id, verification_url):
    """Generate QR code for certificate with styling"""
    qr_path = f'static/qr_codes/{certificate_id}_qr.png'
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=12,
        border=4,
    )
    qr.add_data(verification_url)
    qr.make(fit=True)
    
    qr_img = qr.make_image(fill_color="#00FFFF", back_color="#0A0A0F")
    
    logo_path = 'static/logo.png'
    if os.path.exists(logo_path):
        try:
            logo = Image.open(logo_path)
            logo_size = qr_img.size[0] // 5
            logo = logo.resize((logo_size, logo_size), Image.Resampling.LANCZOS)
            
            img_width, img_height = qr_img.size
            logo_pos = ((img_width - logo_size) // 2, (img_height - logo_size) // 2)
            
            mask = Image.new('L', (logo_size, logo_size), 0)
            draw = ImageDraw.Draw(mask)
            draw.ellipse((0, 0, logo_size, logo_size), fill=255)
            
            qr_img.paste(logo, logo_pos, mask)
        except Exception as e:
            print(f"Could not add logo to QR: {e}")
    
    qr_img.save(qr_path)
    return qr_path

def create_certificate_pdf(certificate_id, creator_name, content_title, file_hash, timestamp, qr_path=None):
    """Create professional PDF certificate"""
    pdf_path = f'static/certificates/{certificate_id}_certificate.pdf'
    
    doc = SimpleDocTemplate(pdf_path, pagesize=letter,
                          rightMargin=72, leftMargin=72,
                          topMargin=72, bottomMargin=72)
    
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        name='CertificateTitle',
        parent=styles['Title'],
        fontSize=28,
        textColor=colors.HexColor('#00FFFF'),
        alignment=1,
        spaceAfter=30,
        fontName='Helvetica-Bold'
    )
    
    subtitle_style = ParagraphStyle(
        name='CertificateSubtitle',
        parent=styles['Heading2'],
        fontSize=18,
        textColor=colors.HexColor('#9D4EDD'),
        alignment=1,
        spaceAfter=40
    )
    
    header_style = ParagraphStyle(
        name='CertificateHeader',
        parent=styles['Heading3'],
        fontSize=14,
        textColor=colors.HexColor('#FFFFFF'),
        spaceAfter=6
    )
    
    body_style = ParagraphStyle(
        name='CertificateBody',
        parent=styles['BodyText'],
        fontSize=12,
        textColor=colors.HexColor('#CCCCCC'),
        spaceAfter=12
    )
    
    hash_style = ParagraphStyle(
        name='CertificateHash',
        parent=styles['Code'],
        fontSize=10,
        textColor=colors.HexColor('#FF6B9D'),
        backColor=colors.HexColor('#1A1A2E'),
        borderPadding=8,
        fontName='Courier'
    )
    
    story = []
    
    story.append(Paragraph("TRUSTDVERIFY GLOBAL", title_style))
    story.append(Paragraph("Content Authenticity Certificate", subtitle_style))
    story.append(Spacer(1, 30))
    
    info = f"""
    <b>Certificate ID:</b> {certificate_id}<br/>
    <b>Creator:</b> {creator_name}<br/>
    <b>Content Title:</b> {content_title}<br/>
    <b>Registration Date:</b> {timestamp}<br/>
    """
    story.append(Paragraph(info, body_style))
    story.append(Spacer(1, 30))
    
    story.append(Paragraph("<b>Digital Fingerprint (SHA256):</b>", header_style))
    story.append(Paragraph(f"<code>{file_hash}</code>", hash_style))
    story.append(Spacer(1, 40))
    
    if qr_path and os.path.exists(qr_path):
        story.append(Paragraph("<b>Verification QR Code:</b>", header_style))
        qr_img = ReportLabImage(qr_path, width=2.5*inch, height=2.5*inch)
        qr_img.hAlign = 'CENTER'
        story.append(qr_img)
        story.append(Spacer(1, 15))
        story.append(Paragraph("Scan QR code to verify authenticity", 
                              ParagraphStyle(name='QRNote', parent=styles['BodyText'],
                                            fontSize=10, textColor=colors.gray, alignment=1)))
    
    story.append(Spacer(1, 50))
    
    footer = Paragraph(
        "<i>This certificate confirms the registration of digital content with TrustDverify Global.<br/>"
        "The SHA256 hash serves as a unique digital fingerprint for verification purposes.</i>",
        ParagraphStyle(
            name='Footer',
            parent=styles['BodyText'],
            fontSize=9,
            textColor=colors.gray,
            alignment=1
        )
    )
    story.append(footer)
    
    doc.build(story)
    return pdf_path

# ========================== ROUTES ==========================

@app.route('/')
def index():
    """Main landing page"""
    stats = ledger.get_statistics()
    return render_template('index.html', stats=stats)

@app.route('/upload', methods=['POST'])
def upload_file():
    """API endpoint for file upload and analysis"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename):
        file_id = str(uuid.uuid4())
        secure_name = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{file_id}_{secure_name}")
        file.save(file_path)
        
        file_hash = generate_file_hash(file_path)
        
        existing = ledger.get_certificate_by_hash(file_hash)
        if existing:
            return jsonify({
                'status': 'already_registered',
                'certificate_id': existing['certificate_id'],
                'url': f"/verify/{existing['certificate_id']}"
            })
        
        analysis = analyze_ai_risk(file_path)
        
        return jsonify({
            'status': 'success',
            'file_id': file_id,
            'filename': file.filename,
            'hash': file_hash,
            'analysis': analysis,
            'upload_url': f"/creator/register/{file_id}"
        })
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/creator')
def creator_dashboard():
    """Creator registration dashboard"""
    return render_template('creator.html')

@app.route('/creator/register/<file_id>')
def register_content(file_id):
    """Registration form for new content"""
    return render_template('cert.html', file_id=file_id)

@app.route('/creator/process-registration', methods=['POST'])
def process_registration():
    """Process content registration with watermarking"""
    try:
        data = request.json
        file_id = data.get('file_id')
        creator_name = data.get('creator_name', 'Anonymous')
        creator_email = data.get('creator_email', '')
        content_title = data.get('content_title', 'Untitled')
        description = data.get('description', '')
        
        if not file_id:
            return jsonify({'error': 'File ID is required'}), 400
        
        file_path = None
        original_filename = None
        for filename in os.listdir(app.config['UPLOAD_FOLDER']):
            if filename.startswith(file_id):
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                original_filename = filename[len(file_id)+1:]
                break
        
        if not file_path:
            return jsonify({'error': 'File not found'}), 404
        
        file_hash = generate_file_hash(file_path)
        
        existing = ledger.get_certificate_by_hash(file_hash)
        if existing:
            return jsonify({
                'error': 'Content already registered',
                'certificate_id': existing['certificate_id']
            }), 400
        
        certificate_id = f"TDV-{uuid.uuid4().hex[:12].upper()}"
        timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
        
        verification_url = f"{request.host_url}verify/{certificate_id}"
        qr_path = generate_qr_code(certificate_id, verification_url)
        
        pdf_path = create_certificate_pdf(
            certificate_id=certificate_id,
            creator_name=creator_name,
            content_title=content_title,
            file_hash=file_hash,
            timestamp=timestamp,
            qr_path=qr_path
        )
        
        ai_analysis = analyze_ai_risk(file_path)
        
        certificate_data = {
            'certificate_id': certificate_id,
            'creator_name': creator_name,
            'creator_email': creator_email,
            'content_title': content_title,
            'description': description,
            'original_filename': original_filename or os.path.basename(file_path),
            'file_hash': file_hash,
            'registration_date': datetime.now(timezone.utc).isoformat()
        }
        
        signed_file_path = watermark_engine.create_signed_copy(file_path, certificate_data)
        
        certificate_data.update({
            'file_path': file_path,
            'signed_file_path': signed_file_path,
            'qr_path': qr_path,
            'pdf_path': pdf_path,
            'ai_analysis': ai_analysis,
            'verification_count': 0
        })
        
        ledger.add_certificate(certificate_data)
        
        file_ext = os.path.splitext(original_filename or file_path)[1].lower()
        download_filename = f"TrustDverify_{certificate_id}{file_ext}"
        
        return jsonify({
            'success': True,
            'certificate_id': certificate_id,
            'pdf_url': f"/download/certificate/{certificate_id}",
            'qr_url': f"/download/qr/{certificate_id}",
            'signed_file_url': f"/download/signed/{certificate_id}",
            'verification_url': verification_url,
            'ai_risk_score': ai_analysis.get('risk_score', 0),
            'download_filename': download_filename
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/download/certificate/<certificate_id>')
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
            download_name=f"TrustDverify_Certificate_{certificate_id}.pdf"
        )
    return "Certificate file not found", 404

@app.route('/download/qr/<certificate_id>')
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
            download_name=f"TrustDverify_QR_{certificate_id}.png"
        )
    return "QR code not found", 404

@app.route('/download/signed/<certificate_id>')
def download_signed_file(certificate_id):
    """Download watermarked/signed version of file"""
    certificate = ledger.get_certificate(certificate_id)
    if not certificate:
        return "Certificate not found", 404
    
    signed_path = certificate.get('signed_file_path')
    original_path = certificate.get('file_path')
    
    download_path = signed_path if signed_path and os.path.exists(signed_path) else original_path
    
    if download_path and os.path.exists(download_path):
        original_filename = certificate.get('original_filename', 'file')
        file_ext = os.path.splitext(original_filename)[1]
        
        return send_file(
            download_path,
            as_attachment=True,
            download_name=f"TrustDverify_Signed_{certificate_id}{file_ext}"
        )
    
    return "Signed file not found", 404

@app.route('/creator/certificate/<certificate_id>/download')
def creator_download_certificate(certificate_id):
    """Alias for download_certificate"""
    return download_certificate(certificate_id)

@app.route('/creator/certificate/<certificate_id>/qr')
def creator_download_qr(certificate_id):
    """Alias for download_qr"""
    return download_qr(certificate_id)

@app.route('/verify')
def verify_home():
    """Verification portal home"""
    return render_template('verify.html')

@app.route('/verify/process', methods=['POST'])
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
        secure_name = secure_filename(file.filename)
        upload_path = os.path.join(app.config['UPLOAD_FOLDER'], f"verify_{file_id}_{secure_name}")
        file.save(upload_path)
        
        uploaded_hash = generate_file_hash(upload_path)
        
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
            'verification_timestamp': datetime.now(timezone.utc).isoformat()
        }
        
        if certificate and hash_match and id_match:
            ledger.increment_verification(certificate_id)
            
            verification_result.update({
                'creator_name': certificate.get('creator_name', 'Unknown'),
                'content_title': certificate.get('content_title', 'Untitled'),
                'registration_date': certificate.get('registration_date', ''),
                'verification_count': certificate.get('verification_count', 0) + 1,
                'registered_hash': certificate.get('file_hash', '')
            })
            
            if watermark_match:
                verification_result['status'] = 'authentic_watermarked'
                verification_result['status_icon'] = '🔒✅'
                verification_result['status_message'] = 'Content Verified (Watermarked)'
                verification_result['status_color'] = '#00FF00'
                verification_result['status_details'] = 'Digital watermark detected and hash matches'
            else:
                verification_result['status'] = 'authentic'
                verification_result['status_icon'] = '✅'
                verification_result['status_message'] = 'Content Verified'
                verification_result['status_color'] = '#00FF00'
                verification_result['status_details'] = 'File hash matches registered version'
            
            verification_result['certificate_data'] = {
                'pdf_url': f"/download/certificate/{certificate_id}",
                'qr_url': f"/download/qr/{certificate_id}",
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
        
        # AI Analysis dari core.ai_classifier
        # Forensic Analysis (Advanced)
        forensic_result = analyze_forensic(upload_path)
        verification_result['forensic_analysis'] = forensic_result

        # Legacy AI analysis untuk backward compatibility
        ai_analysis = analyze_ai_risk(upload_path)
        verification_result['ai_analysis'] = ai_analysis

        # ELA Analysis (sudah termasuk dalam forensic, tapi tetap untuk backward compatibility)
        if file.filename.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
            ela_report = get_ela_report(upload_path)
            verification_result['ela_analysis'] = ela_report
            if ela_report.get('success'):
                verification_result['ela_image'] = ela_report.get('ela_image_url')
        
        # Cleanup
        try:
            os.remove(upload_path)
        except:
            pass
        
        return render_template('verify_result.html', result=verification_result)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/verify/<certificate_id>')
def verify_by_id(certificate_id):
    """Verify content by certificate ID only"""
    certificate = ledger.get_certificate(certificate_id)
    
    if not certificate:
        return render_template('verify_result.html', result={
            'status': 'not_found',
            'status_icon': '❌',
            'status_message': 'Certificate Not Found',
            'status_color': '#FF0000',
            'certificate_id': certificate_id,
            'verification_timestamp': datetime.now(timezone.utc).isoformat()
        })
    
    return render_template('verify_result.html', result={
        'certificate_found': True,
        'certificate_id': certificate_id,
        'creator_name': certificate.get('creator_name', 'Unknown'),
        'content_title': certificate.get('content_title', 'Untitled'),
        'registration_date': certificate.get('registration_date', ''),
        'verification_count': certificate.get('verification_count', 0),
        'status': 'registered',
        'status_icon': 'ℹ️',
        'status_message': 'Content Registered - Upload File to Verify',
        'status_color': '#00FFFF',
        'verification_timestamp': datetime.now(timezone.utc).isoformat(),
        'certificate_data': {
            'pdf_url': f"/download/certificate/{certificate_id}",
            'qr_url': f"/download/qr/{certificate_id}"
        }
    })

@app.route('/admin')
def admin_dashboard():
    """Admin dashboard"""
    certificates = ledger.get_all_certificates()
    stats = ledger.get_statistics()
    return render_template('admin.html', 
                         certificates=certificates, 
                         stats=stats,
                         total_certificates=len(certificates))

@app.route('/admin/api/certificate/<certificate_id>', methods=['DELETE'])
def admin_delete_certificate(certificate_id):
    """Admin endpoint untuk menghapus certificate dan file terkait"""
    try:
        result = ledger.delete_certificate(certificate_id)
        
        if result['success']:
            return jsonify({
                'success': True,
                'message': result['message'],
                'deleted_files': result['deleted_files'],
                'failed_files': result.get('failed_files', []),
                'certificate_id': certificate_id
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': result['error']
            }), 404
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'Failed to delete certificate: {str(e)}'
        }), 500

@app.route('/api/certificates')
def api_certificates():
    """API endpoint for certificates data"""
    certificates = ledger.get_all_certificates()
    return jsonify({
        'certificates': certificates,
        'total': len(certificates)
    })

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'TrustDverify Global',
        'version': '1.0.0',
        'python_version': f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        'numpy_version': np.__version__,
        'opencv_version': cv2.__version__,
        'timestamp': datetime.now(timezone.utc).isoformat()
    })

@app.route('/test')
def test_page():
    """System test page"""
    stats = ledger.get_statistics()
    return f'''
    <html>
        <head>
            <title>TrustDverify Test</title>
            <script src="https://cdn.tailwindcss.com "></script>
            <style>
                body {{ background: linear-gradient(135deg, #0A0A0F 0%, #12121F 50%, #1A1A2F 100%); }}
            </style>
        </head>
        <body class="text-gray-200 font-sans p-8">
            <div class="max-w-4xl mx-auto">
                <div class="bg-gray-900/50 backdrop-blur-sm border border-cyan-400/20 rounded-2xl p-8 mb-8">
                    <h1 class="text-4xl font-bold mb-6 text-center" style="background: linear-gradient(90deg, #00FFFF 0%, #9D4EDD 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
                        ✅ TrustDverify Global - System Test
                    </h1>
                    
                    <div class="grid grid-cols-1 md:grid-cols-2 gap-8 mb-8">
                        <div class="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
                            <h2 class="text-2xl font-bold mb-4 text-cyan-400">System Information</h2>
                            <ul class="space-y-3">
                                <li class="flex justify-between">
                                    <span class="text-gray-400">Python Version:</span>
                                    <span class="font-bold">{sys.version.split()[0]}</span>
                                </li>
                                <li class="flex justify-between">
                                    <span class="text-gray-400">NumPy Version:</span>
                                    <span class="font-bold text-green-400">{np.__version__}</span>
                                </li>
                                <li class="flex justify-between">
                                    <span class="text-gray-400">OpenCV Version:</span>
                                    <span class="font-bold text-green-400">{cv2.__version__}</span>
                                </li>
                                <li class="flex justify-between">
                                    <span class="text-gray-400">Total Certificates:</span>
                                    <span class="font-bold text-cyan-400">{stats["total_certificates"]}</span>
                                </li>
                            </ul>
                        </div>
                        
                        <div class="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
                            <h2 class="text-2xl font-bold mb-4 text-purple-400">Quick Actions</h2>
                            <div class="space-y-4">
                                <a href="/" class="block w-full py-4 bg-gradient-to-r from-cyan-500 to-cyan-600 rounded-xl font-bold text-center hover:from-cyan-600 hover:to-cyan-700 transition transform hover:-translate-y-1">
                                    Go to Homepage
                                </a>
                                <a href="/creator" class="block w-full py-4 bg-gradient-to-r from-purple-500 to-purple-600 rounded-xl font-bold text-center hover:from-purple-600 hover:to-purple-700 transition transform hover:-translate-y-1">
                                    Register Content
                                </a>
                                <a href="/verify" class="block w-full py-4 border border-cyan-400/30 rounded-xl font-bold text-center hover:border-cyan-400/50 hover:bg-cyan-400/10 transition">
                                    Verify Content
                                </a>
                            </div>
                        </div>
                    </div>
                    
                    <div class="bg-gray-800/50 rounded-xl p-6 border border-gray-700">
                        <h2 class="text-2xl font-bold mb-4 text-green-400">Feature Status</h2>
                        <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
                            <div class="bg-green-400/10 border border-green-400/30 rounded-lg p-4 text-center">
                                <div class="text-2xl mb-2">✅</div>
                                <div class="font-semibold">Content Registration</div>
                            </div>
                            <div class="bg-green-400/10 border border-green-400/30 rounded-lg p-4 text-center">
                                <div class="text-2xl mb-2">✅</div>
                                <div class="font-semibold">SHA256 Hashing</div>
                            </div>
                            <div class="bg-green-400/10 border border-green-400/30 rounded-lg p-4 text-center">
                                <div class="text-2xl mb-2">✅</div>
                                <div class="font-semibold">QR Code Generation</div>
                            </div>
                            <div class="bg-green-400/10 border border-green-400/30 rounded-lg p-4 text-center">
                                <div class="text-2xl mb-2">✅</div>
                                <div class="font-semibold">PDF Certificates</div>
                            </div>
                            <div class="bg-green-400/10 border border-green-400/30 rounded-lg p-4 text-center">
                                <div class="text-2xl mb-2">✅</div>
                                <div class="font-semibold">AI Analysis</div>
                            </div>
                            <div class="bg-green-400/10 border border-green-400/30 rounded-lg p-4 text-center">
                                <div class="text-2xl mb-2">✅</div>
                                <div class="font-semibold">ELA Forensics</div>
                            </div>
                            <div class="bg-green-400/10 border border-green-400/30 rounded-lg p-4 text-center">
                                <div class="text-2xl mb-2">✅</div>
                                <div class="font-semibold">Dark UI</div>
                            </div>
                            <div class="bg-green-400/10 border border-green-400/30 rounded-lg p-4 text-center">
                                <div class="text-2xl mb-2">✅</div>
                                <div class="font-semibold">Admin Dashboard</div>
                            </div>
                        </div>
                    </div>
                    
                    <div class="mt-8 text-center text-gray-400">
                        <p>All systems operational. TrustDverify Global is ready for production use.</p>
                        <p class="mt-2 text-sm">Check <a href="/health" class="text-cyan-400 hover:text-cyan-300">/health</a> for API status</p>
                    </div>
                </div>
            </div>
        </body>
    </html>
    '''

# RENDER: Update bagian main untuk production
if __name__ == '__main__':
    # RENDER: Gunakan PORT dari environment variable (Render menyediakan ini)
    port = int(os.environ.get('PORT', 5000))
    
    # RENDER: Create directories on startup
    for dir_path in [UPLOAD_DIR, LEDGER_DIR, 'static/qr_codes', 'static/certificates', 'static/ela_results']:
        os.makedirs(dir_path, exist_ok=True)
    
    # RENDER: Initialize ledger files
    certs_file = os.path.join(LEDGER_DIR, 'certificates.json')
    creators_file = os.path.join(LEDGER_DIR, 'creators.json')
    
    if not os.path.exists(certs_file):
        with open(certs_file, 'w') as f:
            json.dump([], f, indent=2)
    
    if not os.path.exists(creators_file):
        with open(creators_file, 'w') as f:
            json.dump({}, f, indent=2)
    
    print(f"""
    ╔═══════════════════════════════════════════════╗
    ║     TrustDverify Global - Starting Server     ║
    ╚═══════════════════════════════════════════════╝
    
    🌐 Server: http://0.0.0.0:{port}
    🐍 Python: {sys.version.split()[0]}
    🧮 NumPy: {np.__version__}
    🤖 OpenCV: {cv2.__version__}
    📊 Certificates: {len(ledger.get_all_certificates())}
    🖥️  Environment: {'Render Production' if IS_RENDER else 'Local Development'}
    
    📍 Quick Links:
    • Homepage: http://localhost:{port}/
    • Test Page: http://localhost:{port}/test
    • Creator Portal: http://localhost:{port}/creator
    • Verification: http://localhost:{port}/verify
    • Admin: http://localhost:{port}/admin
    • Health: http://localhost:{port}/health
    
    🚀 All features enabled:
    ✅ Content registration with certificates
    ✅ AI/deepfake detection with OpenCV
    ✅ Error Level Analysis (ELA)
    ✅ PDF generation with QR codes
    ✅ Dark futuristic UI
    ✅ Admin dashboard
    ✅ Digital Watermarking System
    
    Press Ctrl+C to stop the server
    """)
    
    # RENDER: Gunakan host='0.0.0.0' agar bisa diakses publik
    app.run(host='0.0.0.0', port=port, debug=not IS_RENDER)
