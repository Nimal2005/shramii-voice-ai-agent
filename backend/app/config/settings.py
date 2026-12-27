from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    api_auth_token: str = "dev-shramii-token"

    google_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "text-embedding-004"

    langchain_tracing_v2: bool = True
    langchain_api_key: str = ""
    langchain_project: str = "shramii-voice-ai-agent"
    langchain_endpoint: str = "https://api.smith.langchain.com"

    database_url: str = "sqlite:///./shramii_local.db"
    mongodb_uri: str = ""
    mongodb_db: str = "shramii_logs"

    telephony_enabled: bool = False


settings = Settings()
