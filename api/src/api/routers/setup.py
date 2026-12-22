import logging
from typing import Annotated

from fastapi import APIRouter, Path

from api.database import populate_database
from api.load import load_category_domains, supported_blocklist_categories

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

