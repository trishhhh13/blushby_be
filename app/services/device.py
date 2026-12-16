from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import UserDevice
from app.schemas.user import DeviceCreate


def upsert_user_device(db: Session, user_id: UUID, device_payload: DeviceCreate) -> None:
    """Create or update a user's device record and refresh last_seen_at."""
    now = datetime.now(timezone.utc)
    existing_device = db.scalar(
        select(UserDevice).where(
            UserDevice.user_id == user_id,
            UserDevice.device_id == device_payload.device_id,
        )
    )
    if existing_device is None:
        db.add(
            UserDevice(
                user_id=user_id,
                device_id=device_payload.device_id,
                platform=device_payload.platform,
                push_token=device_payload.push_token,
                last_seen_at=now,
            )
        )
    else:
        existing_device.platform = device_payload.platform
        existing_device.push_token = device_payload.push_token
        existing_device.is_active = True
        existing_device.last_seen_at = now

