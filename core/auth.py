# core/auth.py
from datetime import datetime, timedelta, timezone
from passlib.context import CryptContext
from jose import jwt, JWTError
from settings import settings

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


# PASSWORD HASHING

def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    """Verify a plaintext password against its bcrypt hash."""
    return pwd_context.verify(password, hashed)


# JWT CREATION

def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """
    Creates a signed JWT token.
    Adds exp and iat fields automatically.
    """
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(
        minutes=settings.auth.access_token_expire_minutes
    ))

    payload = data.copy()
    payload.update({
        "exp": expire,
        "iat": now
    })

    return jwt.encode(
        payload,
        settings.auth.secret_key,
        algorithm=settings.auth.algorithm
    )


# JWT DECODING

def decode_token(token: str) -> dict | None:
    """
    Decodes a JWT token and returns the payload.
    Returns None if invalid or expired.
    """
    try:
        payload = jwt.decode(
            token,
            settings.auth.secret_key,
            algorithms=[settings.auth.algorithm]
        )
        return payload
    except JWTError:
        return None
