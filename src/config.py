from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    GEMINI_API_KEY: str = "fake_key"
    USE_REAL_GEMINI: bool = False
    DB_PATH: str = "agente.db"
    DATABASE_URL: str = "sqlite:///agente.db"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
