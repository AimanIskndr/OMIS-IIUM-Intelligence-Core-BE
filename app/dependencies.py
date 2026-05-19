from fastapi import Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.auth.firebase import CurrentUser, get_current_user
from app.config import Settings, get_settings
from app.db.mongodb import mongodb


async def get_db() -> AsyncIOMotorDatabase:
    return mongodb.get_db()


async def get_authenticated_user(
    user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    return user


def get_app_settings() -> Settings:
    return get_settings()
