from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:54335/notification_db"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    jwt_secret_key: str = "change-me-in-env"
    jwt_algorithm: str = "HS256"
    log_level: str = "INFO"

    class Config:
        env_file = ".env"


settings = Settings()
