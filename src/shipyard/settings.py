"""Application settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed configuration loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Shipyard"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = False
    dry_run: bool = False

    event_storage_path: str = "events/recorded"
    audit_database_path: str = "audit.db"

    github_app_id: str = ""
    github_client_id: str = ""
    github_installation_id: str = ""
    github_private_key_path: str = ".secrets/shipyard-private-key.pem"
    github_webhook_secret: str = ""
    github_bot_login: str = ""
    github_repo_owner: str = ""
    github_repo_name: str = ""


settings = Settings()


def get_settings() -> Settings:
    """Return the active application settings instance."""
    return settings
