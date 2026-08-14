from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:54334/matching_db"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    driver_service_url: str = "http://localhost:8003"
    search_radius_km: float = 5.0
    log_level: str = "INFO"

    class Config:
        env_file = ".env"


settings = Settings()
