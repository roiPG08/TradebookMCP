from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8')
    database_url: str = "postgresql://postgres:postgres@localhost:5432/tradebook"
    notion_api_key: SecretStr
    notion_db_id: str

settings = Settings()