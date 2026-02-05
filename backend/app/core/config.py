from pydantic import BaseModel


class Settings(BaseModel):
    api_prefix: str = "/api/v1"
    sqlite_path: str = "backend/data/app.db"

    cors_allow_origins: list[str] = ["http://localhost:3000"]

    # Optional Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    ollama_timeout_seconds: float = 8.0


settings = Settings()
