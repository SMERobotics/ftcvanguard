from http.client import HTTPException

from firebase_admin import credentials, messaging
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import select

import firebase_admin

from vanguard.auth import CurrentUser
from vanguard.config import get_settings
from vanguard.db import DB
from vanguard.models import NotificationRequest, DeviceRegistration, Device
from vanguard.mobile import mobile

settings = get_settings()

cred = credentials.Certificate(settings.firebase_credential_path)
firebase_admin.initialize_app(cred)

async def send_notification(req: NotificationRequest):
    message = messaging.Message(
        notification=messaging.Notification(
            title=req.title,
            body=req.body,
        ),
        data=req.data,
        token=req.token
    )

    res = messaging.send(message)
    return res

@mobile.post("/device/register")
async def _api_v2_mobile_device_register(device: DeviceRegistration, db: DB, user: CurrentUser):
    try:
        db.begin()
        newdevice = Device(user_id=user.id, device_type=device.platform, token=device.token)
        db.add(newdevice)
        db.commit()
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(401, f"Error registering device: {e}")

@mobile.get("/device/status")
async def _api_v2_mobile_device_status(user: CurrentUser, db: DB):
    try:
        statement = select(Device).where(user.id == Device.user_id and Device.active)
        device = db.exec(statement).first()
    except SQLAlchemyError as e:
        raise HTTPException(401, f"Error fetching device status: {e}")

    return device
