#!/usr/bin/env python3
"""
TrustDverify Watermark Engine
Digital watermarking system for content authentication
Compatible with Python 3.13
"""
import os
import json
import base64
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import numpy as np
from io import BytesIO

class WatermarkEngine:
    def __init__(self):
        self.watermark_opacity = 0.6
        self.watermark_size_ratio = 0.15
        
    def create_signed_copy(self, file_path, certificate_data):
        """
        Create watermarked/signed copy of the original file
        Returns path to watermarked file
        """
        try:
            file_ext = os.path.splitext(file_path)[1].lower()
            output_dir = 'uploads/signed'
            os.makedirs(output_dir, exist_ok=True)
            
            cert_id = certificate_data.get('certificate_id', 'UNKNOWN')
            output_filename = f"signed_{cert_id}{file_ext}"
            output_path = os.path.join(output_dir, output_filename)
            
            # Handle different file types
            if file_ext in ['.jpg', '.jpeg', '.png', '.webp', '.bmp']:
                self._watermark_image(file_path, output_path, certificate_data)
            elif file_ext == '.pdf':
                # For PDF, create a companion watermarked image
                self._create_pdf_watermark_companion(file_path, output_path, certificate_data)
            else:
                # For other files, create a companion watermarked preview
                self._create_generic_watermark(file_path, output_path, certificate_data)
            
            return output_path
            
        except Exception as e:
            print(f"Error creating signed copy: {e}")
            # Return original if watermarking fails
            return file_path
    
    def _watermark_image(self, input_path, output_path, certificate_data):
        """Add visible and invisible watermarks to image"""
        try:
            with Image.open(input_path) as img:
                # Convert to RGBA if necessary
                if img.mode != 'RGBA':
                    img = img.convert('RGBA')
                
                # Create a copy for watermarking
                watermarked = img.copy()
                
                # Get certificate info
                cert_id = certificate_data.get('certificate_id', 'UNKNOWN')
                creator = certificate_data.get('creator_name', 'Unknown')
                title = certificate_data.get('content_title', 'Untitled')
                
                # Create visible watermark overlay
                overlay = Image.new('RGBA', img.size, (255, 255, 255, 0))
                draw = ImageDraw.Draw(overlay)
                
                # Try to load font, fallback to default
                try:
                    # Try system fonts
                    font_paths = [
                        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
                        '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
                        '/System/Library/Fonts/Helvetica.ttc',  # macOS
                        'C:\\Windows\\Fonts\\arial.ttf',  # Windows
                    ]
                    font = None
                    for fp in font_paths:
                        if os.path.exists(fp):
                            font = ImageFont.truetype(fp, size=40)
                            break
                    if not font:
                        font = ImageFont.load_default()
                except Exception:
                    font = ImageFont.load_default()
                
                # Watermark text
                watermark_text = f"TRUSTD VERIFY | {cert_id}"
                
                # Calculate text size using textbbox (Python 3.13 compatible)
                bbox = draw.textbbox((0, 0), watermark_text, font=font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]
                
                # Position: bottom right with padding
                padding = 20
                x = img.width - text_width - padding
                y = img.height - text_height - padding
                
                # Draw shadow
                draw.text((x+2, y+2), watermark_text, font=font, fill=(0, 0, 0, 128))
                # Draw main text
                draw.text((x, y), watermark_text, font=font, fill=(0, 255, 255, 200))
                
                # Add certificate info in smaller text at top left
                small_font = font.font_variant(size=20) if hasattr(font, 'font_variant') else font
                info_text = f"© {creator} | {title}"
                
                try:
                    info_bbox = draw.textbbox((0, 0), info_text, font=small_font)
                    info_width = info_bbox[2] - info_bbox[0]
                except:
                    info_width = len(info_text) * 10
                
                draw.text((10, 10), info_text, font=small_font, fill=(255, 255, 255, 180))
                
                # Composite the overlay onto the image
                watermarked = Image.alpha_composite(watermarked, overlay)
                
                # Add invisible watermark (steganography) - embed certificate ID in LSB
                watermarked = self._embed_invisible_watermark(watermarked, cert_id)
                
                # Convert to RGB for saving as JPEG (if needed)
                if watermarked.mode == 'RGBA':
                    # Create white background
                    background = Image.new('RGB', watermarked.size, (255, 255, 255))
                    background.paste(watermarked, mask=watermarked.split()[3])  # Use alpha channel as mask
                    watermarked = background
                else:
                    watermarked = watermarked.convert('RGB')
                
                # Save with high quality
                save_kwargs = {'quality': 95, 'optimize': True}
                if output_path.lower().endswith('.png'):
                    save_kwargs = {'optimize': True}
                
                watermarked.save(output_path, **save_kwargs)
                
        except Exception as e:
            print(f"Image watermark error: {e}")
            raise
    
    def _embed_invisible_watermark(self, img, cert_id):
        """Embed certificate ID in least significant bits of image"""
        try:
            # Convert to numpy array
            arr = np.array(img)
            
            # Encode certificate ID as bytes
            cert_bytes = cert_id.encode('utf-8')
            # Add length prefix and delimiter
            data = len(cert_bytes).to_bytes(2, 'big') + cert_bytes + b'END'
            
            # Convert to binary string
            binary = ''.join(format(byte, '08b') for byte in data)
            
            # Flatten image array
            flat = arr.flatten()
            
            # Embed in LSB of first channels
            for i, bit in enumerate(binary):
                if i < len(flat):
                    # Clear LSB and set to bit value
                    flat[i] = (flat[i] & 0xFE) | int(bit)
            
            # Reshape back
            watermarked_arr = flat.reshape(arr.shape)
            
            return Image.fromarray(watermarked_arr)
            
        except Exception as e:
            print(f"Invisible watermark error: {e}")
            return img  # Return original if fails
    
    def _create_pdf_watermark_companion(self, pdf_path, output_path, certificate_data):
        """Create a watermarked image companion for PDF files"""
        try:
            # Create a certificate image for PDF
            cert_id = certificate_data.get('certificate_id', 'UNKNOWN')
            
            # Create a new image with certificate info
            img = Image.new('RGB', (800, 600), color=(10, 10, 15))
            draw = ImageDraw.Draw(img)
            
            # Try to load fonts
            try:
                title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
                body_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
            except:
                title_font = ImageFont.load_default()
                body_font = ImageFont.load_default()
            
            # Draw certificate info
            y_pos = 50
            draw.text((50, y_pos), "TRUSTDVERIFY GLOBAL", font=title_font, fill=(0, 255, 255))
            y_pos += 80
            
            draw.text((50, y_pos), f"Certificate: {cert_id}", font=body_font, fill=(255, 255, 255))
            y_pos += 50
            
            draw.text((50, y_pos), f"Creator: {certificate_data.get('creator_name', 'Unknown')}", font=body_font, fill=(200, 200, 200))
            y_pos += 50
            
            draw.text((50, y_pos), f"Title: {certificate_data.get('content_title', 'Untitled')}", font=body_font, fill=(200, 200, 200))
            y_pos += 100
            
            draw.text((50, y_pos), "This is a digitally signed companion file for:", font=body_font, fill=(150, 150, 150))
            y_pos += 40
            draw.text((50, y_pos), os.path.basename(pdf_path), font=body_font, fill=(255, 255, 255))
            
            # Add border
            draw.rectangle([(10, 10), (790, 590)], outline=(0, 255, 255), width=3)
            
            # Save as PNG (change extension)
            png_path = output_path.rsplit('.', 1)[0] + '.png'
            img.save(png_path, quality=95)
            
            # Also save the original PDF with "_signed" prefix
            import shutil
            pdf_output = output_path.rsplit('.', 1)[0] + '.pdf'
            shutil.copy2(pdf_path, pdf_output)
            
            return png_path
            
        except Exception as e:
            print(f"PDF companion error: {e}")
            raise
    
    def _create_generic_watermark(self, file_path, output_path, certificate_data):
        """Create generic watermarked preview for unsupported file types"""
        try:
            # Create a generic certificate image
            img = Image.new('RGB', (600, 400), color=(10, 10, 15))
            draw = ImageDraw.Draw(img)
            
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
                small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
            except:
                font = ImageFont.load_default()
                small_font = ImageFont.load_default()
            
            cert_id = certificate_data.get('certificate_id', 'UNKNOWN')
            
            draw.text((50, 50), "TRUSTDVERIFY", font=font, fill=(0, 255, 255))
            draw.text((50, 120), f"Cert: {cert_id}", font=small_font, fill=(255, 255, 255))
            draw.text((50, 180), f"File: {os.path.basename(file_path)}", font=small_font, fill=(200, 200, 200))
            draw.text((50, 240), "This file is digitally registered", font=small_font, fill=(150, 150, 150))
            
            # Add border
            draw.rectangle([(10, 10), (590, 390)], outline=(0, 255, 255), width=3)
            
            # Save as PNG
            png_path = output_path.rsplit('.', 1)[0] + '.png'
            img.save(png_path)
            
            return png_path
            
        except Exception as e:
            print(f"Generic watermark error: {e}")
            raise
    
    def extract_watermark(self, file_path):
        """
        Extract certificate ID from watermarked file
        Returns certificate ID or None
        """
        try:
            file_ext = os.path.splitext(file_path)[1].lower()
            
            if file_ext not in ['.jpg', '.jpeg', '.png', '.webp', '.bmp']:
                return None
            
            with Image.open(file_path) as img:
                # Convert to numpy array
                arr = np.array(img)
                
                # Flatten array
                flat = arr.flatten()
                
                # Extract LSB from first bytes
                binary = ''.join(str(pixel & 1) for pixel in flat[:10000])  # Check first 10000 pixels
                
                # Convert binary to bytes
                bytes_list = []
                for i in range(0, len(binary), 8):
                    byte = binary[i:i+8]
                    if len(byte) == 8:
                        bytes_list.append(int(byte, 2))
                
                # Look for pattern: 2 bytes length + data + 'END'
                data = bytes(bytes_list)
                
                # Search for 'TDV-' pattern (certificate ID prefix)
                if b'TDV-' in data:
                    # Extract from TDV- until END or non-printable
                    start = data.find(b'TDV-')
                    end = data.find(b'END', start)
                    if end == -1:
                        end = start + 50  # Max length
                    
                    cert_id = data[start:end].decode('utf-8', errors='ignore')
                    # Clean up - stop at first non-alphanumeric (except -)
                    clean_id = ''
                    for char in cert_id:
                        if char.isalnum() or char == '-':
                            clean_id += char
                        else:
                            break
                    
                    if clean_id.startswith('TDV-') and len(clean_id) > 5:
                        return clean_id
            
            return None
            
        except Exception as e:
            print(f"Watermark extraction error: {e}")
            return None

# Global instance
watermark_engine = WatermarkEngine()
