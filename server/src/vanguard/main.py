from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis
from starlette.middleware.sessions import SessionMiddleware

from vanguard.mobile import mobile
from vanguard.auth import auth
from vanguard.auth.oauth import OAUTH_COOKIE
from vanguard.config import get_settings
from vanguard.db import open_db
from vanguard.ftc import FTCClient
from vanguard.models import Detail
from vanguard.services.schedule import Schedule, get_schedule

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with (
        FTCClient() as client,
        Redis.from_url(
            get_settings().redis_url,
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=3,
            health_check_interval=30,
        ) as redis,
        open_db() as engine
    ):
        await redis.ping()
        app.state.ftc = client
        app.state.redis = redis
        app.state.db = engine
        yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().web_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"],
)
app.add_middleware(SessionMiddleware, secret_key=get_settings().oauth_session_secret.get_secret_value(), session_cookie=OAUTH_COOKIE, max_age=600, same_site="lax", https_only=get_settings().production)

v2 = APIRouter(
    prefix="/api/v2",
    tags=["v2"],
)
v2.include_router(auth)
v2.include_router(mobile)

@app.get(
    "/api/v2/schedule", response_model=Schedule,
    responses={500: {
        "description": "Failed to fetch or process the FTC schedule",
        "content": {"text/plain": {"schema": {"type": "string"}}},
    }},
)
async def schedule(event: str, request: Request) -> Schedule:
    return await get_schedule(event, request.app.state.ftc)


@app.get("/")
def root() -> Detail:
    return Detail(detail="Hello world!")

app.include_router(v2)
