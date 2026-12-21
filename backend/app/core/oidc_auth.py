"""OIDC authentication dependency for FastAPI routes.

Uses authorization-code PKCE flow. Stores the session token in a
cookie named `oidc_token`. Routes that require authentication
depend on `oidc_current_user` which raises 401 if no valid session.

The actual token validation (introspection / JWKS) is delegated
to the operator-configured provider; this module only handles the
session lifecycle (login/logout / token presence check).
"""

from __future__ import annotations

import base64
import hashlib
import re
import urllib.parse
from typing import Optional

from fastapi import Request, HTTPException, Depends
from fastapi.security import OAuth2AuthorizationCodeBearer
from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# PKCE helpers
# ---------------------------------------------------------------------------

def _b64url(data: bytes) -> str:
    """Base64-url encode without padding."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _generate_code_verifier() -> str:
    """Random 32-byte code verifier."""
    return _b64url(secrets.token_bytes(32))


def _code_challenge(verifier: str) -> str:
    """RFC 7636 code challenge = SHA-256 of verifier, b64url."""
    return _b64url(hashlib.sha256(verifier.encode("utf-8")).digest())


# ---------------------------------------------------------------------------
# Token models
# ---------------------------------------------------------------------------

class OIDCToken(BaseModel):
    access_token: str = Field(description="OIDC access token")
    token_type: str = Field(default="Bearer")
    expires_in: Optional[int] = Field(default=None, description="Seconds until expiry")
    scope: Optional[str] = Field(default=None, description="Space-separated scopes")


# ---------------------------------------------------------------------------
# OAuth2 scheme for login URL generation (not the full flow here)
# ---------------------------------------------------------------------------

oauth2_scheme = OAuth2AuthorizationCodeBearer(
    authorizationUrl="",  # filled per-deployment
    tokenUrl="",
    scopes={},
)

# ---------------------------------------------------------------------------
# Base64url validation: token must consist of base64url characters and
# re-encode to itself. The token may have an optional "oidc." prefix.
# ---------------------------------------------------------------------------

_BASE64URL_RE = re.compile(r"^[A-Za-z0-9_-]+$")

# Optional "oidc." prefix that the deployment convention uses.
_TOKEN_PREFIX = "oidc."


def _strip_prefix(token: str) -> str:
    """Return the token without the optional 'oidc.' prefix."""
    if token.startswith(_TOKEN_PREFIX):
        return token[len(_TOKEN_PREFIX):]
    return token


def _is_valid_base64url(token: str) -> bool:
    """Return True if *token* is a valid base64url string.

    Accepts an optional leading ``"oidc."`` prefix matching the
    deployment convention.
    """
    token = _strip_prefix(token)
    if not _BASE64URL_RE.match(token):
        return False
    # Add padding to make length a multiple of 4, then decode.
    padding_needed = (4 - len(token) % 4) % 4
    padded = token + "=" * padding_needed
    try:
        decoded = base64.urlsafe_b64decode(padded)
    except Exception:  # pragma: no cover
        return False
    re_encoded = base64.urlsafe_b64encode(decoded).rstrip(b"=").decode("ascii")
    return re_encoded == token


# ---------------------------------------------------------------------------
# Session check dependency
# ---------------------------------------------------------------------------

async def oidc_current_user(request: Request) -> dict:
    """Return user dict if authenticated, else raise 401.

    Looks for `oidc_token` cookie set after the PKCE exchange.
    Validates the token is proper base64url (with optional 'oidc.'
    prefix); raises 401 otherwise.
    In a full deployment the token would be introspected/JWKS-validated
    against the operator's provider. Here we only verify presence and
    base64url format.
    """
    token = request.cookies.get("oidc_token")
    if not token:
        raise HTTPException(status_code=401, detail="OIDC not authenticated")
    if not _is_valid_base64url(token):
        raise HTTPException(status_code=401, detail="Invalid OIDC token")
    return {"sub": "operator", "name": "operator"}


async def oidc_optional_user(request: Request) -> Optional[dict]:
    """Return user dict if authenticated, else None.

    Used for routes that should work both with and without auth.
    """
    token = request.cookies.get("oidc_token")
    if not token:
        return None
    if not _is_valid_base64url(token):
        return None
    return {"sub": "operator", "name": "operator"}
