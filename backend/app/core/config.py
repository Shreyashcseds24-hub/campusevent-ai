from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Campus Event AI"
    environment: str = "development"
    debug: bool = True

    # Database
    database_url: str = "sqlite+aiosqlite:///./campus_event_ai.db"
    database_url_sync: str = "sqlite:///./campus_event_ai.db"

    # LLM (configurable)
    llm_provider: str = "openai"  # openai|azure|ollama|mock
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str = ""
    openai_api_key: str = ""
    llm_temperature: float = 0.2

    # RAG
    chroma_dir: str = "./chroma_data"
    chroma_collection: str = "campus_knowledge"
    embedding_model: str = "all-MiniLM-L6-v2"

    # A2A Policy Reviewer
    policy_a2a_url: str = "http://127.0.0.1:8001"
    policy_a2a_timeout: int = 30

    # n8n
    n8n_webhook_url: str = "http://localhost:5678/webhook/campus-event-request"
    n8n_status_webhook_url: str = "http://localhost:5678/webhook/campus-event-status"
    n8n_enabled: bool = True
    n8n_timeout: int = 10

    # Workflow
    max_revision_iterations: int = 2

    # Paths
    base_dir: Path = Path(__file__).resolve().parents[3]
    upload_dir: str = "./uploads"
    sample_data_dir: str = "./sample_data"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"


settings = Settings()
