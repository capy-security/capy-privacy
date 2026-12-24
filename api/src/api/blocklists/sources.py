"""Resolve remote blocklist sources from the database."""

from __future__ import annotations

from dataclasses import dataclass

from api.blocklists.formats import BlocklistFormat
from api.models.blocklist_source import BlocklistSourceDB
from api.models.category import CategoryDB


@dataclass(frozen=True)
class BlocklistSource:
    category: str
    description: str
    url: str
    format: BlocklistFormat


def supported_blocklist_categories() -> tuple[str, ...]:
    """Category names that have a configured remote source URL."""
    query = (
        BlocklistSourceDB.select()
        .join(CategoryDB)
        .where(BlocklistSourceDB.url.is_null(False))
        .where(BlocklistSourceDB.url != "")
    )
    names = [
        row.category.name
        for row in query
        if row.category is not None and row.category.name
    ]
    return tuple(sorted(names))


def get_blocklist_source(category: str) -> BlocklistSource:
    """Load URL+format for a category name from the DB."""
    cat = CategoryDB.get_or_none(CategoryDB.name == category)
    if cat is None:
        raise ValueError(f"Unknown blocklist category: {category}")

    row = BlocklistSourceDB.get_or_none(BlocklistSourceDB.category == cat.id)
    if row is None or not (row.url or "").strip():
        raise ValueError(f"No blocklist source configured for category: {category}")

    return BlocklistSource(
        category=cat.name or category,
        description=cat.description or "",
        url=row.url.strip(),
        format=BlocklistFormat(row.format),
    )


def category_has_blocklist_source(category_id: int) -> bool:
    row = BlocklistSourceDB.get_or_none(BlocklistSourceDB.category == category_id)
    return row is not None and bool((row.url or "").strip())
