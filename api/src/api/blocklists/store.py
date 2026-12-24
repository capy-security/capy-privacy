"""Persist extracted blocklist domains into the database."""

import logging
from collections.abc import Iterable, Iterator

from peewee import chunked

from api.blocklists.extract import iter_domains
from api.blocklists.sources import BlocklistSource
from api.db import database
from api.models.category import CategoryDB
from api.models.domain import DomainDB

logger = logging.getLogger(__name__)


def domain_rows(source: BlocklistSource) -> Iterator[dict]:
    """Ensure category exists and yield DomainDB insert dicts."""
    category, _ = CategoryDB.get_or_create(
        name=source.category,
        defaults={"description": source.description},
    )
    for domain in iter_domains(source):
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
    Bulk-insert domain rows in batches.

    Returns:
        (success, newly_inserted, attempted)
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
