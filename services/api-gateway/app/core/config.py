from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    jwt_secret_key: str = "change-me-in-env"
    jwt_algorithm: str = "HS256"

    auth_service_url: str = "http://auth-service:8000"
    rider_service_url: str = "http://rider-service:8000"
    driver_service_url: str = "http://driver-service:8000"
    trip_service_url: str = "http://trip-service:8000"
    notification_service_url: str = "http://notification-service:8000"

    log_level: str = "INFO"
    cors_allowed_origins: str = "http://localhost:3000"

    class Config:
        env_file = ".env"


settings = Settings()
