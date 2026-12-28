"""Application settings."""

import os


class Settings:
    app_name: str = "Shipyard"
    app_version: str = "1.0.0"
    environment: str = "development"
    github_webhook_secret: str = ""
    event_storage_path: str = "events/recorded"
    audit_database_path: str = "audit.db"
    debug: bool = True
    github_app_id: str = ""
    github_private_key_path: str = ""
    github_installation_id: str = ""
    github_client_id: str = ""
    github_private_key_path: str = ".secrets/shipyard-private-key.pem"

    def __init__(self) -> None:
        values = {
            "app_name": self.app_name,
            "app_version": self.app_version,
            "environment": self.environment,
            "github_webhook_secret": self.github_webhook_secret,
            "event_storage_path": self.event_storage_path,
            "audit_database_path": self.audit_database_path,
            "github_app_id": self.github_app_id,
            "github_private_key_path": self.github_private_key_path,
            "github_installation_id": self.github_installation_id,
            "github_client_id": self.github_client_id,
            "github_private_key_path": self.github_private_key_path,
        }

        try:
            with open(".env", encoding="utf-8") as env_file:
                for line in env_file:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    key, separator, value = line.partition("=")
                    if separator:
                        key = key.strip().removeprefix("export ").lower()
                        if key in values:
                            values[key] = value.strip().strip("\"'")
        except FileNotFoundError:
            pass

        for key, default in values.items():
            setattr(self, key, os.environ.get(key.upper(), default))


settings = Settings()

def get_settings() -> Settings:
    return settings