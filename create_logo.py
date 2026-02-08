#!/usr/bin/env python3
"""
Create professional TrustDverify logo
"""
from PIL import Image, ImageDraw, ImageFont
import os

def create_professional_logo():
    """Create modern professional logo"""
    size = 300
    img = Image.new('RGB', (size, size), color='#0A0A0F')
    draw = ImageDraw.Draw(img)
    
    # Draw outer glow effect
    for i in range(1, 6):
        offset = i * 2
        draw.ellipse([40-offset, 40-offset, size-40+offset, size-40+offset], 
                    outline='#00FFFF', width=1)
    
    # Draw main circle with gradient
    for i in range(100, 0, -2):
        alpha = i / 100
        color = (
            int(0 * alpha + 157 * (1-alpha)),   # R: 0 → 157
            int(255 * alpha + 78 * (1-alpha)),  # G: 255 → 78
            int(255 * alpha + 221 * (1-alpha))  # B: 255 → 221
        )
        draw.ellipse([40+i, 40+i, size-40-i, size-40-i], 
                    outline=color, width=2)
    
    # Draw inner circle
    draw.ellipse([80, 80, size-80, size-80], fill='#1A1A2E')
    
    # Draw "D" letter (modern tech font style)
    try:
        # Try to load a modern font
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 120)
    except:
        try:
            font = ImageFont.truetype("arial.ttf", 120)
        except:
            # Create bold "D" manually
            font = ImageFont.load_default()
    
    # Draw "D" with outline
    text = "D"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    position = ((size - text_width) // 2 - 5, (size - text_height) // 2 - 20)
    
    # Draw outline
    for dx in [-2, 0, 2]:
        for dy in [-2, 0, 2]:
            if dx == 0 and dy == 0:
                continue
            draw.text((position[0] + dx, position[1] + dy), 
                     text, font=font, fill='#000000')
    
    # Draw main text
    draw.text(position, text, font=font, fill='#00FFFF')
    
    # Add "TRUST" text on top arc
    try:
        small_font = ImageFont.truetype("arial.ttf", 24)
        trust_text = "TRUST"
        trust_bbox = draw.textbbox((0, 0), trust_text, font=small_font)
        trust_width = trust_bbox[2] - trust_bbox[0]
        trust_position = ((size - trust_width) // 2, 50)
        draw.text(trust_position, trust_text, font=small_font, fill='#9D4EDD')
    except:
        pass
    
    # Add "VERIFY" text on bottom arc
    try:
        verify_text = "VERIFY"
        verify_bbox = draw.textbbox((0, 0), verify_text, font=small_font)
        verify_width = verify_bbox[2] - verify_bbox[0]
        verify_position = ((size - verify_width) // 2, size - 80)
        draw.text(verify_position, verify_text, font=small_font, fill='#9D4EDD')
    except:
        pass
    
    # Save logo
    os.makedirs('static', exist_ok=True)
    img.save('static/logo.png')
    print("✅ Professional logo created at static/logo.png")
    
    # Also create a smaller version for favicon
    favicon_size = 64
    favicon = img.resize((favicon_size, favicon_size), Image.Resampling.LANCZOS)
    favicon.save('static/favicon.png')
    print("✅ Favicon created at static/favicon.png")

if __name__ == '__main__':
    create_professional_logo()
