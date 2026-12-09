"""Encryption for credentials stored at rest (marketplace tokens, API keys)."""
import base64
import hashlib
import warnings

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.db import models


def _fernet():
    key = settings.FIELD_ENCRYPTION_KEY
    if not key:
        # Development fallback only; settings refuses to start without a key when DEBUG is off.
        warnings.warn("FIELD_ENCRYPTION_KEY not set; deriving a development key from SECRET_KEY.")
        key = base64.urlsafe_b64encode(hashlib.sha256(settings.SECRET_KEY.encode()).digest())
    return Fernet(key)


def encrypt(value: str) -> str:
    if value in (None, ""):
        return ""
    return _fernet().encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    if not value:
        return ""
    try:
        return _fernet().decrypt(value.encode()).decode()
    except InvalidToken as exc:
        raise ValueError("Stored credential could not be decrypted (wrong FIELD_ENCRYPTION_KEY?)") from exc


class EncryptedTextField(models.TextField):
    """Stores Fernet ciphertext in the database; Python code sees plaintext."""

    def from_db_value(self, value, expression, connection):
        return decrypt(value) if value else value

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        return encrypt(value) if value else value
