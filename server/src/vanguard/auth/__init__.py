from typing import Annotated
from hashlib import sha256
from secrets import token_urlsafe

import json
import logging

from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import RedirectResponse, Response
from sqlalchemy.exc import SQLAlchemyError, IntegrityError, OperationalError
from sqlmodel import select, update
from fastapi import APIRouter, Cookie, Depends, Header, Request, HTTPException
from pydantic import BaseModel
from pwdlib import PasswordHash
from authlib.integrations.starlette_client import OAuthError
from redis.exceptions import ConnectionError as RedisConnectionError, RedisError, TimeoutError as RedisTimeoutError

from vanguard.config import get_settings
from vanguard.models import Detail, User, UserPublic, OAuthUser, Registration, Onboard
from vanguard.auth.oauth import OAUTH_COOKIE, oauth, Provider, get_identity, OAuthIdentity
from vanguard.auth.sessions import (
    CurrentSession,
    FreshSession,
    create_session,
    persist_session,
    hash_token,
    SESSION_COOKIE, SessionToken,
)
from vanguard.db import DB

settings = get_settings()

REGISTRATION_TTL = 600
REGISTRATION_COOKIE = "vanguard-registration-token"

RegistrationToken = Annotated[
    str | None, Cookie(alias=REGISTRATION_COOKIE)
]

class PasswordRegistration(BaseModel):
    username: str
    password: str
    full_name: str

ERROR = {"model": Detail}
COOKIE_HEADERS = {"Set-Cookie": {"schema": {"type": "string"}}}
REDIRECT_HEADERS = {**COOKIE_HEADERS, "Location": {"schema": {"type": "string", "format": "uri"}}}

auth = APIRouter(prefix="/auth", tags=["auth"])

password_hasher = PasswordHash.recommended()

def verify_password(password, hashed_password):
    return password_hasher.verify(password, hashed_password)

def hash_password(password):
    return password_hasher.hash(password)

from hashlib import sha1
from unicodedata import normalize

import httpx

from fastapi import HTTPException
from pwdlib import PasswordHash


MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128

password_hasher = PasswordHash.recommended()


def normalize_password(password: str) -> str:
    return normalize("NFC", password)


def hash_password(password: str) -> str:
    return password_hasher.hash(normalize_password(password))


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hasher.verify(
        normalize_password(password),
        hashed_password,
    )


async def validate_password(password: str) -> None:
    password = normalize_password(password)

    if len(password) < MIN_PASSWORD_LENGTH:
        raise HTTPException(
            422,
            f"Password must contain at least {MIN_PASSWORD_LENGTH} characters.",
        )

    if len(password) > MAX_PASSWORD_LENGTH:
        raise HTTPException(
            422,
            f"Password cannot exceed {MAX_PASSWORD_LENGTH} characters.",
        )

def registration_key(token: str):
    return f"auth:registration:{sha256(token.encode()).hexdigest()}"

async def create_pending_registration(
        request: Request,
        identity: OAuthIdentity,
):
    token = token_urlsafe(32)

    try:
        await request.app.state.redis.set(
            registration_key(token),
            identity.model_dump_json(),
            ex=REGISTRATION_TTL,
        )
    except RedisError as e:
        raise HTTPException(
            503,
            "Registration service unavailable"
        ) from e

    response = RedirectResponse(
        f"{settings.frontend_url}/auth/register/oauth",
        status_code=303
    )

    response.set_cookie(
        key=REGISTRATION_COOKIE,
        value=token,
        max_age=REGISTRATION_TTL,
        httponly=True,
        secure=settings.production,
        samesite="lax",
        path="/"
    )

    response.headers["Cache-Control"] = "no-store"

    return response

def require_origin(origin: Annotated[str | None, Header(description="Must be an allowed frontend origin.")] = None):
    if origin not in settings.web_origins:
        raise HTTPException(status_code=403, detail="Invalid origin")

def get_current_user(session: CurrentSession):
    return session.user

