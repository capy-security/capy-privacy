"""dnsdist console connection settings from api_conf."""

from __future__ import annotations

import logging

from api.configuration import api_conf

logger = logging.getLogger(__name__)


def console_host() -> str:
    return api_conf.core_host or "host.docker.internal"


def console_port() -> int:
    try:
        return int(api_conf.dnsdist_console_port)
    except (TypeError, ValueError):
        logger.warning(
            f"Invalid dnsdist_console_port={api_conf.dnsdist_console_port!r}, using 5199"
        )
        return 5199


def console_key() -> str | None:
    key = (api_conf.dnsdist_console_key or "").strip()
    return key or None
