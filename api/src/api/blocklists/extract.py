"""Download remote blocklists and extract domain names."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from pathlib import Path
from urllib.request import Request, urlopen

from api.blocklists.formats import parse_blocklist_line
from api.blocklists.sources import BlocklistSource

logger = logging.getLogger(__name__)

BLOCKLIST_TMP_DIR = Path("/tmp/capy-blocklists")
DOWNLOAD_TIMEOUT_SECONDS = 120
DOWNLOAD_CHUNK_SIZE = 64 * 1024


def download_blocklist(source: BlocklistSource, dest: Path | None = None) -> Path:
    """Stream-download the remote list to a temp file and return its path."""
    BLOCKLIST_TMP_DIR.mkdir(parents=True, exist_ok=True)
    path = dest or (BLOCKLIST_TMP_DIR / f"{source.category}.txt")
    logger.info(f"Downloading blocklist category={source.category} url={source.url}")
    request = Request(
        source.url,
        headers={
            "User-Agent": "capy-privacy/1.0 (blocklist-update)",
            "Accept": "text/plain,*/*",
        },
        method="GET",
    )
    with urlopen(request, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response, open(
        path, "wb"
    ) as out:
        while True:
            chunk = response.read(DOWNLOAD_CHUNK_SIZE)
            if not chunk:
                break
            out.write(chunk)
    return path


def iter_domains_from_file(
    path: Path, source: BlocklistSource
) -> Iterator[str]:
    """Yield normalized domains from a downloaded blocklist file."""
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            domain = parse_blocklist_line(line, source.format)
            if domain is not None:
                yield domain


def iter_domains(source: BlocklistSource) -> Iterator[str]:
    """Download a blocklist and yield extracted domain names."""
    path = download_blocklist(source)
    yield from iter_domains_from_file(path, source)