CurrentUser = Annotated[UserPublic, Depends(get_current_user)]

@auth.post(
    "/token", summary="Sign in with a password", response_class=Response,
    dependencies=[Depends(require_origin)],
    responses={200: {"headers": COOKIE_HEADERS}, 401: ERROR, 403: ERROR, 503: ERROR},
)
async def _api_v2_auth_token(
    request: Request,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DB,
):
    statement = select(User).where(User.username == form_data.username)
    user = db.exec(statement).one_or_none()

    if user is None or user.password is None or not verify_password(form_data.password, user.password):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
        )

    user_id = user.id
    db.rollback()

    response = Response()

    await create_session(request, response, user_id)
    return response

@auth.post(
    "/register", summary="Register a new user", response_class=Response,
    responses={
        200: {"headers": COOKIE_HEADERS},
        422: {
            "description": "Validation Error",
            "content": {"application/json": {"schema": {"anyOf": [
                {"$ref": "#/components/schemas/HTTPValidationError"},
                {"$ref": "#/components/schemas/Detail"},
            ]}}},
        },
        503: ERROR,
    },
)
async def _api_v2_auth_register(db: DB, form_data: PasswordRegistration, request: Request):
    await validate_password(form_data.password)

    new_user = User(username=form_data.username, password=hash_password(form_data.password), full_name=form_data.full_name)

    try:
        db.begin()
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
    except SQLAlchemyError as e:
        db.rollback()
        raise e

    response = Response()

    await create_session(request, response, new_user.id)
    return response

@auth.post("/register/onboard")
async def _api_v2_auth_register_onboard(db: DB, form_data: Onboard, session: CurrentSession):
    try:
        with db.begin():
            user = db.get(User, session.user.id)
            if user is None:
                raise HTTPException(status_code=401, detail="Invalid session")
            user.team_number = form_data.team_number
    except SQLAlchemyError as e:
        raise HTTPException(status_code=400, detail="Unable to onboard user.") from e


@auth.post(
    "/logout", summary="Sign out", status_code=204, response_class=Response,
    dependencies=[Depends(require_origin)],
    responses={204: {"headers": COOKIE_HEADERS}, 403: ERROR, 503: ERROR},
)
async def _api_v2_auth_logout(request: Request, token: SessionToken = None):
    if token:
        await persist_session(request, revoke=hash_token(token))

    response = Response(status_code=204)

    response.delete_cookie(
        SESSION_COOKIE,
        path="/",
        httponly=True,
        secure=settings.production,
        samesite="lax"
    )

    response.headers["Cache-Control"] = "no-store"

    return response

@auth.get("/session")
async def _api_v2_auth_session(session: FreshSession, response: Response) -> UserPublic:
    # The cached session can still contain the team number from before onboarding.
    response.headers["Cache-Control"] = "no-store"
    return session.user


@auth.get("/users/me", summary="Get the signed-in user", response_model=UserPublic, responses={401: ERROR, 503: ERROR})
def _api_v2_auth_users_me(
    current_user: CurrentUser,
    response: Response,
):
    response.headers["Cache-Control"] = "no-store"

    return current_user


#
# OAuth/OIDC Handling
#

@auth.get("/oauth/register", summary="Get pending OAuth registration", responses={401: ERROR})
async def _api_v2_oauth_register_get(request: Request, response: Response, token: RegistrationToken = None) -> Registration:
    if not token:
        raise HTTPException(401, "No pending registration")

    data = await request.app.state.redis.get(registration_key(token))

    if data is None:
        raise HTTPException(401, "Registration expired")

    registration = json.loads(data)

    response.headers["Cache-Control"] = "no-store"
    return Registration(
        provider=registration["provider"],
        email=registration["email"],
        full_name=registration["full_name"],
    )

