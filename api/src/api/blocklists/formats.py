"""Blocklist line formats and domain extraction."""

from enum import Enum

SKIP_HOSTS = frozenset({"localhost", "local", "broadcasthost"})


class BlocklistFormat(str, Enum):
    """How domain lines are encoded in the remote file."""

    PLAIN = "plain"  # one domain per line
    HOSTS = "hosts"  # "0.0.0.0 domain" / "127.0.0.1 domain"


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
    if not domain or domain in SKIP_HOSTS:
        return None
    if "/" in domain:
        return None
    return domain
