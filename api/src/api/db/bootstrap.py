"""First-run / setup seeding for clients, categories, and groups."""

from __future__ import annotations

import logging
import os

from peewee import OperationalError

from api.db.connection import database, get_database
from api.models.allowed_ip import AllowedIPDB
from api.models.category import CategoryDB
from api.models.client import ClientDB
from api.models.domain import DomainDB
from api.models.group import AssociationCategories, AssociationClients, GroupDB

logger = logging.getLogger(__name__)

# Default categories for populate_database (remote lists wired in blocklists/).
DEFAULT_CATEGORIES: list[tuple[str, str]] = [
    ("ads", "Advertisement domains"),
    ("adult", "Adult content"),
    ("malware", "Malware domains"),
    ("phishing", "Phishing domains"),
    ("tracking", "Tracking and telemetry domains"),
    ("social", "Social network domains"),
]


def populate_database() -> None:
    """
    Populate the database with default data for first-time setup.

    Reads IP_ADDRESS from environment, then:
    - Creates a client with IP_ADDRESS
    - Allows IP_ADDRESS in the DNS allowlist
    - Creates default categories
    - Creates one active test domain
    - Creates group "Admin" linked to all categories and the new client
    """
    ip_address = os.environ.get("IP_ADDRESS", "127.0.0.1")

    if not get_database():
        logger.error("Database not available, cannot populate")
        raise OperationalError("Database not available")

    with database.atomic():
        client, _ = ClientDB.get_or_create(
            ip=ip_address,
            defaults={"name": "Admin client", "description": ""},
        )
        logger.info(f"Client: {client.name} ({client.ip})")

        allowed, created = AllowedIPDB.get_or_create(
            ip=ip_address,
            defaults={"reason": "Bootstrap allowlist entry"},
        )
        if created:
            logger.info(f"Allowed IP: {allowed.ip}")
        else:
            logger.info(f"Allowed IP already present: {allowed.ip}")

        categories = []
        for name, description in DEFAULT_CATEGORIES:
            cat, _ = CategoryDB.get_or_create(
                name=name,
                defaults={"description": description},
            )
            categories.append(cat)
        logger.info(f"Categories: {[c.name for c in categories]}")

        from api.blocklists.defaults import BUILTIN_BLOCKLIST_DEFAULTS
        from api.models.blocklist_source import BlocklistSourceDB

        for cat in categories:
            default = BUILTIN_BLOCKLIST_DEFAULTS.get(cat.name or "")
            if default is None:
                continue
            BlocklistSourceDB.get_or_create(
                category=cat,
                defaults={
                    "url": default.url,
                    "format": default.format.value,
                },
            )
        logger.info("Blocklist sources seeded for built-in categories")

        test_domain_name = "test.capysecurity.com"
        DomainDB.get_or_create(
            name=test_domain_name,
            defaults={
                "category": categories[0],
                "isactive": True,
                "ip": "127.0.0.1",
            },
        )
        logger.info(f"Domain: {test_domain_name} (active)")

        group, _ = GroupDB.get_or_create(
            name="Admin",
            defaults={},
        )
        for cat in categories:
            AssociationCategories.get_or_create(group=group, category=cat)
        AssociationClients.get_or_create(group=group, client=client)
        logger.info(
            f"Group {group.name}: linked to {len(categories)} categories and client {client.ip}"
        )

    from api.dnsdist import try_sync_acl_from_database

    try_sync_acl_from_database()
