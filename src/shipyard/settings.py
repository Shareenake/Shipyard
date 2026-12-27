"""Application settings."""

import os


class Settings:
    app_name: str = "Shipyard"
    app_version: str = "1.0.0"
    environment: str = "development"
    github_webhook_secret: str = ""
    event_storage_path: str = "events/recorded"
    audit_database_path: str = "audit.db"

    def __init__(self) -> None:
        values = {
            "app_name": self.app_name,
            "app_version": self.app_version,
            "environment": self.environment,
            "github_webhook_secret": self.github_webhook_secret,
            "event_storage_path": self.event_storage_path,
            "audit_database_path": self.audit_database_path,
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
