
from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field


# Represents the configuration of one LLM model
class ModelConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str = ""
    provider: Literal["google", "groq"]
    model: str
    temperature: float = Field(default=0, ge=0, le=2)


# Represents default LLM execution settings
class ModelDefaults(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_retries: int = Field(default=2, ge=0)
    timeout_seconds: int = Field(default=60, gt=0)
    max_tokens: int = Field(default=4096, gt=0)
    streaming: bool = False


# Represents the complete YAML configuration
class ModelsConfiguration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    models: dict[str, ModelConfig]
    defaults: ModelDefaults = Field(
        default_factory=ModelDefaults
    )


# Locate models.yaml from the project root
PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODELS_FILE = PROJECT_ROOT / "config" / "models.yaml"


@lru_cache(maxsize=1)
def load_models_config() -> ModelsConfiguration:
    if not MODELS_FILE.exists():
        raise FileNotFoundError(
            f"Model configuration not found: {MODELS_FILE}"
        )

    with MODELS_FILE.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file)

    if not isinstance(data, dict):
        raise ValueError("Model configuration must be a YAML mapping")

    return ModelsConfiguration.model_validate(data)


def get_model_config(role: str) -> ModelConfig:
    configuration = load_models_config()

    if role not in configuration.models:
        raise ValueError(
            f"No model configuration found for role: {role}"
        )

    return configuration.models[role]
