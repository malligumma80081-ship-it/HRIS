from pydantic_settings import BaseSettings, SettingsConfigDict



class Settings(BaseSettings):
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    backend_url: str = "http://127.0.0.1:8000"

    max_file_size_mb: int = 10
    max_report_characters: int = 30000
    ollama_timeout: int = 180

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
