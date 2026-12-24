"""Sample-only validation of remote blocklist URL + format."""

from __future__ import annotations

import logging
import socket
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from api.blocklists.formats import BlocklistFormat, parse_blocklist_line
from api.models.blocklist_source import BlocklistSourceValidateResult

logger = logging.getLogger(__name__)

SAMPLE_MAX_BYTES = 128 * 1024
SAMPLE_MAX_LINES = 200
MIN_DOMAINS_PREFERRED = 5
FETCH_TIMEOUT_SECONDS = 15


def fetch_blocklist_sample(url: str) -> tuple[str, int]:
    """
    Download only a prefix of the remote list.

    Prefers HTTP Range; otherwise streams and aborts after SAMPLE_MAX_BYTES.
    Returns (text_sample, bytes_read).
    """
    headers = {
        "User-Agent": "capy-privacy/1.0 (blocklist-validate)",
        "Range": f"bytes=0-{SAMPLE_MAX_BYTES - 1}",
        "Accept": "text/plain,*/*",
    }
    request = Request(url, headers=headers, method="GET")
    try:
        with urlopen(request, timeout=FETCH_TIMEOUT_SECONDS) as response:
            # Honor Content-Range / partial body; always cap read size.
            chunk = response.read(SAMPLE_MAX_BYTES)
    except HTTPError as e:
        # Some servers reject Range with 416/405 — retry without Range.
        if e.code in (405, 416, 501):
            request = Request(
                url,
                headers={
                    "User-Agent": "capy-privacy/1.0 (blocklist-validate)",
                    "Accept": "text/plain,*/*",
                },
                method="GET",
            )
            with urlopen(request, timeout=FETCH_TIMEOUT_SECONDS) as response:
                chunk = response.read(SAMPLE_MAX_BYTES)
        else:
            raise

    text = chunk.decode("utf-8", errors="ignore")
    return text, len(chunk)


def validate_blocklist_url(
    url: str, fmt: BlocklistFormat
) -> BlocklistSourceValidateResult:
    """
    Fetch a sample and ensure the chosen format yields parseable domains.
    """
    cleaned = (url or "").strip()
    if not cleaned.startswith(("http://", "https://")):
        return BlocklistSourceValidateResult(
            ok=False,
            message="URL must start with http:// or https://",
        )

    try:
        sample, bytes_read = fetch_blocklist_sample(cleaned)
    except HTTPError as e:
        logger.warning(f"Blocklist validate HTTP error url={cleaned} code={e.code}")
        return BlocklistSourceValidateResult(
            ok=False,
            message=f"HTTP error {e.code} fetching URL",
        )
    except (URLError, TimeoutError, socket.timeout, OSError) as e:
        logger.warning(f"Blocklist validate fetch failed url={cleaned}: {e}")
        return BlocklistSourceValidateResult(
            ok=False,
            message=f"Failed to fetch URL: {e}",
        )

    if not sample.strip():
        return BlocklistSourceValidateResult(
            ok=False,
            message="Downloaded sample is empty",
            bytes_read=bytes_read,
        )

    domains = 0
    non_empty_lines = 0
    for line in sample.splitlines():
        if non_empty_lines >= SAMPLE_MAX_LINES:
            break
        if not line.strip():
            continue
        non_empty_lines += 1
        if parse_blocklist_line(line, fmt) is not None:
            domains += 1

    min_required = (
        MIN_DOMAINS_PREFERRED if non_empty_lines >= MIN_DOMAINS_PREFERRED else 1
    )
    if domains < min_required:
        return BlocklistSourceValidateResult(
            ok=False,
            message=(
                f"Format '{fmt.value}' only yielded {domains} domain(s) "
                f"in the sample (need ≥{min_required}). "
                "Try the other format or check the URL."
            ),
            sample_domains=domains,
            bytes_read=bytes_read,
        )

    return BlocklistSourceValidateResult(
        ok=True,
        message=f"OK: found {domains} domain(s) in sample ({bytes_read} bytes)",
        sample_domains=domains,
        bytes_read=bytes_read,
    )
