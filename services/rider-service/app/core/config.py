from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:54331/rider_db"
    log_level: str = "INFO"

    class Config:
        env_file = ".env"


settings = Settings()
