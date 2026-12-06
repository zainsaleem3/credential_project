"""Security helpers for the Academic Credential Verification prototype.

These helpers centralize CSRF token handling and issuer-password checks.
The application is intended for local educational demonstrations, not
production deployment.
"""
import secrets


def generate_token(length: int = 32) -> str:
    """Return a cryptographically secure URL-safe token."""
    if not isinstance(length, int) or length < 16:
        raise ValueError("Token length must be an integer of at least 16 bytes.")
    return secrets.token_urlsafe(length)


def constant_time_equals(candidate: str, expected: str) -> bool:
    """Compare two strings without an ordinary early-exit string comparison."""
    if not isinstance(candidate, str) or not isinstance(expected, str):
        return False
    return secrets.compare_digest(candidate, expected)


def verify_csrf_token(candidate: str, expected: str) -> bool:
    """Return True only when a submitted CSRF token matches the session token."""
    return constant_time_equals(candidate, expected)


def verify_issuer_password(candidate: str, expected: str) -> bool:
    """Return True only when the submitted issuer password matches."""
    return constant_time_equals(candidate, expected)


def validate_form_size(raw_body: bytes, max_bytes: int = 100_000) -> bool:
    """Reject non-byte bodies and bodies larger than the configured limit."""
    return isinstance(raw_body, bytes) and 0 <= len(raw_body) <= max_bytes
