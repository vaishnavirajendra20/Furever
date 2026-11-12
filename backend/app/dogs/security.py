"""Password hashing and bearer-token signing for dog accounts.

Both use only the Python standard library, so Task 2.1 adds no new dependencies:

* Passwords are salted PBKDF2-HMAC-SHA256 (``hashlib.pbkdf2_hmac``), 240 000 iterations
  with a 16-byte random salt. Salts and hashes are stored as hex on the dog row, never the
  password itself.
* Auth tokens are HMAC-SHA256-signed dog ids of the form ``<uuid>.<hex-signature>`` and are
  verified statelessly against a secret held in settings. Nothing is stored server-side, so
  there is no session table to sweep.

This is a local, single-user authentication model: it proves a login id/password pair
matches a dog row and carries that dog id into every later request. It is not a
public-facing multi-tenant auth system (no token expiry, no revocation) - a limitation to
revisit before any real deployment.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from uuid import UUID

from app.config import get_settings

_PBKDF2_ITERATIONS = 240_000
_SALT_BYTES = 16
_OWNER_TOKEN_TTL_SECONDS = 7 * 24 * 60 * 60


def hash_password(password: str, *, salt: str | None = None) -> tuple[str, str]:
    """Return ``(salt_hex, hash_hex)`` for ``password``. ``salt`` is a hex string, or
    omitted to generate a fresh one."""
    salt_bytes = bytes.fromhex(salt) if salt is not None else secrets.token_bytes(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt_bytes, _PBKDF2_ITERATIONS
    )
    return salt_bytes.hex(), digest.hex()


def verify_password(password: str, *, salt_hex: str, hash_hex: str) -> bool:
    """Constant-time comparison of ``password`` against a stored salt/hash pair."""
    candidate = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), _PBKDF2_ITERATIONS
    )
    return hmac.compare_digest(candidate.hex(), hash_hex)


def _sign(payload: str) -> str:
    secret = get_settings().auth_token_secret.encode("utf-8")
    return hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()


def issue_token(dog_id: UUID) -> str:
    """Return a signed bearer token carrying ``dog_id``."""
    payload = str(dog_id)
    return f"{payload}.{_sign(payload)}"


def verify_token(token: str) -> UUID | None:
    """Return the dog id if ``token`` is valid, else ``None``."""
    try:
        payload, signature = token.split(".", 1)
    except ValueError:
        return None
    if not hmac.compare_digest(_sign(payload), signature):
        return None
    try:
        return UUID(payload)
    except ValueError:
        return None


def issue_owner_token(owner_id: UUID) -> str:
    """Return a signed, seven-day owner token scoped to an owner account."""
    payload = f"owner:{owner_id}:{int(time.time())}"
    return f"{payload}.{_sign(payload)}"


def verify_owner_token(token: str) -> UUID | None:
    """Return the owner id if ``token`` is an owner-scoped token."""
    try:
        payload, signature = token.split(".", 1)
    except ValueError:
        return None
    if not payload.startswith("owner:") or not hmac.compare_digest(_sign(payload), signature):
        return None
    try:
        _, owner_text, issued_text = payload.split(":", 2)
        if int(time.time()) - int(issued_text) > _OWNER_TOKEN_TTL_SECONDS:
            return None
        return UUID(owner_text)
    except ValueError:
        return None


def issue_veterinarian_token(veterinarian_account_id: UUID) -> str:
    """Return a signed, seven-day veterinarian-scoped bearer token."""
    payload = f"veterinarian:{veterinarian_account_id}:{int(time.time())}"
    return f"{payload}.{_sign(payload)}"


def verify_veterinarian_token(token: str) -> UUID | None:
    """Return the veterinarian-account id if the scoped token is valid."""
    try:
        payload, signature = token.split(".", 1)
        if not payload.startswith("veterinarian:") or not hmac.compare_digest(_sign(payload), signature):
            return None
        _, account_text, issued_text = payload.split(":", 2)
        if int(time.time()) - int(issued_text) > _OWNER_TOKEN_TTL_SECONDS:
            return None
        return UUID(account_text)
    except ValueError:
        return None
__all__ = [
    "hash_password",
    "issue_owner_token",
    "issue_token",
    "issue_veterinarian_token",
    "verify_owner_token",
    "verify_password",
    "verify_token",
    "verify_veterinarian_token",
]
