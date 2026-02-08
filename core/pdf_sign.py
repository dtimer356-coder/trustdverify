k"""
PDF digital signature utilities
"""
import hashlib
import base64
from datetime import datetime
from typing import Optional, Dict, Any
import json

class PDFSigner:
    """Digital signature utilities for PDF certificates"""
    
    def __init__(self, private_key: Optional[str] = None):
        """
        Initialize PDF signer
        
        Args:
            private_key: Optional private key for signing
        """
        self.private_key = private_key
    
    def generate_digital_signature(self, data: str) -> str:
        """
        Generate digital signature for data
        
        Args:
            data: Data to sign
        
        Returns:
            Base64 encoded signature
        """
        if self.private_key:
            # In production, use actual cryptographic signing
            # This is a simplified version
            signature = hashlib.sha256(
                f"{data}:{self.private_key}".encode()
            ).hexdigest()
            return base64.b64encode(signature.encode()).decode()
        else:
            # Generate hash-based signature
            signature = hashlib.sha256(data.encode()).hexdigest()
            return base64.b64encode(signature.encode()).decode()
    
    def sign_pdf_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sign PDF metadata
        
        Args:
            metadata: PDF metadata
        
        Returns:
            Signed metadata with signature
        """
        metadata_str = json.dumps(metadata, sort_keys=True)
        signature = self.generate_digital_signature(metadata_str)
        
        signed_metadata = metadata.copy()
        signed_metadata.update({
            'digital_signature': signature,
            'signature_algorithm': 'SHA256',
            'signature_timestamp': datetime.utcnow().isoformat(),
            'signature_version': '1.0'
        })
        
        return signed_metadata
    
    def verify_signature(self, data: str, signature: str) -> bool:
        """
        Verify digital signature
        
        Args:
            data: Original data
            signature: Base64 encoded signature
        
        Returns:
            Verification result
        """
        try:
            if self.private_key:
                expected = hashlib.sha256(
                    f"{data}:{self.private_key}".encode()
                ).hexdigest()
                expected_b64 = base64.b64encode(expected.encode()).decode()
                return expected_b64 == signature
            else:
                # Simple hash verification
                expected = hashlib.sha256(data.encode()).hexdigest()
                expected_b64 = base64.b64encode(expected.encode()).decode()
                return expected_b64 == signature
        except:
            return False
    
    def create_signed_certificate(self, certificate_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create signed certificate data
        
        Args:
            certificate_data: Certificate information
        
        Returns:
            Signed certificate data
        """
        # Extract core data for signing
        core_data = {
            'certificate_id': certificate_data.get('certificate_id'),
            'creator_name': certificate_data.get('creator_name'),
            'content_title': certificate_data.get('content_title'),
            'file_hash': certificate_data.get('file_hash'),
            'timestamp': certificate_data.get('timestamp', datetime.utcnow().isoformat())
        }
        
        # Generate signature
        core_data_str = json.dumps(core_data, sort_keys=True)
        signature = self.generate_digital_signature(core_data_str)
        
        # Create signed certificate
        signed_certificate = certificate_data.copy()
        signed_certificate.update({
            'digital_signature': signature,
            'signature_data': core_data,
            'signature_timestamp': datetime.utcnow().isoformat(),
            'issuer': 'TrustDverify Global',
            'issuer_url': 'https://trustdverify.com'
        })
        
        return signed_certificate
    
    def validate_certificate_signature(self, signed_certificate: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate certificate signature
        
        Args:
            signed_certificate: Signed certificate data
        
        Returns:
            Validation result
        """
        try:
            signature = signed_certificate.get('digital_signature')
            signature_data = signed_certificate.get('signature_data', {})
            
            if not signature or not signature_data:
                return {
                    'valid': False,
                    'reason': 'Missing signature or signature data'
                }
            
            # Verify signature
            signature_data_str = json.dumps(signature_data, sort_keys=True)
            is_valid = self.verify_signature(signature_data_str, signature)
            
            if is_valid:
                return {
                    'valid': True,
                    'certificate_id': signature_data.get('certificate_id'),
                    'timestamp': signature_data.get('timestamp')
                }
            else:
                return {
                    'valid': False,
                    'reason': 'Invalid signature'
                }
        except Exception as e:
            return {
                'valid': False,
                'reason': f'Validation error: {str(e)}'
            }
    
    def embed_signature_in_pdf(self, pdf_path: str, signature_data: Dict[str, Any]) -> bool:
        """
        Embed signature data in PDF metadata
        
        Args:
            pdf_path: Path to PDF file
            signature_data: Signature data to embed
        
        Returns:
            Success status
        
        Note: This is a simplified version. In production, use proper PDF
              signature embedding with libraries like PyPDF2 or pdfrw
        """
        try:
            import PyPDF2
            
            # Read existing PDF
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                writer = PyPDF2.PdfWriter()
                
                # Copy all pages
                for page in reader.pages:
                    writer.add_page(page)
                
                # Add signature metadata
                writer.add_metadata({
                    '/TrustDverifySignature': json.dumps(signature_data),
                    '/TrustDverifyVersion': '1.0',
                    '/CreationDate': datetime.utcnow().strftime('D:%Y%m%d%H%M%S')
                })
                
                # Write new PDF
                output_path = pdf_path.replace('.pdf', '_signed.pdf')
                with open(output_path, 'wb') as output_file:
                    writer.write(output_file)
            
            return True
        except ImportError:
            print("PyPDF2 not installed, signature embedding disabled")
            return False
        except Exception as e:
            print(f"Error embedding signature in PDF: {e}")
            return False

# Singleton instance (without private key for MVP)
pdf_signer = PDFSigner()
