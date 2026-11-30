from cryptography.fernet import Fernet
from django.conf import settings


def _fernet():
    return Fernet(settings.TOKEN_ENCRYPTION_KEY.encode())


def encrypt(text: str) -> str:
    return _fernet().encrypt(text.encode()).decode()


def decrypt(token: str) -> str:
    return _fernet().decrypt(token.encode()).decode()