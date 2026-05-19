import logging
from dataclasses import dataclass

import firebase_admin
from firebase_admin import auth, credentials
from fastapi import HTTPException, Request

logger = logging.getLogger(__name__)


@dataclass
class CurrentUser:
    user_id: str
    email: str | None = None


_firebase_initialized = False


def initialize_firebase(service_account_path: str) -> None:
    global _firebase_initialized
    if _firebase_initialized:
        return
    cred = credentials.Certificate(service_account_path)
    firebase_admin.initialize_app(cred)
    _firebase_initialized = True
    logger.info("Firebase Admin SDK initialized")


async def get_current_user(request: Request) -> CurrentUser:
    authorization = request.headers.get("Authorization")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or malformed Authorization header")

    token = authorization[len("Bearer "):]

    try:
        decoded = auth.verify_id_token(token)
    except auth.ExpiredIdTokenError:
        raise HTTPException(status_code=401, detail="Token expired")
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

    return CurrentUser(
        user_id=decoded["uid"],
        email=decoded.get("email"),
    )
