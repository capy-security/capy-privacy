"""API configuration (env-backed)."""

from __future__ import annotations

import os

BD_PATH_DEV = "database/database.db"
BD_PATH_PROD = "/var/capy/database/database.db"


def _cors_origins(*extra: str) -> list[str]:
    domain = os.environ.get("DOMAIN", "localhost")
    return [
        *extra,
        f"https://admin.{domain}",
        f"https://api.{domain}",
    ]


def _env(name: str, default: str = "") -> str:
    return (os.environ.get(name) or default).strip()


def _env_int(name: str, default: int) -> int:
    raw = _env(name, str(default))
    try:
        return int(raw)
    except ValueError:
        return default


class BaseConfig:
    """Shared settings for all environments."""

    api_name: str = "Capy Privacy API"

    # --- SQLite paths ---
    db_path_dev: str = BD_PATH_DEV
    db_path_prod: str = BD_PATH_PROD

    # --- dnsdist console (ACL sync) ---
    core_host: str = _env("CORE_HOST", "host.docker.internal")
    dnsdist_console_port: int = _env_int("DNSDIST_CONSOLE_PORT", 5199)
    dnsdist_console_key: str = _env("DNSDIST_CONSOLE_KEY", "")


class ProductionConfig(BaseConfig):
    api_env = "production"
    api_secret = _env("API_SECRET", "")
    origins = _cors_origins()


class DevelopmentConfig(BaseConfig):
    api_env = "development"
    api_secret = "capybara"
    origins = _cors_origins("http://localhost:5173")


choice = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
}


def get_config():
    api_env = os.environ.get("API_ENV")
    config = choice.get(api_env or "production")
    if config is ProductionConfig and not config.api_secret:
        raise ValueError(
            "API_SECRET environment variable is required in production. "
            "Run prerequisites.sh to generate .env with API_SECRET, or set API_SECRET when starting the API."
        )
    return config


api_conf = get_config()