@auth.post(
    "/oauth/register", summary="Complete OAuth registration", response_class=Response,
    dependencies=[Depends(require_origin)],
    responses={200: {"headers": COOKIE_HEADERS}, 401: ERROR, 403: ERROR, 409: ERROR, 500: ERROR, 503: ERROR},
)
async def _api_v2_oauth_register_post(db: DB, request: Request, token: RegistrationToken = None):
    if not token:
        raise HTTPException(401, "No pending registration")

    data = await request.app.state.redis.get(registration_key(token))
    await request.app.state.redis.delete(registration_key(token))

    if data is None:
        raise HTTPException(401, "Registration expired")

    identity = OAuthIdentity.model_validate_json(data)

    from sqlalchemy.exc import IntegrityError, SQLAlchemyError

    try:
        with db.begin():
            user = User(
                username=identity.email,
                full_name=identity.full_name,
            )

            db.add(user)
            db.flush()

            db.add(OAuthUser(
                user_id=user.id,
                provider=identity.provider,
                issuer=identity.issuer,
                subject=identity.subject,
            ))

            user_id = user.id

    except IntegrityError as e:
        if getattr(e.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=409,
                detail="An account with these credentials already exists."
            ) from None

        raise HTTPException(
            status_code=500,
            detail="Failed to register account."
        ) from e

    except SQLAlchemyError as e:
        raise HTTPException(
            status_code=500,
            detail="Failed to register account."
        ) from e

    response = Response()
    response.delete_cookie(REGISTRATION_COOKIE, path="/", httponly=True)

    await create_session(request, response, user_id)
    return response

@auth.post(
    "/oauth/link", summary="Link an OAuth identity", dependencies=[Depends(require_origin)],
    responses={200: {"headers": COOKIE_HEADERS}, 401: ERROR, 403: ERROR, 409: ERROR, 500: ERROR, 503: ERROR},
)
async def _api_v2_oauth_link(request: Request, session: FreshSession, db: DB, response: Response, token: RegistrationToken = None) -> Detail:
    if not token:
        raise HTTPException(401, "No pending link")

    data = await request.app.state.redis.get(registration_key(token))

    if data is None:
        raise HTTPException(401, "Link request expired")

    registration_data = json.loads(data)

    try:
        db.add(OAuthUser(
            user_id=session.user.id,
            provider=registration_data["provider"],
            issuer=registration_data["issuer"],
            subject=registration_data["subject"],
        ))

        db.commit()
    except IntegrityError as e:
        db.rollback()

        if getattr(e.orig, "sqlstate", None) == "23505":
            raise HTTPException(409, "Identity already linked") from None

        raise HTTPException(500, "Failed to link identity") from e

    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to link identity."
        ) from e

    await request.app.state.redis.delete(registration_key(token))

    response.delete_cookie(REGISTRATION_COOKIE, path="/")

    return Detail(detail="Account Linked Successfully!")


@auth.get("/oauth/{provider}")
async def _api_v2_auth_oauth_provider(provider: Provider, request: Request):
    client = oauth.create_client(provider)

    redirect_uri = getattr(
        settings,
        f"{provider}_redirect_uri"
    )

    return await client.authorize_redirect(request, redirect_uri)

@auth.get("/oauth/{provider}/callback")
async def _api_v2_auth_oauth_callback(request: Request, provider: Provider, db: DB):
    try:
        identity = await get_identity(provider, request)
    except OAuthError:
        raise HTTPException(
            400,
            f"{provider} authentication failed"
        ) from None

    account = db.exec(select(OAuthUser).where(
        OAuthUser.subject == identity.subject,
        OAuthUser.issuer == identity.issuer,
    )).one_or_none()

    if account is not None:
        user_id = account.user_id
        db.rollback()

        response = RedirectResponse(
            settings.frontend_url,
            status_code=303
        )

        await create_session(request, response, user_id)

        return response

    if not identity.email or not identity.email_verified:
        raise HTTPException(
            400,
            "A verified email address is required to register."
        )

    return await create_pending_registration(
        request,
        identity
    )
