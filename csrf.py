"""CSRF protection using the Synchronizer Token Pattern.

Each session gets a random token, stored server-side in the signed session cookie.
Every form that changes state sends it back in a hidden `csrf_token` field (or, for
scripts, an `X-CSRF-Token` header). `verify_csrf_token` is registered as an app-wide
dependency and rejects unsafe requests whose token is missing or wrong with a 403.

A cross-site page cannot read the victim's token (same-origin policy), so it cannot
build a request that passes the check, even though the browser sends the cookie.
"""

import secrets

from fastapi import HTTPException, Request

CSRF_SESSION_KEY = "_csrf_token"
CSRF_FORM_FIELD = "csrf_token"
CSRF_HEADER = "X-CSRF-Token"
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})


def get_csrf_token(request: Request) -> str:
    """Return this session's CSRF token, creating it on first use.

    login_user() and logout_user() clear the session, so the token is rotated
    whenever the user's privilege level changes.
    """
    token = request.session.get(CSRF_SESSION_KEY)
    if not isinstance(token, str) or not token:
        token = secrets.token_urlsafe(32)
        request.session[CSRF_SESSION_KEY] = token
    return token


async def verify_csrf_token(request: Request) -> None:
    """App-wide dependency: require a valid CSRF token on POST, PUT, PATCH and DELETE."""
    if request.method in SAFE_METHODS:
        return

    expected = request.session.get(CSRF_SESSION_KEY)
    submitted = request.headers.get(CSRF_HEADER)
    if not submitted:
        content_type = request.headers.get("content-type", "")
        if content_type.startswith(("application/x-www-form-urlencoded", "multipart/form-data")):
            # FastAPI has already parsed and cached the form, so this does not re-read the body.
            value = (await request.form()).get(CSRF_FORM_FIELD)
            submitted = value if isinstance(value, str) else None

    if (
        not isinstance(expected, str)
        or not expected
        or not submitted
        or not secrets.compare_digest(submitted.encode(), expected.encode())
    ):
        raise HTTPException(
            status_code=403,
            detail="Your form has expired or could not be verified. Please reload the page and try again.",
        )
