from pydantic_settings import BaseSettings

#This reads the values from .env instead of hardcoding credentials.
class Settings(BaseSettings):
    postgres_db: str
    postgres_user: str
    postgres_password: str
    database_url: str

    class Config:
        env_file = ".env"


settings = Settings()