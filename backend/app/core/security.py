"""Password hashing and (Phase 2) token helpers.

Algorithm choice: Argon2id via argon2-cffi — memory-hard, modern, and
recommended over plain bcrypt for new systems. Passwords are never stored in
plaintext and never logged.
"""

from __future__ import annotations

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

# OWASP-aligned parameters: ~64 MiB, 2 iterations, 2 lanes.
_hasher = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2)


def hash_password(password: str) -> str:
    """Return an Argon2id hash of the given password."""
    if not password:
        raise ValueError("Password must not be empty")
    return _hasher.hash(password)


def verify_password(hashed_password: str, password: str) -> bool:
    """Constant-time-ish verification; returns False on any failure."""
    try:
        return _hasher.verify(hashed_password, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError, Exception):
        # Never raise on bad input — treat any failure as "does not match".
        return False


def needs_rehash(hashed_password: str) -> bool:
    """True when the stored hash uses outdated parameters."""
    try:
        return _hasher.check_needs_rehash(hashed_password)
    except Exception:
        return True
