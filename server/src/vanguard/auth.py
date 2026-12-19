from typing import Annotated
from datetime import datetime, UTC, timedelta

from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlmodel import Field, SQLModel, Session, select
from fastapi import APIRouter, Depends, Request, HTTPException
from pwdlib import PasswordHash
from pydantic import BaseModel
import jwt

from vanguard.config import get_settings
from vanguard.db import get_db, DB

SECRET_KEY = get_settings().secret_key
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

auth = APIRouter(prefix="/auth", tags=["auth"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v2/auth/token")

password_hasher = PasswordHash.recommended()

class User(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    username: str = Field(unique=True)
    password: str
    full_name: str

class UserPublic(BaseModel):
    id: int
    username: str
    full_name: str

def verify_password(password, hashed_password):
    return password_hasher.verify(password, hashed_password)

def hash_password(password):
    return password_hasher.hash(password)

def create_jwt_token(user: User):
    now = datetime.now(UTC)

    to_encode = {
        "sub": user.id,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    }
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def decode_jwt_token(token: str):
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM], options={"require": ["sub", "exp", "iat"]})

def get_user_from_jwt_token(token: Annotated[str, Depends(oauth2_scheme)], db: DB):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        uid = payload.get("sub")
        query = select(User).where(User.id == uid)
        user = db.exec(query).one()
    except Exception:
        raise HTTPException(status_code=404, detail="User not found.")

    return user

@auth.post("/token")
def _api_v2_auth_token(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: Annotated[DB, Depends(get_db)]):
    try:
        statement = select(User).where(User.username == form_data.username)
        user = db.exec(statement).one()

        if user is None or not verify_password(form_data.password, user.password):
            raise HTTPException(status_code=404, detail="Incorrect username or password")
    except Exception:
        raise HTTPException(status_code=401, detail="Incorrect username or password")

    return {
        "access_token": create_jwt_token(user),
        "token_type": "bearer"
    }

@auth.get("/users/me")
def _api_v2_auth_users_me(request: Request, token: Annotated[str, Depends(oauth2_scheme)]):
    with Session(request.app.state.db) as session:
        token_data = decode_jwt_token(token)

        try:
            query = select(User).where(token_data["sub"] == User.id)
            user = session.exec(query).one()
        except Exception:
            raise HTTPException(status_code=404, detail="User not found.")

    return user