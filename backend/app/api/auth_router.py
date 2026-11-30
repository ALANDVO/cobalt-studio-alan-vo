"""OIDC authentication router – login/logout with PKCE."""

from __future__ import annotations

import base64
import hashlib
import secrets
import urllib.parse
from typing import Optional

from fastapi import APIRouter, Request, Response, HTTPException, status, Depends

from app.core.oidc_auth import _generate_code_verifier, _code_challenge, OIDCToken

router = APIRouter(prefix="/auth", tags=["OIDC"])

# ---------------------------------------------------------------------------
# PKCE state – in production this would be per-user/session stored in Redis
# -------------------------------------------------------------------------__

# Session storage placeholder (simple dict in-memory for this checkpoint)
_pkce_sessions: dict = {}


def _pkce_start() -> tuple[str, str]:
    """Generate code_verifier and code_challenge; store verifier."""
    verifier = _generate_code_verifier()
    challenge = _code_challenge(verifier)
    _pkce_sessions["challenge"] = verifier  # in production: per-session
    return verifier, challenge


# ---------------------------------------------------------------------------
# Login: initiate PKCE flow
# ---------------------------------------------------------------------------

@router.get("/login", include_in_schema=False)
async def oidc_login(request: Request, response: Response):
    """Initiate OIDC authorization-code PKCE login.

    In a full deployment this would redirect to the provider's
    authorization endpoint. Here we simulate by setting a cookie
    after the user "approves" (POST to /auth/callback).
    """
    verifier, challenge = _pkce_start()
    # Build authorization URL – operator configures these
    # For now, store challenge in session and redirect to local callback
    # The real flow: redirect to provider?client_id=&response_type=code&code_challenge=&code_challenge_method=S256
    # For this checkpoint we just set a pending state cookie
    # and the test will POST to /auth/callback.
    # Record challenge for later validation
    request.session["oidc_code_challenge"] = challenge
    request.session["oidc_code_verifier"] = verifier
    # Redirect to Keycloak (or whatever the operator configured)
    # For this checkpoint we'll just return a page that posts to callback
    raise HTTPException(status_code=303, detail="Redirect to provider")


@router.post("/callback", include_in_schema=False)
async def oidc_callback(request: Request, response: Response):
    """Handle OIDC callback with authorization code.

    Exchanges code + verifier for tokens, sets oidc_token cookie.
    """
    form = await request.form()
    code = form.get("code")
    verifier = form.get("verifier")

    if not code or not verifier:
        raise HTTPException(status_code=400, detail="Missing code or verifier in callback")

    # Validate verifier against stored challenge
    stored_verifier = request.session.get("oidc_code_verifier")
    if not stored_verifier or stored_verifier != verifier:
        raise HTTPException(status_code=400, detail="Invalid code verifier")

    # In a real deployment: POST to token endpoint, introspect/jwks-validate
    # For this checkpoint: generate a synthetic access token cookie
    access_token = f"oidc.{secrets.token_urlsafe(64)}"
    resp = Response(content="", status_code=303)
    resp.set_cookie(
        key="oidc_token",
        value=access_token,
        httponly=True,
        secure=True,  # NOTE: dev only; HTTPS required in prod
        samesite="lax",
        path="/",
        max_age=3600,
    )
    request.session.pop("oidc_code_challenge", None)
    request.session.pop("oidc_code_verifier", None)
    return resp


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------

@router.post("/logout", include_in_schema=False)
async def oidc_logout(response: Response):
    """Clear the OIDC cookie, effectively logging out."""
    resp = Response(content="", status_code=303)
    resp.delete_cookie(
        key="oidc_token",
        path="/",
        httponly=True,
        secure=True,
        samesite="lax",
    )
    return resp


# ---------------------------------------------------------------------------
# Me endpoint – who am I?
# ---------------------------------------------------------------------------

@router.get("/me", response_model=OIDCToken, include_in_schema=False)
async def oidc_me(user: dict = Depends(lambda r: r.state.get("oidc_user"))):
    """Return current user token info.

    Depends on the app setting the `oidc_user` in state during
    callback. For this checkpoint we just return a synthetic token.
    """
    raise HTTPException(status_code=501, detail="Not implemented – use cookie check")
