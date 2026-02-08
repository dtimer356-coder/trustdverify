"""
Manifest creation for content provenance
"""
import json
import hashlib
from datetime import datetime
import uuid

def create_manifest(metadata):
    """
    Create a simple manifest
    """
    manifest = {
        "manifest_id": f"trustdverify:{uuid.uuid4()}",
        "version": "1.0.0",
        "type": "trustdverify",
        "metadata": metadata,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    return manifest
