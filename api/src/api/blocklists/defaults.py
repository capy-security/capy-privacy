"""Built-in blocklist URL/format defaults (seed + reset only)."""

from __future__ import annotations

from dataclasses import dataclass

from api.blocklists.formats import BlocklistFormat


@dataclass(frozen=True)
class BlocklistDefault:
    category: str
    description: str
    url: str
    format: BlocklistFormat


# Hard-coded catalog used when seeding and when resetting a source.
BUILTIN_BLOCKLIST_DEFAULTS: dict[str, BlocklistDefault] = {
    "ads": BlocklistDefault(
        category="ads",
        description="Advertisement domains",
        url="https://v.firebog.net/hosts/AdguardDNS.txt",
        format=BlocklistFormat.PLAIN,
    ),
    "adult": BlocklistDefault(
        category="adult",
        description="Adult content",
        url="https://nsfw-small.oisd.nl/domainswild2",
        format=BlocklistFormat.PLAIN,
    ),
    "malware": BlocklistDefault(
        category="malware",
        description="Malware domains",
        url="https://v.firebog.net/hosts/Prigent-Malware.txt",
        format=BlocklistFormat.PLAIN,
    ),
    "phishing": BlocklistDefault(
        category="phishing",
        description="Phishing domains",
        url="https://v.firebog.net/hosts/RPiList-Phishing.txt",
        format=BlocklistFormat.PLAIN,
    ),
    "tracking": BlocklistDefault(
        category="tracking",
        description="Tracking and telemetry domains",
        url="https://v.firebog.net/hosts/Easyprivacy.txt",
        format=BlocklistFormat.PLAIN,
    ),
    "social": BlocklistDefault(
        category="social",
        description="Social network domains",
        url="https://raw.githubusercontent.com/StevenBlack/hosts/master/alternates/social-only/hosts",
        format=BlocklistFormat.HOSTS,
    ),
}


def get_builtin_default(category_name: str) -> BlocklistDefault | None:
    return BUILTIN_BLOCKLIST_DEFAULTS.get(category_name)
