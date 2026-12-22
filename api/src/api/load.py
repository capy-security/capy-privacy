import asyncio
import logging
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from urllib.request import urlretrieve

from peewee import chunked

from api.configuration import api_conf
from api.database import database, get_database
from api.models.category import CategoryDB
from api.models.domain import DomainDB

logger = logging.getLogger(__name__)

BLOCKLIST_TMP_DIR = Path("/tmp/capy-blocklists")


class BlocklistFormat(str, Enum):
    """How domain lines are encoded in the remote file."""

    PLAIN = "plain"  # one domain per line
    HOSTS = "hosts"  # "0.0.0.0 domain" / "127.0.0.1 domain"


@dataclass(frozen=True)
class BlocklistSource:
    category: str
    description: str
    url: str
    format: BlocklistFormat


def _blocklist_sources() -> dict[str, BlocklistSource]:
    """Category → source metadata (URLs come from config)."""
    return {
        "ads": BlocklistSource(
            category="ads",
            description="Advertisement domains",
            url=api_conf.blocklist_ads_url,
            format=BlocklistFormat.PLAIN,
        ),
        "malware": BlocklistSource(
            category="malware",
            description="Malware domains",
            url=api_conf.blocklist_malware_url,
            format=BlocklistFormat.PLAIN,
        ),
        "tracking": BlocklistSource(
            category="tracking",
            description="Tracking and telemetry domains",
            url=api_conf.blocklist_tracking_url,
            format=BlocklistFormat.PLAIN,
        ),
        "phishing": BlocklistSource(
            category="phishing",
            description="Phishing domains",
            url=api_conf.blocklist_phishing_url,
            format=BlocklistFormat.PLAIN,
        ),
        "adult": BlocklistSource(
            category="adult",
            description="Adult content",
            url=api_conf.blocklist_adult_url,
            format=BlocklistFormat.HOSTS,
        ),
        "gambling": BlocklistSource(
            category="gambling",
            description="Gambling domains",
            url=api_conf.blocklist_gambling_url,
            format=BlocklistFormat.HOSTS,
        ),
    }


def supported_blocklist_categories() -> tuple[str, ...]:
    return tuple(_blocklist_sources().keys())


def parse_blocklist_line(line: str, fmt: BlocklistFormat) -> str | None:
    """
    Extract a domain from one blocklist line, or None if the line is skippable.
    """
    line = line.strip()
    if not line or line.startswith(("#", "!")):
        return None

    if fmt is BlocklistFormat.PLAIN:
        # Allow optional trailing comments: "example.com # note"
        cleaned = line.split("#", 1)[0].strip()
        if not cleaned:
            return None
        domain = cleaned.split()[0]
    else:
        parts = line.split()
        if len(parts) < 2:
            return None
        # hosts: <ip> <domain> [aliases...]
        domain = parts[1]

    domain = domain.strip(".").lower()
    if not domain or domain in {"localhost", "local", "broadcasthost"}:
        return None
    if "/" in domain:
        return None
    return domain


def domains_generator(source: BlocklistSource) -> Iterator[dict]:
    """Download a blocklist and yield domain rows for bulk insert."""
    category, _ = CategoryDB.get_or_create(
        name=source.category,
        defaults={"description": source.description},
    )

    BLOCKLIST_TMP_DIR.mkdir(parents=True, exist_ok=True)
    filename = BLOCKLIST_TMP_DIR / f"{source.category}.txt"

    logger.info(f"Downloading blocklist category={source.category} url={source.url}")
    urlretrieve(source.url, filename)

    with open(filename, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            domain = parse_blocklist_line(line, source.format)
            if domain is None:
                continue
            yield {
                "name": domain,
                "category": category.id,
                "isactive": True,
                "ip": "127.0.0.1",
            }


def _sqlite_rows_changed() -> int:
    """Rows modified by the last SQL statement (SQLite changes())."""
    return database.execute_sql("SELECT changes()").fetchone()[0]


async def insert_domains_chunked(
    domains: Iterable[dict], batch_size: int = 1000
) -> tuple[bool, int, int]:
    """
    Async bulk insert of domains using chunked batches.

    Returns:
        tuple: (success, newly_inserted, attempted)
        - newly_inserted: rows actually written (conflicts ignored via unique name)
        - attempted: parsed domain rows from the list that we tried to insert

    Note: Peewee's insert_many().execute() returns the last row id on SQLite,
    not the number of rows inserted — use changes() instead.
    """
    total_inserted = 0
    total_attempted = 0

    try:
        with database.atomic():
            for batch in chunked(domains, batch_size):
                total_attempted += len(batch)
                DomainDB.insert_many(batch).on_conflict_ignore().execute()
                total_inserted += _sqlite_rows_changed()
        return True, total_inserted, total_attempted
    except Exception:
        logger.exception("Failed to insert blocklist domains")
        return False, total_inserted, total_attempted


async def load_category_domains(category: str) -> tuple[bool, int, int]:
    """
    Load domains for a known blocklist category into the database.

    Returns:
        tuple: (success, total_inserted, total_attempted)
    """
    sources = _blocklist_sources()
    source = sources.get(category)
    if source is None:
        raise ValueError(f"Unknown blocklist category: {category}")

    domains = domains_generator(source)
    return await insert_domains_chunked(domains, batch_size=1000)


async def load_ads_domains() -> tuple[bool, int, int]:
    """Backward-compatible wrapper for the ads blocklist."""
    return await load_category_domains("ads")


if __name__ == "__main__":
    get_database()
    asyncio.run(load_ads_domains())
