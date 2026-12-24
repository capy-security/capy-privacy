"""SQLite connection, model binding, and schema ensure."""

from __future__ import annotations

import logging
import os
from enum import Enum
from pathlib import Path

from peewee import OperationalError, SqliteDatabase

from api.configuration import BD_PATH_DEV, BD_PATH_PROD, api_conf
from api.models.allowed_ip import AllowedIPDB
from api.models.blocklist_source import BlocklistSourceDB
from api.models.category import CategoryDB
from api.models.client import ClientDB
from api.models.domain import DomainDB
from api.models.group import AssociationCategories, AssociationClients, GroupDB
from api.models.metric import MetricDB
from api.models.statistic import StatisticDB
from api.models.user import UserDB

logger = logging.getLogger(__name__)

# api/src/api/db/connection.py → parents[3] = api/ (uv project root)
_PROJECT_ROOT = Path(__file__).resolve().parents[3]

tables = {
    "allowed_ip": AllowedIPDB,
    "blocklist_source": BlocklistSourceDB,
    "category": CategoryDB,
    "client": ClientDB,
    "domain": DomainDB,
    "group": GroupDB,
    "metric": MetricDB,
    "statistic": StatisticDB,
    "user": UserDB,
}


class Tables(str, Enum):
    allowed_ip = "allowed_ip"
    blocklist_source = "blocklist_source"
    category = "category"
    client = "client"
    domain = "domain"
    group = "group"
    metric = "metric"
    statistic = "statistic"
    user = "user"


def get_database_path() -> str:
    """Absolute path to the SQLite file for the current environment."""
    if api_conf.api_env == "production":
        db_path = BD_PATH_PROD
    else:
        db_path = str(_PROJECT_ROOT / BD_PATH_DEV)

    db_dir = os.path.dirname(db_path)
    if db_dir and not os.path.exists(db_dir):
        logger.info(f"Creating database directory: {db_dir}")
        os.makedirs(db_dir, exist_ok=True)

    return db_path


database = SqliteDatabase(get_database_path(), pragmas={"journal_mode": "wal"})


def _bind_models() -> None:
    AllowedIPDB._meta.database = database
    BlocklistSourceDB._meta.database = database
    CategoryDB._meta.database = database
    DomainDB._meta.database = database
    ClientDB._meta.database = database
    GroupDB._meta.database = database
    MetricDB._meta.database = database
    StatisticDB._meta.database = database
    UserDB._meta.database = database
    AssociationClients._meta.database = database
    AssociationCategories._meta.database = database


def _seed_bootstrap_allowed_ip() -> None:
    """If the allowlist is empty, seed IP_ADDRESS so DNS is not locked out after upgrade."""
    from api.dnsdist import try_sync_acl_from_database

    ip_address = (os.environ.get("IP_ADDRESS") or "").strip()
    if not ip_address:
        return
    try:
        if AllowedIPDB.select().exists():
            return
        AllowedIPDB.create(ip=ip_address, reason="Bootstrap allowlist entry")
        logger.info(f"Seeded empty allowlist with IP_ADDRESS={ip_address}")
        try_sync_acl_from_database()
    except (OperationalError, OSError, RuntimeError, ValueError) as e:
        logger.warning(f"Could not seed bootstrap allowed IP: {e}")


def _ensure_metric_applied_policy_column() -> None:
    """Add applied_policy to existing metric tables (create_tables safe=True won't alter)."""
    try:
        cols = [
            row[1]
            for row in database.execute_sql("PRAGMA table_info(metric)").fetchall()
        ]
        if "applied_policy" not in cols:
            database.execute_sql(
                "ALTER TABLE metric ADD COLUMN applied_policy VARCHAR(128)"
            )
            logger.info("Added applied_policy column to metric table")
    except OperationalError as e:
        logger.warning(f"Could not ensure metric.applied_policy column: {e}")


def _seed_builtin_blocklist_sources() -> None:
    """Create missing built-in blocklist_source rows; never overwrite customs."""
    from api.blocklists.defaults import BUILTIN_BLOCKLIST_DEFAULTS

    try:
        for default in BUILTIN_BLOCKLIST_DEFAULTS.values():
            category = CategoryDB.get_or_none(CategoryDB.name == default.category)
            if category is None:
                continue
            existing = BlocklistSourceDB.get_or_none(
                BlocklistSourceDB.category == category.id
            )
            if existing is not None:
                continue
            BlocklistSourceDB.create(
                category=category,
                url=default.url,
                format=default.format.value,
            )
            logger.info(f"Seeded blocklist source for category={default.category}")
    except (OperationalError, OSError, ValueError) as e:
        logger.warning(f"Could not seed blocklist sources: {e}")


def _ensure_tables() -> None:
    _bind_models()
    database.create_tables(
        [
            AllowedIPDB,
            CategoryDB,
            BlocklistSourceDB,
            DomainDB,
            ClientDB,
            GroupDB,
            MetricDB,
            StatisticDB,
            UserDB,
            AssociationClients,
            AssociationCategories,
        ],
        safe=True,
    )
    _ensure_metric_applied_policy_column()
    _seed_bootstrap_allowed_ip()
    _seed_builtin_blocklist_sources()


def get_database() -> bool:
    """Connect lazily; returns False if unavailable."""
    if database.is_closed():
        logger.info("Connecting to database")
        try:
            database.connect()
            _ensure_tables()
            return True
        except OperationalError:
            logger.error("Database unavailable")
            return False
    return True


def get_database_fastapi() -> SqliteDatabase:
    """FastAPI dependency: connected SQLite database."""
    if database.is_closed():
        database.connect()
        _ensure_tables()
    return database


async def close_database() -> None:
    """Close the database connection."""
    if not database.is_closed():
        logger.info("Closing database connection")
        database.close()
    else:
        logger.warning("Database connection already closed")
