import os
import re

from cryptography.fernet import Fernet, InvalidToken
from django.core.exceptions import ImproperlyConfigured


ALIAS_PATTERN = re.compile(r"^[a-z][a-z0-9_]{1,63}$")


def get_fernet():
    key = os.getenv("BROWSERPILOT_VAULT_KEY", "").strip()
    if not key:
        raise ImproperlyConfigured(
            "BROWSERPILOT_VAULT_KEY must be configured before using the credential vault."
        )
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, UnicodeEncodeError) as exc:
        raise ImproperlyConfigured(
            "BROWSERPILOT_VAULT_KEY must be a valid Fernet key. Generate one with Fernet.generate_key()."
        ) from exc


def validate_alias(value):
    value = (value or "").strip().lower()
    if not ALIAS_PATTERN.fullmatch(value):
        raise ValueError("Secret names must start with a letter and contain only lowercase letters, numbers and underscores.")
    return value


def encrypt_secret(value):
    if not isinstance(value, str) or not value:
        raise ValueError("Secret value cannot be empty.")
    return get_fernet().encrypt(value.encode("utf-8"))


def decrypt_secret(ciphertext):
    try:
        return get_fernet().decrypt(bytes(ciphertext)).decode("utf-8")
    except InvalidToken as exc:
        raise ImproperlyConfigured("A stored credential cannot be decrypted. Check the vault key.") from exc
