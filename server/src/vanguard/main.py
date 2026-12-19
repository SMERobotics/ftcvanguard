from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis

from vanguard.auth import auth
from vanguard.config import get_settings
from vanguard.db import open_db
from vanguard.ftc import FTCClient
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
        ) as redis,
        open_db() as engine
    ):
        await redis.ping()
        app.state.ftc = client
        app.state.redis = redis
        app.state.db = engine
        yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().web_origins)

v2 = APIRouter(
    prefix="/api/v2",
    tags=["v2"],
)
v2.include_router(auth)

@app.get("/api/v2/schedule", response_model=Schedule)
async def schedule(event: str, request: Request) -> Schedule:
    return await get_schedule(event, request.app.state.ftc)


@app.get("/")
def root():
    return {"detail": "Hello world!"}

app.include_router(v2)