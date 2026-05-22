"""Encrypted-at-rest document storage.

Sandbox implementation: local filesystem with AES-256-GCM. Each blob is stored
as [12-byte nonce][ciphertext+tag]. To move to S3/Azure Blob, replace `save`,
`load`, and `delete` with SDK calls (keep server-side encryption on) — nothing
else in the app needs to change.
"""

import hashlib
import os
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .config import settings


def _load_or_create_key() -> bytes:
    key_path = Path(settings.storage_key_file)
    if key_path.exists():
        return bytes.fromhex(key_path.read_text().strip())
    key = AESGCM.generate_key(bit_length=256)
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_text(key.hex())
    os.chmod(key_path, 0o600)
    return key


_KEY = _load_or_create_key()
_AES = AESGCM(_KEY)


def save(document_id: str, data: bytes) -> tuple[str, str, int]:
    """Encrypt and persist a blob. Returns (storage_key, sha256, size_bytes)."""
    nonce = os.urandom(12)
    ciphertext = _AES.encrypt(nonce, data, document_id.encode())
    storage_key = f"{document_id}.enc"
    path = Path(settings.storage_dir) / storage_key
    path.write_bytes(nonce + ciphertext)
    checksum = hashlib.sha256(data).hexdigest()
    return storage_key, checksum, len(data)


def load(storage_key: str, document_id: str) -> bytes:
    raw = (Path(settings.storage_dir) / storage_key).read_bytes()
    nonce, ciphertext = raw[:12], raw[12:]
    return _AES.decrypt(nonce, ciphertext, document_id.encode())


def delete(storage_key: str) -> None:
    path = Path(settings.storage_dir) / storage_key
    if path.exists():
        path.unlink()
