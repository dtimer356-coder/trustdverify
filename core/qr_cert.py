"""
QR code generation and certificate utilities
"""
import qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers import RoundedModuleDrawer
from qrcode.image.styles.colormasks import RadialGradiantColorMask
import os
from PIL import Image, ImageDraw, ImageFont
import hashlib
from datetime import datetime

def generate_qr_code(certificate_id: str, verification_url: str, 
                    output_dir: str = 'static/qr_codes') -> str:
    """
    Generate QR code for certificate verification
    
    Args:
        certificate_id: Certificate ID
        verification_url: Full verification URL
        output_dir: Output directory
    
    Returns:
        Path to generated QR code image
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # Create QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    
    qr.add_data(verification_url)
    qr.make(fit=True)
    
    # Create styled image with gradient colors
    img = qr.make_image(
        image_factory=StyledPilImage,
        module_drawer=RoundedModuleDrawer(),
        color_mask=RadialGradiantColorMask(
            back_color=(255, 255, 255),
            center_color=(0, 255, 255),  # Cyan
            edge_color=(138, 43, 226)    # Purple
        )
    )
    
    # Add TrustDverify logo in center
    try:
        logo_path = 'static/logo.png'
        if os.path.exists(logo_path):
            logo = Image.open(logo_path)
            logo_size = img.size[0] // 4
            logo = logo.resize((logo_size, logo_size), Image.Resampling.LANCZOS)
            
            # Calculate position
            img_width, img_height = img.size
            logo_pos = ((img_width - logo_size) // 2, (img_height - logo_size) // 2)
            
            # Create a circular mask for the logo
            mask = Image.new('L', (logo_size, logo_size), 0)
            draw = ImageDraw.Draw(mask)
            draw.ellipse((0, 0, logo_size, logo_size), fill=255)
            
            # Paste logo with mask
            img.paste(logo, logo_pos, mask)
    except Exception as e:
        print(f"Could not add logo to QR code: {e}")
    
    # Add certificate ID text at bottom
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except:
        font = ImageFont.load_default()
    
    text = f"ID: {certificate_id}"
    text_bbox = draw.textbbox((0, 0), text, font=font)
    text_width = text_bbox[2] - text_bbox[0]
    text_position = ((img.size[0] - text_width) // 2, img.size[1] - 30)
    
    # Draw text with shadow
    shadow_color = (0, 0, 0, 128)
    text_color = (0, 255, 255)
    
    # Shadow
    draw.text((text_position[0] + 2, text_position[1] + 2), 
              text, font=font, fill=shadow_color)
    # Main text
    draw.text(text_position, text, font=font, fill=text_color)
    
    # Save QR code
    output_path = os.path.join(output_dir, f"{certificate_id}_qr.png")
    img.save(output_path, 'PNG', optimize=True)
    
    return output_path

def create_certificate_pdf(certificate_id: str, creator_name: str, 
                          content_title: str, file_hash: str, 
                          timestamp: str, qr_path: str,
                          output_dir: str = 'static/certificates') -> str:
    """
    Create PDF certificate
    
    Args:
        certificate_id: Certificate ID
        creator_name: Creator's name
        content_title: Content title
        file_hash: File hash
        timestamp: Registration timestamp
        qr_path: Path to QR code image
        output_dir: Output directory
    
    Returns:
        Path to generated PDF certificate
    """
    os.makedirs(output_dir, exist_ok=True)
    
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
    from reportlab.lib.units import inch
    from reportlab.pdfgen import canvas
    
    output_path = os.path.join(output_dir, f"{certificate_id}_certificate.pdf")
    
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=72
    )
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    styles.add(ParagraphStyle(
        name='TitleStyle',
        parent=styles['Title'],
        fontSize=24,
        textColor=colors.HexColor('#00FFFF'),
        spaceAfter=12,
        alignment=1,
        fontName='Helvetica-Bold'
    ))
    
    styles.add(ParagraphStyle(
        name='HeaderStyle',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#FFFFFF'),
        spaceAfter=6,
        fontName='Helvetica-Bold'
    ))
    
    styles.add(ParagraphStyle(
        name='BodyStyle',
        parent=styles['BodyText'],
        fontSize=11,
        textColor=colors.HexColor('#CCCCCC'),
        spaceAfter=12,
        fontName='Helvetica'
    ))
    
    styles.add(ParagraphStyle(
        name='HashStyle',
        parent=styles['Code'],
        fontSize=9,
        textColor=colors.HexColor('#FF6B9D'),
        backColor=colors.HexColor('#1A1A2E'),
        borderPadding=5,
        fontName='Courier'
    ))
    
    # Build story
    story = []
    
    # Title
    title = Paragraph("TRUSTDVERIFY GLOBAL", styles['TitleStyle'])
    story.append(title)
    
    subtitle = Paragraph("Content Authenticity Certificate", styles['HeaderStyle'])
    story.append(subtitle)
    story.append(Spacer(1, 30))
    
    # Certificate Information
    cert_info = [
        ["Certificate ID:", certificate_id],
        ["Creator:", creator_name],
        ["Content Title:", content_title],
        ["Registration Date:", timestamp],
        ["Verification URL:", f"https://trustdverify.com/verify/{certificate_id}"]
    ]
    
    cert_table = Table(cert_info, colWidths=[2*inch, 4*inch])
    cert_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#1A1A2E')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#00FFFF')),
        ('TEXTCOLOR', (1, 0), (1, -1), colors.HexColor('#FFFFFF')),
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(cert_table)
    story.append(Spacer(1, 20))
    
    # Content Hash
    hash_title = Paragraph("Content Digital Fingerprint (SHA256):", styles['HeaderStyle'])
    story.append(hash_title)
    
    hash_content = Paragraph(f"<code>{file_hash}</code>", styles['HashStyle'])
    story.append(hash_content)
    story.append(Spacer(1, 20))
    
    # QR Code
    if os.path.exists(qr_path):
        qr_img = Image(qr_path, width=2.5*inch, height=2.5*inch)
        qr_img.hAlign = 'CENTER'
        story.append(qr_img)
        
        qr_note = Paragraph(
            "Scan QR code or visit verification URL to confirm authenticity",
            ParagraphStyle(
                name='QRNote',
                parent=styles['BodyText'],
                fontSize=9,
                textColor=colors.gray,
                alignment=1
            )
        )
        story.append(qr_note)
    
    story.append(Spacer(1, 30))
    
    # Footer
    footer = Paragraph(
        "<i>This certificate confirms the registration of digital content with TrustDverify Global. "
        "The SHA256 hash serves as a unique digital fingerprint. "
        "Any alteration to the content will result in a different hash, indicating tampering.</i>",
        ParagraphStyle(
            name='Footer',
            parent=styles['BodyText'],
            fontSize=8,
            textColor=colors.gray,
            alignment=1
        )
    )
    story.append(footer)
    
    # Legal notice
    legal = Paragraph(
        "TrustDverify Global provides content authenticity verification services. "
        "This certificate does not guarantee the truthfulness or accuracy of content, "
        "only that it matches the registered version.",
        ParagraphStyle(
            name='Legal',
            parent=styles['BodyText'],
            fontSize=7,
            textColor=colors.darkgray,
            alignment=1
        )
    )
    story.append(legal)
    
    # Build PDF
    doc.build(story)
    
    return output_path

def generate_certificate_id() -> str:
    """
    Generate unique certificate ID
    
    Returns:
        Certificate ID string
    """
    from datetime import datetime
    import uuid
    
    timestamp = datetime.utcnow().strftime('%Y%m%d')
    unique_id = uuid.uuid4().hex[:8].upper()
    return f"TDV-{timestamp}-{unique_id}"

def verify_qr_code(qr_image_path: str) -> str:
    """
    Extract data from QR code image
    
    Args:
        qr_image_path: Path to QR code image
    
    Returns:
        Extracted data or empty string
    """
    try:
        from pyzbar.pyzbar import decode
        from PIL import Image
        
        img = Image.open(qr_image_path)
        decoded = decode(img)
        
        if decoded:
            return decoded[0].data.decode('utf-8')
        return ""
    except ImportError:
        # Fallback if pyzbar not available
        print("pyzbar not installed, QR decoding disabled")
        return ""
    except Exception as e:
        print(f"Error decoding QR code: {e}")
        return ""
