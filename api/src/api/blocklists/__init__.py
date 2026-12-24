"""Blocklist download, parsing, and DB load helpers."""

from api.blocklists.formats import BlocklistFormat, parse_blocklist_line


async def load_category_domains(category: str) -> tuple[bool, int, int]:
    """
    Load domains for a known blocklist category into the database.

    Returns:
        (success, newly_inserted, attempted)
    """
    from api.blocklists.sources import get_blocklist_source
    from api.blocklists.store import domain_rows, insert_domains_chunked

    source = get_blocklist_source(category)
    return await insert_domains_chunked(domain_rows(source), batch_size=1000)


def supported_blocklist_categories() -> tuple[str, ...]:
    from api.blocklists.sources import supported_blocklist_categories as _supported

    return _supported()


def get_blocklist_source(category: str):
    from api.blocklists.sources import get_blocklist_source as _get

    return _get(category)


def validate_blocklist_url(url: str, fmt: BlocklistFormat):
    from api.blocklists.validate import validate_blocklist_url as _validate

    return _validate(url, fmt)


__all__ = [
    "BlocklistFormat",
    "get_blocklist_source",
    "load_category_domains",
    "parse_blocklist_line",
    "supported_blocklist_categories",
    "validate_blocklist_url",
]
