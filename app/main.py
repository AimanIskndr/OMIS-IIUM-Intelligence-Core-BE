import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.auth.firebase import initialize_firebase
from app.config import get_settings
from app.db.indexes import ensure_indexes
from app.db.mongodb import mongodb
from app.routes import conversations, health, query

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()

    logging.basicConfig(
        level=s.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    mongodb.connect(s.mongodb_uri, s.mongodb_db_name)
    logger.info("Connected to MongoDB database: %s", s.mongodb_db_name)

    initialize_firebase(s.firebase_service_account_path)

    await ensure_indexes(mongodb.get_db())
    logger.info("Database indexes verified")

    yield

    mongodb.close()
    logger.info("MongoDB connection closed")


app = FastAPI(
    title="Connex SoSi Chat Service",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(health.router, prefix="/api")
app.include_router(conversations.router, prefix="/api")
app.include_router(query.router, prefix="/api")
