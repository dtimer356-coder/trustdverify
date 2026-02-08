"""
Hashing utilities for content fingerprinting
"""
import hashlib
import os

def generate_hash(file_path, algorithm='sha256'):
    """
    Generate cryptographic hash for a file
    """
    hash_func = getattr(hashlib, algorithm)()
    
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b''):
            hash_func.update(chunk)
    
    return hash_func.hexdigest()

def verify_hash(file_path, expected_hash, algorithm='sha256'):
    """
    Verify file hash matches expected hash
    """
    actual_hash = generate_hash(file_path, algorithm)
    return actual_hash == expected_hash
