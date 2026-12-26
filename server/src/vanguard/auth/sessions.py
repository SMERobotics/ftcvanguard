import logging

from datetime import datetime, timedelta, UTC
from hashlib import sha256
from secrets import token_urlsafe
from typing import Annotated

from fastapi import Depends, Response, Request, HTTPException, Security
from fastapi.security import APIKeyCookie
from pydantic import BaseModel, AwareDatetime, ValidationError
from redis.exceptions import RedisError
from sqlalchemy import update
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select
from starlette.concurrency import run_in_threadpool

from vanguard.config import get_settings
from vanguard.models import User, UserPublic, UserSession

settings = get_settings()
logger = logging.getLogger(__name__)

SESSION_IDLE_TTL = timedelta(days=7)
SESSION_MAX_TTL = timedelta(days=30)
SESSION_CACHE_TTL = timedelta(seconds=60)

SESSION_COOKIE = (
    "__Host-vanguard-session"
    if settings.production
    else "vanguard-session"
)

SessionToken = Annotated[
    str | None,
    Security(APIKeyCookie(name=SESSION_COOKIE, scheme_name="SessionCookie", auto_error=False)),
]

class SessionData(BaseModel):
    user: UserPublic
    authenticated_at: AwareDatetime
    expires_at: AwareDatetime
    idle_expires_at: AwareDatetime
    cache_until: AwareDatetime

def hash_token(token: str):
    return sha256(token.encode()).hexdigest()

def session_key(token_hash: str):
    return f"auth:session:{token_hash}"

def write_session(engine, new: UserSession | None = None, revoke: str | None = None):
    with Session(engine) as db, db.begin():
        if revoke:
            db.exec(
                update(UserSession)
                .where(UserSession.token_hash == revoke)
                .values(revoked=True)
            )

        if new:
            db.add(new)

async def persist_session(request: Request, new: UserSession | None = None, revoke: str | None = None):
    try:
        await run_in_threadpool(
            write_session,
            request.app.state.db,
            new,
            revoke,
        )

    except SQLAlchemyError as e:
        raise HTTPException(status_code=503, detail="Session service unavailable") from e

    if revoke:
        try:
            await request.app.state.redis.set(
                session_key(revoke),
                "revoked",
                ex=int(SESSION_CACHE_TTL.total_seconds()),
            )
        except RedisError:
            logger.warning("Failed to validate session cache")

async def create_session(request: Request, response: Response, user_id: int):
    token = token_urlsafe(32)
    now = datetime.now(UTC)

    previous = request.cookies.get(SESSION_COOKIE)

    session = UserSession(
        token_hash=hash_token(token),
        user_id=user_id,
        created_at=now,
        authenticated_at=now,
        expires_at=now + SESSION_MAX_TTL,
        idle_expires_at=now + SESSION_IDLE_TTL,
    )

    await persist_session(
        request,
        new=session,
        revoke=hash_token(previous) if previous else None
    )

    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        secure=settings.production,
        samesite="lax",
        max_age=int(SESSION_MAX_TTL.total_seconds()),
        path="/"
    )

    response.headers["Cache-Control"] = "no-store"

def load_session_from_db(engine, token_hash: str):
    with Session(engine) as db, db.begin():
        statement = (
            select(UserSession, User)
            .join(User, User.id == UserSession.user_id)
            .where(UserSession.token_hash == token_hash)
            .with_for_update(of=UserSession)
        )

        result = db.exec(statement).one_or_none()

        if result is None:
            return None

        session, user = result
        now = datetime.now(UTC)

        if session.revoked or session.expires_at <= now or session.idle_expires_at <= now:
            return None

        idle_expires_at = min(
            now + SESSION_IDLE_TTL,
            session.expires_at,
        )

        if idle_expires_at > session.idle_expires_at + SESSION_CACHE_TTL:
            session.idle_expires_at = idle_expires_at

        return SessionData(
            user=UserPublic.model_validate(
                user,
                from_attributes=True
            ),
            authenticated_at=session.authenticated_at,
            expires_at=session.expires_at,
            idle_expires_at=session.idle_expires_at,
            cache_until=min(
                now + SESSION_CACHE_TTL,
                session.expires_at,
                session.idle_expires_at
            ),
        )

async def resolve_session(request: Request, token: str | None, *, use_cache: bool = True):
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    token_hash = hash_token(token)
    key=session_key(token_hash)
    redis = request.app.state.redis
    cache_available = use_cache

    if use_cache:
        try:
            data = await redis.get(key)
        except RedisError:
            cache_available = False
            data = None

        if data == "revoked":
            raise HTTPException(status_code=401, detail="Revoked")

        if data:
            try:
                session = SessionData.model_validate_json(data)

                if session.cache_until > datetime.now(UTC):
                    return session

            except ValidationError:
                logger.warning("Invalid session cache")

    try:
        session = await run_in_threadpool(
            load_session_from_db,
            request.app.state.db,
            token_hash,
        )

    except SQLAlchemyError as e:
        logger.error("Failed to load session")
        raise HTTPException(503, "Session service unavailable") from e

    if session is None:
        raise HTTPException(401, "Invalid or expired session")

    if cache_available:
        ttl = int(
            (session.cache_until - datetime.now(UTC)).total_seconds()
        )

        if ttl > 0:
            try:
                await redis.set(
                    key,
                    session.model_dump_json(),
                    ex=ttl,
                    nx=True,
                )
            except RedisError:
                logger.warning("Failed to populate session cache")

    return session

async def get_session(request: Request, token: SessionToken):
    return await resolve_session(request, token)

async def get_fresh_session(request: Request, token: SessionToken):
    return await resolve_session(request, token, use_cache=False)

CurrentSession = Annotated[SessionData, Depends(get_session)]

FreshSession = Annotated[SessionData, Depends(get_fresh_session)]
