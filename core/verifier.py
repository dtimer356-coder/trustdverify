from core.hashing import sha256_file
from core.ledger import load_all


def verify_file(path):
    file_hash = sha256_file(path)

    ledgers = load_all()

    for category, entries in ledgers.items():
        for entry in entries:
            if entry["hash"] == file_hash:
                return {
                    "status": "VERIFIED",
                    "category": category,
                    "manifest": entry
                }

    return {"status": "NOT REGISTERED"}


def verify_by_id(content_id):
    ledgers = load_all()

    for category, entries in ledgers.items():
        for entry in entries:
            if entry["id"] == content_id:
                return {
                    "status": "VERIFIED",
                    "category": category,
                    "manifest": entry
                }

    return {"status": "NOT FOUND"}
