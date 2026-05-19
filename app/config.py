from functools import lru_cache

from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env")

    mongodb_uri: str
    mongodb_db_name: str = "connexsosi"

    firebase_service_account_path: str = "./firebase-service-account.json"

    agent_base_url: str = "http://localhost:8000"
    agent_query_endpoint: str = "/api/v1/query/stream"
    agent_query_timeout: int = 120

    host: str = "0.0.0.0"
    port: int = 8001
    log_level: str = "info"

    max_message_length: int = 2000
    max_conversations_per_user: int = 100
    conversation_history_window: int = 10


@lru_cache
def get_settings() -> Settings:
    return Settings()
