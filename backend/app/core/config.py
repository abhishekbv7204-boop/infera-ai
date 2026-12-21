import os
from pydantic_settings import BaseSettings
from typing import Optional

_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_DEFAULT_DB_FILE = os.path.join(_BACKEND_DIR, "infera.db").replace("\\", "/")

class Settings(BaseSettings):
    PROJECT_NAME: str = "Infera API"
    VERSION: str = "1.0.0"
    
    # Database - Guaranteed absolute path to backend/infera.db
    DATABASE_URL: str = f"sqlite:///{_DEFAULT_DB_FILE}"
    
    # Storage
    STORAGE_URL: Optional[str] = None
    STORAGE_KEY: Optional[str] = None
    
    # AI Providers (Local Ollama by default)
    AI_PROVIDER: str = "ollama"
    GEMINI_API_KEY: Optional[str] = None
    GOOGLE_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    
    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    OLLAMA_MODEL: str = "llama3.2:1b"
    OLLAMA_EMBED_MODEL: str = "nomic-embed-text:latest"
    
    # Redis Queue
    REDIS_URL: str = "redis://localhost:6379/0"
    
    class Config:
        env_file = os.path.join(_BACKEND_DIR, ".env")
        case_sensitive = True

settings = Settings()

# Export non-empty .env settings into os.environ so services reading os.environ directly stay in sync
for _env_key in (
    "AI_PROVIDER",
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
    "GEMINI_MODEL",
    "OLLAMA_BASE_URL",
    "OLLAMA_MODEL",
    "OLLAMA_EMBED_MODEL",
    "DATABASE_URL",
):
    _val = getattr(settings, _env_key, None)
    if _val and not os.environ.get(_env_key):
        os.environ[_env_key] = str(_val)
