from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://scp:scp@localhost:5432/scp"
    aw_base_url: str = "http://localhost:5600"
    aw_host_header: str = "localhost:5600"
