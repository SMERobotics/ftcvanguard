from contextlib import asynccontextmanager
from typing import Annotated

from sqlmodel import create_engine, SQLModel, Session
from fastapi import Request, Depends

from vanguard.config import get_settings
from vanguard.auth import User

@asynccontextmanager
async def open_db():
    engine = create_engine(get_settings().database_url)

    try:
        SQLModel.metadata.create_all(engine)
        yield engine
    finally:
        engine.dispose()

def get_db(request: Request):
    with Session(request.app.state.db) as session:
        yield session


DB = Annotated[Session, Depends(get_db)]