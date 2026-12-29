from datetime import datetime, UTC
from enum import Enum

from sqlmodel import SQLModel, Field, UniqueConstraint
from pydantic import BaseModel, Field as PydanticField
from uuid import UUID, uuid4

class User(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    username: str = Field(unique=True)
    password: str | None = None
    full_name: str
    team_number: int | None = None

class UserPublic(BaseModel):
    id: int
    username: str
    full_name: str
    team_number: int | None = None

class Detail(BaseModel):
    detail: str

class OAuthUser(SQLModel, table=True):
    __table_args__ = (
        UniqueConstraint('issuer', 'subject'),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: int = Field(foreign_key='user.id', index=True)

    provider: str
    issuer: str
    subject: str

class UserSession(SQLModel, table=True):
    token_hash: str = Field(primary_key=True)
    user_id: int = Field(foreign_key='user.id', index=True, ondelete="CASCADE")

    created_at: datetime
    authenticated_at: datetime
    expires_at: datetime
    idle_expires_at: datetime

    revoked: bool = False

class Registration(BaseModel):
    provider: str
    email: str
    full_name: str

class Onboard(BaseModel):
    team_number: int = PydanticField(ge=1, le=2_147_483_647)

class NotificationRequest(BaseModel):
    token: str
    title: str
    body: str
    data: dict[str, str] | None = None

class DeviceType(str, Enum):
    IOS='ios'
    ANDROID='android'

class Device(SQLModel, table=True):
    id: int = Field(primary_key=True, default=None)
    user_id: int = Field(foreign_key='user.id', index=True, ondelete="CASCADE")
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    device_type: DeviceType

    token: str
    active: bool = Field(default=True)

class DeviceRegistration(BaseModel):
    token: str
    platform: DeviceType