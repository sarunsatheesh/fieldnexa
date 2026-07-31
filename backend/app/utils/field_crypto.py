import base64
import hashlib
from typing import Iterable

from cryptography.fernet import Fernet, InvalidToken

from ..config import settings


ENC_PREFIX = "enc:v1:"


def _derive_key() -> bytes:
    raw_key = (settings.ENCRYPTION_KEY or "").strip()
    if raw_key:
        try:
            Fernet(raw_key.encode("utf-8"))
            return raw_key.encode("utf-8")
        except Exception:
            pass

    digest = hashlib.sha256(settings.SECRET_KEY.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


_fernet = Fernet(_derive_key())


def hash_lookup(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = str(value).strip().lower()
    if not normalized:
        return None
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def encrypt_value(value):
    if value is None:
        return None
    if isinstance(value, str):
        if not value:
            return value
        if value.startswith(ENC_PREFIX):
            return value
        token = _fernet.encrypt(value.encode("utf-8")).decode("utf-8")
        return f"{ENC_PREFIX}{token}"
    return value


def decrypt_value(value):
    if not isinstance(value, str) or not value.startswith(ENC_PREFIX):
        return value
    token = value[len(ENC_PREFIX):]
    try:
        return _fernet.decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return value


def encrypt_fields(doc: dict, fields: Iterable[str]) -> dict:
    encrypted = dict(doc)
    for field in fields:
        if field in encrypted:
            encrypted[field] = encrypt_value(encrypted[field])
    return encrypted


def decrypt_fields(doc: dict, fields: Iterable[str]) -> dict:
    decrypted = dict(doc)
    for field in fields:
        if field in decrypted:
            decrypted[field] = decrypt_value(decrypted[field])
    return decrypted
