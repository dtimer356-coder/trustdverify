"""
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
    
    def delete_certificate(self, certificate_id: str) -> Dict:
        """
        Delete certificate by ID - menghapus dari ledger dan file terkait
        
        Returns:
            Dict dengan status dan informasi file yang dihapus
        """
        certificates = self._read_certificates()
        
        # Cari certificate yang akan dihapus
        certificate_to_delete = None
        for cert in certificates:
            if cert['certificate_id'] == certificate_id:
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
        self._write_certificates(certificates)
        
        # Track file yang berhasil dihapus
        deleted_files = []
        failed_files = []
        
        # Hapus file-file terkait
        files_to_delete = [
            ('file_path', 'original upload'),
            ('signed_file_path', 'signed/watermarked file'),
            ('qr_path', 'QR code'),
            ('pdf_path', 'PDF certificate'),
            ('manifest', 'manifest file')  # Jika manifest adalah path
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
