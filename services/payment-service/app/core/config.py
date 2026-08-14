from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:54336/payment_db"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    base_fare: float = 40.0
    per_km_rate: float = 12.0
    log_level: str = "INFO"

    class Config:
        env_file = ".env"


settings = Settings()
