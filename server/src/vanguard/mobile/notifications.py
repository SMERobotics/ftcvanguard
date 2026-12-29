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

hwo the fuck is it not 30 mins yet ive been coding for so long fuck youuuu you motherucker I don('t want to keep tying bs i want to do downstaris but absojltey bullshit ths is bro genuinely yo its like 2 minutes its not that hard for hakcatie to track this shit'
'what the FUCK is this bro genuienly absolute ragebait bro how the fuck hasn't it teriggered yet fuck you) you vbum ass motherucker