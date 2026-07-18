"""
config.py

Single Responsibility: load and expose all configuration values.

Why this file exists:
Nothing in this project should hardcode API keys or model names directly in
business logic. Every other module imports the `settings` object from here
instead of reading os.environ directly.

Two categories of config live here, on purpose:

1. Environment-backed settings (the Settings class below) - values that
   genuinely differ between machines/deployments or are secrets: API keys,
   which model to call, which frontend origin is allowed to hit the API.
   These come from a .env file via pydantic-settings.

2. Plain constants (below the Settings class) - tuning knobs like chunk
   size, top-k, file size limits. These rarely change once you've picked
   good values, so they're just hardcoded here instead of routed through
   .env. Changing one still means editing one file and restarting the
   server - same as before, just no .env line to keep in sync.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ---- LLM (OpenRouter) settings ----
    # OpenRouter gives access to many models through one OpenAI-compatible API.
    # We keep the key and model name configurable so nobody ever commits a real key.
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_MODEL: str = "openai/gpt-4o-mini"

    # ---- Embedding model settings ----
    # Any sentence-transformers model id works (BGE, MiniLM, etc.) - kept
    # configurable since which one you use can change per environment.
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"

    # ---- CORS ----
    # Comma separated list of frontend origins allowed to call this API.
    # This changes between local dev and production, so it stays in .env.
    CORS_ORIGINS: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origins_list(self) -> list[str]:
        """Turn the comma separated CORS_ORIGINS string into a clean list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


# One shared settings instance, imported everywhere else in the app.
settings = Settings()


# ---- Chunking ----
# Controls how big each text chunk is and how much chunks overlap.
CHUNK_SIZE: int = 500
CHUNK_OVERLAP: int = 50

# ---- Retrieval ----
TOP_K: int = 4

# ---- Storage paths ----
UPLOAD_DIR: str = "uploads"
VECTORSTORE_DIR: str = "vectorstore_data"

# ---- Upload validation ----
MAX_FILE_SIZE_MB: int = 20
ALLOWED_EXTENSIONS: list[str] = [".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg"]

# ---- Misc ----
LOG_LEVEL: str = "INFO"
