from typing import Literal

from authlib.integrations.starlette_client import OAuth
from fastapi import HTTPException
from fastapi.requests import Request
from pydantic import BaseModel

from vanguard.config import get_settings

settings = get_settings()
OAUTH_COOKIE = "vanguard-oauth"

oauth = OAuth()

Provider = Literal["google", "github"]

class OAuthIdentity(BaseModel):
    provider: Provider
    issuer: str
    subject: str
    email: str | None
    email_verified: bool
    full_name: str

def google_identity(token):
    user = token.get("userinfo")

    if not user or not user.get("sub"):
        raise HTTPException(400, "Invalid Google identity")

    return OAuthIdentity(
        provider="google",
        issuer="https://accounts.google.com",
        subject=user["sub"],
        email=user["email"],
        email_verified=user.get("email_verified", False),
        full_name=user["name"] or "",
    )

async def github_identity(token):
    profile = await oauth.github.get("user", token=token)
    emails = await oauth.github.get("user/emails", token=token)

    if not profile.is_success or not emails.is_success:
        raise HTTPException(400, "Failed to retrieve GitHub identity.")

    user = profile.json()

    email = next(
        (
            e["email"]
            for e in emails.json()
            if e["primary"] and e["verified"]
        ),
        None,
    )

    return OAuthIdentity(
        provider="github",
        issuer="https://github.com",
        subject=str(user["id"]),
        email=email,
        email_verified=email is not None,
        full_name=user.get("name") or user["login"]
    )

async def get_identity(provider: Provider, request: Request):
    client = oauth.create_client(provider)

    token = await client.authorize_access_token(request)

    match provider:
        case "google":
            return google_identity(token)
        case "github":
            return await github_identity(token)

oauth.register(
    name="google",
    client_id=settings.google_client_id,
    client_secret=settings.google_client_secret.get_secret_value(),
    server_metadata_url=(
        "https://accounts.google.com/.well-known/openid-configuration"
    ),
    client_kwargs={
        "scope": "openid email profile",
        "code_challenge_method": "S256",
    },
)

oauth.register(
    name="github",
    client_id=settings.github_client_id,
    client_secret=settings.github_client_secret.get_secret_value(),
    authorize_url="https://github.com/login/oauth/authorize",
    access_token_url="https://github.com/login/oauth/access_token",
    api_base_url="https://api.github.com/",
    client_kwargs={
        "scope": "read:user user:email",
        "code_challenge_method": "S256",
    },
)
