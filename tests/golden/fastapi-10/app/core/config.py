from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "fastapi-10"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"

    DATABASE_URL: str = "sqlite:///./app.db"

    class Config:
        env_file = ".env"


settings = Settings()
