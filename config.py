"""Startup configuration checks: placeholder detection and SECRET_KEY strength (ASVS 11.2.3)."""

import math
import os
import re
import secrets
import string
from typing import Optional


class ConfigurationError(RuntimeError):
    """Raised at startup when required configuration is missing or invalid."""


# Minimum strength of a configured SECRET_KEY (ASVS 11.2.3: at least 128 bits).
MIN_SECRET_KEY_BITS = 128
# A key built from only a few distinct characters ("aaaa...", "abab...") is rejected
# however long it is: its real entropy is far below what its length suggests.
MIN_SECRET_KEY_DISTINCT_CHARS = 10

# Well-known template values, compared after lowercasing and dropping non-alphanumerics,
# so "change-me", "CHANGE_ME" and "<change me>" all match "changeme".
_KNOWN_PLACEHOLDERS = {
    "changeme",
    "changethis",
    "replaceme",
    "placeholder",
    "yoursecretkey",
    "yourpassword",
    "yourusername",
    "youradminname",
    "todo",
}


def _normalise(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def is_placeholder(var_name: str, value: str) -> bool:
    """True if `value` is a template placeholder rather than a real setting.

    .env.example uses the variable's own name as its placeholder (SECRET_KEY=SECRET_KEY),
    so a value equal to its variable name is a placeholder that was never replaced.
    """
    normalised = _normalise(value)
    if not normalised:
        return False
    return normalised == _normalise(var_name) or normalised in _KNOWN_PLACEHOLDERS


def reject_placeholder(var_name: str, value: str, hint: str = "") -> None:
    if is_placeholder(var_name, value):
        raise ConfigurationError(
            f"{var_name} still has a placeholder value from .env.example. "
            f"Replace it with a real value{hint}, then restart the app."
        )


def estimate_secret_bits(key: str) -> float:
    """Upper bound on the brute-force strength of `key`, in bits.

    length x log2(size of the character pool it draws from), where the pool is the union
    of the character classes the key uses (lowercase, uppercase, digits, ASCII symbols,
    anything else). A random token_urlsafe(32) key scores about 256 bits.
    """
    pool = 0
    if any(c in string.ascii_lowercase for c in key):
        pool += 26
    if any(c in string.ascii_uppercase for c in key):
        pool += 26
    if any(c in string.digits for c in key):
        pool += 10
    if any(c in string.punctuation for c in key):
        pool += len(string.punctuation)
    if any(not c.isascii() or c.isspace() for c in key):
        pool += 100  # generous allowance for whitespace / non-ASCII characters
    return len(key) * math.log2(pool) if pool else 0.0


def validate_secret_key(key: str) -> None:
    """Raise ConfigurationError unless `key` is a real key of at least 128 bits."""
    generate = 'generate one with: python -c "import secrets; print(secrets.token_urlsafe(32))"'
    reject_placeholder("SECRET_KEY", key, f" ({generate})")

    if len(key.encode("utf-8")) * 8 < MIN_SECRET_KEY_BITS:
        raise ConfigurationError(
            f"SECRET_KEY is too short: it must be at least {MIN_SECRET_KEY_BITS} bits "
            f"({MIN_SECRET_KEY_BITS // 8} bytes) long; {generate}."
        )
    if len(set(key)) < MIN_SECRET_KEY_DISTINCT_CHARS:
        raise ConfigurationError(
            f"SECRET_KEY is too repetitive: it uses fewer than {MIN_SECRET_KEY_DISTINCT_CHARS} "
            f"distinct characters; {generate}."
        )
    bits = estimate_secret_bits(key)
    if bits < MIN_SECRET_KEY_BITS:
        raise ConfigurationError(
            f"SECRET_KEY is too weak: about {bits:.0f} bits, at least {MIN_SECRET_KEY_BITS} "
            f"are required; use a longer random key - {generate}."
        )


def load_secret_key() -> tuple[str, bool]:
    """Return (SECRET_KEY, generated). An unset key is replaced by a random 256-bit one."""
    key: Optional[str] = os.getenv("SECRET_KEY")
    if key is None or not key.strip():
        return secrets.token_urlsafe(32), True
    validate_secret_key(key)
    return key, False
