"""Startup configuration checks: placeholder detection and SECRET_KEY strength (ASVS 11.2.3)."""

import math
import os
import secrets
import string

# The session-signing key must carry at least 128 bits (ASVS 11.2.3).
MIN_SECRET_KEY_BITS = 128
# A key made of only a few distinct characters (e.g. "aaaa..." or "abab...") is rejected
# however long it is, because its real entropy is far below what its length suggests.
MIN_SECRET_KEY_DISTINCT_CHARS = 10

# Generic placeholder values that must never be used as a real setting. The values in
# .env.example are the variable names themselves (SECRET_KEY=SECRET_KEY), which
# is_placeholder() catches separately, so a renamed variable is still covered.
GENERIC_PLACEHOLDERS = frozenset(
    {
        "changeme", "change_me", "change-me", "changeit", "replace_me", "replace-me",
        "placeholder", "example", "default", "secret", "secret_key", "your_secret_key",
        "your-secret-key", "password", "username", "todo", "xxx", "none", "null",
    }
)


class ConfigurationError(RuntimeError):
    """Raised at startup when required configuration is missing or invalid."""


def is_placeholder(name: str, value: str) -> bool:
    """True if `value` is the template placeholder for variable `name` or a generic placeholder."""
    normalized = value.strip().strip("<>{}[]\"'").strip().casefold()
    return normalized == name.casefold() or normalized in GENERIC_PLACEHOLDERS


def reject_placeholder(name: str, value: str) -> None:
    """Stop startup if an environment variable still holds a placeholder value."""
    if is_placeholder(name, value):
        raise ConfigurationError(
            f"{name} is still set to a placeholder value. Replace it in your .env "
            f"(or environment) with a real value, then restart the app."
        )


def estimate_key_bits(key: str) -> float:
    """Upper-bound entropy estimate: length x log2(size of the character classes the key uses)."""
    alphabet = 0
    if any(c in string.ascii_lowercase for c in key):
        alphabet += 26
    if any(c in string.ascii_uppercase for c in key):
        alphabet += 26
    if any(c in string.digits for c in key):
        alphabet += 10
    if any(c in string.punctuation for c in key):
        alphabet += len(string.punctuation)
    if any(not c.isascii() or c.isspace() for c in key):
        alphabet += 32  # conservative allowance for anything else
    return len(key) * math.log2(alphabet) if alphabet > 1 else 0.0


def validate_secret_key(key: str) -> None:
    """Reject a SECRET_KEY that is a placeholder or weaker than MIN_SECRET_KEY_BITS."""
    reject_placeholder("SECRET_KEY", key)

    bits = estimate_key_bits(key)
    raw_bits = len(key.encode("utf-8")) * 8
    if bits < MIN_SECRET_KEY_BITS or raw_bits < MIN_SECRET_KEY_BITS:
        raise ConfigurationError(
            f"SECRET_KEY is too weak (about {int(bits)} bits; at least {MIN_SECRET_KEY_BITS} required). "
            'Generate one with: python -c "import secrets; print(secrets.token_urlsafe(32))"'
        )
    if len(set(key)) < MIN_SECRET_KEY_DISTINCT_CHARS:
        raise ConfigurationError(
            f"SECRET_KEY is too repetitive (only {len(set(key))} distinct characters). "
            'Generate one with: python -c "import secrets; print(secrets.token_urlsafe(32))"'
        )


def load_secret_key() -> tuple[str, bool]:
    """Return (key, from_env). An unset key is replaced by a random 256-bit one."""
    key = os.getenv("SECRET_KEY", "")
    if not key:
        return secrets.token_urlsafe(32), False
    validate_secret_key(key)
    return key, True
