import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Path
from peewee import SqliteDatabase

from api.blocklists import load_category_domains, supported_blocklist_categories
from api.db import get_database_fastapi, populate_database
from api.models.category import CategoryDB
from api.models.domain import DomainDB
from api.models.statistic import StatisticDB
from api.security import check_authorization

logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/setup",
    tags=["setup"],
    responses={404: {"description": "Not found"}},
)


@router.get("/")
async def setup():
    """
    Setup the database with the default data
    """
    populate_database()
    return {"status": "ok", "message": "setup is up"}


@router.get("/update/{category}")
async def update_category(
    category: Annotated[str, Path(title="Category name")],
):
    """
    Update blocklist domains for a category.
    """
    if category not in supported_blocklist_categories():
        return {"status": "error", "message": "category not found"}

    try:
        success, total_inserted, total_attempted = await load_category_domains(category)
    except Exception:
        logger.exception(f"Failed to load blocklist category={category}")
        return {
            "status": "error",
            "message": f"Failed to load {category} domains",
            "inserted": 0,
            "attempted": 0,
        }

    skipped = max(0, total_attempted - total_inserted)
    if success:
        return {
            "status": "ok",
            "message": (
                f"Inserted {total_inserted} new domains "
                f"({skipped} already present, {total_attempted} from list)"
            ),
            "inserted": total_inserted,
            "skipped": skipped,
            "attempted": total_attempted,
        }
    return {
        "status": "error",
        "message": f"Failed to load {category} domains",
        "inserted": total_inserted,
        "skipped": skipped,
        "attempted": total_attempted,
    }


@router.delete("/clear/{category}")
async def clear_category(
    category: Annotated[str, Path(title="Category name")],
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
):
    """
    Delete all domains (and related statistics) for a category.
    """
    cat = CategoryDB.get_or_none(CategoryDB.name == category)
    if not cat:
        return {"status": "error", "message": "category not found"}

    try:
        with database.atomic():
            domain_ids = DomainDB.select(DomainDB.id).where(DomainDB.category == cat.id)
            stats_deleted = (
                StatisticDB.delete()
                .where(StatisticDB.domain.in_(domain_ids))
                .execute()
            )
            deleted = (
                DomainDB.delete().where(DomainDB.category == cat.id).execute()
            )
    except Exception:
        logger.exception(f"Failed to clear category={category}")
        return {
            "status": "error",
            "message": f"Failed to clear {category} domains",
            "deleted": 0,
        }

    return {
        "status": "ok",
        "message": f"Deleted {deleted} domains from {category}",
        "deleted": deleted,
        "statistics_deleted": stats_deleted,
    }

