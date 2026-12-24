"""CRUD for per-category remote blocklist sources."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from peewee import SqliteDatabase

from api.blocklists.defaults import get_builtin_default
from api.blocklists.formats import BlocklistFormat
from api.blocklists.validate import validate_blocklist_url
from api.db import get_database_fastapi
from api.models.api import ApiResponse
from api.models.blocklist_source import (
    BlocklistSource,
    BlocklistSourceDB,
    BlocklistSourceListItem,
    BlocklistSourceValidateRequest,
    BlocklistSourceValidateResult,
)
from api.models.category import CategoryDB
from api.security import check_authorization


def _as_format(value: str | None) -> BlocklistFormat | None:
    if value is None:
        return None
    return BlocklistFormat(value)

router = APIRouter()


@router.get("/blocklist-source/")
async def list_blocklist_sources(
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """List all categories with their optional blocklist source config."""
    sources_by_cat = {
        row.category_id: row for row in BlocklistSourceDB.select()
    }
    items: list[BlocklistSourceListItem] = []
    for cat in CategoryDB.select().order_by(CategoryDB.name):
        if cat.id is None or not cat.name:
            continue
        src = sources_by_cat.get(cat.id)
        builtin = get_builtin_default(cat.name)
        fmt = _as_format(src.format) if src else None
        items.append(
            BlocklistSourceListItem(
                category_id=cat.id,
                category_name=cat.name,
                category_description=cat.description or "",
                url=src.url if src else None,
                format=fmt.value if fmt else None,
                has_builtin_default=builtin is not None,
                updated_at=src.updated_at if src else None,
            )
        )
    return ApiResponse(success=True, message=str(len(items)), data=items)


@router.post("/blocklist-source/validate")
async def validate_blocklist_source(
    body: BlocklistSourceValidateRequest,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Dry-run: fetch a sample and check the chosen format yields domains."""
    result: BlocklistSourceValidateResult = validate_blocklist_url(
        body.url, BlocklistFormat(body.format)
    )
    return ApiResponse(
        success=result.ok,
        message=result.message,
        data=result,
    )


@router.put("/blocklist-source/")
async def upsert_blocklist_source(
    source: BlocklistSource,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Validate then upsert URL+format for a category."""
    cat = CategoryDB.get_or_none(CategoryDB.id == source.category_id)
    if not cat:
        raise HTTPException(
            status_code=404,
            detail=f"Category with id={source.category_id} not found",
        )

    result = validate_blocklist_url(source.url, BlocklistFormat(source.format))
    if not result.ok:
        raise HTTPException(status_code=400, detail=result.message)

    now = datetime.now(timezone.utc)
    existing = BlocklistSourceDB.get_or_none(
        BlocklistSourceDB.category == source.category_id
    )
    if existing:
        existing.url = source.url.strip()
        existing.format = source.format
        existing.updated_at = now
        existing.save()
        saved = existing
    else:
        saved = BlocklistSourceDB.create(
            category=cat,
            url=source.url.strip(),
            format=source.format,
            updated_at=now,
        )

    return ApiResponse(
        success=True,
        message=result.message,
        data=saved.to_pydantic(),
    )


@router.delete("/blocklist-source/")
async def delete_blocklist_source(
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
    category_id: Annotated[
        int | None, Query(title="Category ID whose source to remove")
    ] = None,
) -> ApiResponse:
    """Remove the remote source for a category (refresh disabled until set again)."""
    if category_id is None:
        raise HTTPException(status_code=400, detail="category_id is required")
    existing = BlocklistSourceDB.get_or_none(
        BlocklistSourceDB.category == category_id
    )
    if not existing:
        raise HTTPException(
            status_code=404,
            detail=f"No blocklist source for category_id={category_id}",
        )
    deleted = existing.to_pydantic()
    existing.delete_instance()
    return ApiResponse(success=True, message="Deleted successfully", data=deleted)


@router.post("/blocklist-source/reset/{category_id}")
async def reset_blocklist_source(
    category_id: Annotated[int, Path(title="Category ID")],
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Restore the built-in default URL+format for a known category name."""
    cat = CategoryDB.get_or_none(CategoryDB.id == category_id)
    if not cat or not cat.name:
        raise HTTPException(
            status_code=404, detail=f"Category with id={category_id} not found"
        )
    default = get_builtin_default(cat.name)
    if default is None:
        raise HTTPException(
            status_code=400,
            detail=f"No built-in default for category '{cat.name}'",
        )

    result = validate_blocklist_url(default.url, default.format)
    if not result.ok:
        # Still allow reset to catalog URL even if remote is temporarily down,
        # but surface a soft warning in the message.
        message = (
            f"Restored default URL (validation warning: {result.message})"
        )
    else:
        message = result.message

    now = datetime.now(timezone.utc)
    existing = BlocklistSourceDB.get_or_none(
        BlocklistSourceDB.category == category_id
    )
    if existing:
        existing.url = default.url
        existing.format = default.format.value
        existing.updated_at = now
        existing.save()
        saved = existing
    else:
        saved = BlocklistSourceDB.create(
            category=cat,
            url=default.url,
            format=default.format.value,
            updated_at=now,
        )

    return ApiResponse(success=True, message=message, data=saved.to_pydantic())
