import os

# Grabs the folder where the script runs.
BASEDIR = os.path.abspath(os.path.dirname(__file__))
BD_PATH_DEV = "database/database.db"
BD_PATH_PROD = "/var/capy/database/database.db"


def _cors_origins(*extra: str) -> list[str]:
    domain = os.environ.get("DOMAIN", "localhost")
    return [
        *extra,
        f"https://admin.{domain}",
        f"https://api.{domain}",
    ]


class BaseConfig:
    """
    Configuration base, for all environments.
    """

    api_name: str = "Capy Privacy API"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Blocklist sources (override via BLOCKLIST_*_URL env vars)
    blocklist_ads_url = os.environ.get(
        "BLOCKLIST_ADS_URL",
        "https://v.firebog.net/hosts/AdguardDNS.txt",
    )
    blocklist_malware_url = os.environ.get(
        "BLOCKLIST_MALWARE_URL",
        "https://v.firebog.net/hosts/Prigent-Malware.txt",
    )
    blocklist_tracking_url = os.environ.get(
        "BLOCKLIST_TRACKING_URL",
        "https://v.firebog.net/hosts/Easyprivacy.txt",
    )
    blocklist_phishing_url = os.environ.get(
        "BLOCKLIST_PHISHING_URL",
        "https://v.firebog.net/hosts/RPiList-Phishing.txt",
    )
    blocklist_adult_url = os.environ.get(
        "BLOCKLIST_ADULT_URL",
        "https://raw.githubusercontent.com/blocklistproject/Lists/master/porn.txt",
    )
    blocklist_gambling_url = os.environ.get(
        "BLOCKLIST_GAMBLING_URL",
        "https://raw.githubusercontent.com/blocklistproject/Lists/master/gambling.txt",
    )


class ProductionConfig(BaseConfig):
    api_env = "production"
    api_secret = os.environ.get("API_SECRET", "")
    origins = _cors_origins()
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASEDIR, BD_PATH_PROD)}"


class DevelopmentConfig(BaseConfig):
    api_env = "development"
    api_secret = "capybara"
    origins = _cors_origins("http://localhost:5173")
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASEDIR, BD_PATH_DEV)}"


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
