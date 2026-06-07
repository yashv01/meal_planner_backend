from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    ENV: str = "development"
    PROJECT_NAME: str = "Meal Planner Service"
    DATABASE_URL: str = "sqlite+aiosqlite:///./meal_planner.db"
    REDIS_URL: str = "redis://localhost:6379/0"

    # Automatically look for a .env file in the root directory
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()