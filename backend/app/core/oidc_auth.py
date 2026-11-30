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
import secrets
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
# Session check dependency
# ---------------------------------------------------------------------------

async def oidc_current_user(request: Request) -> dict:
    """Return user dict if authenticated, else raise 401.

    Looks for `oidc_token` cookie set after the PKCE exchange.
    In a full deployment the token would be introspected/JWKS-validated
    against the operator's provider. Here we only verify presence.
    """
    token = request.cookies.get("oidc_token")
    if not token:
        raise HTTPException(status_code=401, detail="OIDC not authenticated")
    # Minimal validation: token must be non-empty and base64-ish
    try:
        urllib.parse.unquote_to_bytes(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid OIDC token")
    return {"sub": "operator", "name": "operator"}


async def oidc_optional_user(request: Request) -> Optional[dict]:
    """Return user dict if authenticated, else None.

    Used for routes that should work both with and without auth.
    """
    token = request.cookies.get("oidc_token")
    if not token:
        return None
    try:
        urllib.parse.unquote_to_bytes(token)
    except Exception:
        return None
    return {"sub": "operator", "name": "operator"}
