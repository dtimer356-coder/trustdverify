"""
Certificate generation and management module
"""
import os
import uuid
from datetime import datetime
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, HRFlowable
from reportlab.lib.units import inch, mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.graphics import renderPDF
import qrcode
from PIL import Image as PILImage
import json

class CertificateGenerator:
    """Generate TrustDverify certificates"""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self.setup_styles()
        
    def setup_styles(self):
        """Setup custom styles for certificate"""
        
        # Main Title - TrustDverify Global
        self.styles.add(ParagraphStyle(
            name='MainTitle',
            parent=self.styles['Title'],
            fontSize=32,
            textColor=colors.HexColor('#00FFFF'),
            spaceAfter=8,
            alignment=1,  # Center
            fontName='Helvetica-Bold',
            leading=40
        ))
        
        # Subtitle - Certificate Type
        self.styles.add(ParagraphStyle(
            name='Subtitle',
            parent=self.styles['Normal'],
            fontSize=14,
            textColor=colors.HexColor('#9D4EDD'),
            spaceAfter=30,
            alignment=1,
            fontName='Helvetica-Oblique'
        ))
        
        # Section Header
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading3'],
            fontSize=13,
            textColor=colors.HexColor('#00FFFF'),
            spaceAfter=8,
            spaceBefore=15,
            fontName='Helvetica-Bold',
            borderColor=colors.HexColor('#00FFFF'),
            borderWidth=1,
            borderPadding=5,
            leftIndent=0
        ))
        
        # Info Label (untuk label seperti "Creator:", "Title:", dll)
        self.styles.add(ParagraphStyle(
            name='InfoLabel',
            parent=self.styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#888888'),
            fontName='Helvetica'
        ))
        
        # Info Value (untuk nilai seperti nama, title, dll)
        self.styles.add(ParagraphStyle(
            name='InfoValue',
            parent=self.styles['Normal'],
            fontSize=12,
            textColor=colors.HexColor('#FFFFFF'),
            fontName='Helvetica-Bold',
            spaceAfter=10
        ))
        
        # Hash Box Style
        self.styles.add(ParagraphStyle(
            name='HashBox',
            parent=self.styles['Code'],
            fontSize=9,
            textColor=colors.HexColor('#FF6B9D'),
            backColor=colors.HexColor('#1A1A2E'),
            borderColor=colors.HexColor('#FF6B9D'),
            borderWidth=1,
            borderPadding=10,
            fontName='Courier',
            alignment=1  # Center
        ))
        
        # Timestamp Style
        self.styles.add(ParagraphStyle(
            name='Timestamp',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#AAAAAA'),
            alignment=1,
            fontName='Helvetica-Oblique'
        ))
        
        # Footer Style
        self.styles.add(ParagraphStyle(
            name='CertificateFooter',
            parent=self.styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#666666'),
            alignment=1,
            fontName='Helvetica-Oblique',
            leading=14
        ))
        
        # Verification URL Style
        self.styles.add(ParagraphStyle(
            name='VerifyURL',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#00FFFF'),
            alignment=1,
            fontName='Helvetica',
            underline=True
        ))
    
    def create_certificate(self, certificate_data, output_path):
        """
        Create a professional PDF certificate dengan layout yang rapi
        
        Args:
            certificate_data: Dictionary containing certificate information
            output_path: Path to save the PDF
        """
        doc = SimpleDocTemplate(
            output_path,
            pagesize=letter,
            rightMargin=60,
            leftMargin=60,
            topMargin=50,
            bottomMargin=50
        )
        
        story = []
        
        # ========== HEADER SECTION ==========
        # Main Title
        story.append(Paragraph("TRUSTDVERIFY", self.styles['MainTitle']))
        story.append(Paragraph("GLOBAL", self.styles['MainTitle']))
        story.append(Paragraph("Content Authenticity Certificate", self.styles['Subtitle']))
        
        # Decorative line
        story.append(HRFlowable(
            width="100%",
            thickness=2,
            color=colors.HexColor('#00FFFF'),
            spaceBefore=10,
            spaceAfter=30,
            hAlign='CENTER'
        ))
        
        # ========== CERTIFICATE INFO SECTION ==========
        story.append(Paragraph("CERTIFICATE INFORMATION", self.styles['SectionHeader']))
        
        # Create table untuk info agar lebih rapi
        info_data = [
            [Paragraph("Certificate ID:", self.styles['InfoLabel']), 
             Paragraph(f"<b>{certificate_data['certificate_id']}</b>", self.styles['InfoValue'])],
            [Paragraph("Creator:", self.styles['InfoLabel']), 
             Paragraph(f"<b>{certificate_data['creator_name']}</b>", self.styles['InfoValue'])],
            [Paragraph("Content Title:", self.styles['InfoLabel']), 
             Paragraph(f"<b>{certificate_data['content_title']}</b>", self.styles['InfoValue'])],
        ]
        
        # Tambahkan email jika ada
        if certificate_data.get('creator_email'):
            info_data.append([
                Paragraph("Creator Email:", self.styles['InfoLabel']),
                Paragraph(f"<b>{certificate_data['creator_email']}</b>", self.styles['InfoValue'])
            ])
        
        # Tambahkan description jika ada
        if certificate_data.get('description'):
            info_data.append([
                Paragraph("Description:", self.styles['InfoLabel']),
                Paragraph(f"<b>{certificate_data['description'][:100]}{'...' if len(certificate_data.get('description', '')) > 100 else ''}</b>", 
                         self.styles['InfoValue'])
            ])
        
        info_table = Table(info_data, colWidths=[doc.width*0.3, doc.width*0.6])
        info_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (0, -1), 0),
            ('LEFTPADDING', (1, 0), (1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(info_table)
        story.append(Spacer(1, 20))
        
        # ========== DIGITAL FINGERPRINT SECTION ==========
        story.append(Paragraph("DIGITAL FINGERPRINT (SHA-256)", self.styles['SectionHeader']))
        
        hash_text = certificate_data['file_hash']
        # Split hash menjadi 2 baris agar tidak terlalu panjang
        hash_display = f"{hash_text[:32]}<br/>{hash_text[32:]}"
        
        story.append(Paragraph(f"<code>{hash_display}</code>", self.styles['HashBox']))
        story.append(Spacer(1, 10))
        
        # File info tambahan
        if certificate_data.get('file_size'):
            size_mb = certificate_data['file_size'] / (1024*1024)
            story.append(Paragraph(
                f"File Size: {size_mb:.2f} MB | Original Filename: {certificate_data.get('original_filename', 'N/A')}",
                self.styles['Timestamp']
            ))
        
        story.append(Spacer(1, 30))
        
        # ========== REGISTRATION TIMESTAMP ==========
        story.append(Paragraph("REGISTRATION DETAILS", self.styles['SectionHeader']))
        
        story.append(Paragraph(
            f"<b>Registered on:</b> {certificate_data['timestamp']}",
            self.styles['InfoValue']
        ))
        
        if certificate_data.get('registration_date'):
            story.append(Paragraph(
                f"<b>System Record:</b> {certificate_data['registration_date']}",
                self.styles['InfoValue']
            ))
        
        story.append(Spacer(1, 30))
        
        # ========== QR CODE SECTION ==========
        if 'qr_path' in certificate_data and os.path.exists(certificate_data['qr_path']):
            story.append(Paragraph("VERIFICATION", self.styles['SectionHeader']))
            
            # QR Code dengan border box
            qr_data = [[Image(certificate_data['qr_path'], width=2*inch, height=2*inch)]]
            qr_table = Table(qr_data, colWidths=[2.2*inch])
            qr_table.setStyle(TableStyle([
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BOX', (0, 0), (-1, -1), 2, colors.HexColor('#00FFFF')),
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#0A0A0F')),
                ('LEFTPADDING', (0, 0), (-1, -1), 10),
                ('RIGHTPADDING', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ]))
            
            story.append(qr_table)
            story.append(Spacer(1, 15))
            
            # Verification URL
            verify_url = certificate_data.get('verification_url', f"https://trustdverify.global/verify/{certificate_data['certificate_id']}")
            story.append(Paragraph(f"Scan QR or visit:", self.styles['Timestamp']))
            story.append(Paragraph(verify_url, self.styles['VerifyURL']))
            story.append(Spacer(1, 10))
            story.append(Paragraph("to verify authenticity instantly", self.styles['Timestamp']))
        
        story.append(Spacer(1, 40))
        
        # ========== FOOTER SECTION ==========
        # Decorative line
        story.append(HRFlowable(
            width="80%",
            thickness=1,
            color=colors.HexColor('#333333'),
            spaceBefore=20,
            spaceAfter=20,
            hAlign='CENTER'
        ))
        
        # Footer text
        footer_text = """
        <i>This certificate confirms the registration of digital content with <b>TrustDverify Global</b>.<br/>
        The SHA-256 hash serves as a unique digital fingerprint for verification purposes.<br/>
        This document is electronically generated and does not require a physical signature.</i>
        """
        story.append(Paragraph(footer_text, self.styles['CertificateFooter']))
        
        # Build PDF
        doc.build(story)
        
        return output_path
    
    def generate_certificate_id(self):
        """Generate a unique certificate ID"""
        return f"TDV-{uuid.uuid4().hex[:12].upper()}"
    
    def validate_certificate(self, certificate_id, file_hash):
        """Validate a certificate against ledger"""
        # This would typically check against the ledger
        # For now, return mock validation
        return {
            'valid': True,
            'certificate_id': certificate_id,
            'file_hash': file_hash,
            'timestamp': datetime.utcnow().isoformat()
        }

# Singleton instance
cert_generator = CertificateGenerator()
