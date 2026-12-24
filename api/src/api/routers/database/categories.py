from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from peewee import SqliteDatabase

from api.db import get_database_fastapi
from api.db.query import build_list_query
from api.models.api import ApiResponse
from api.models.blocklist_source import BlocklistSourceDB
from api.models.category import Category, CategoryDB
from api.models.group import AssociationCategories
from api.security import check_authorization

router = APIRouter()


@router.get("/category/")
async def list_categories(
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
    page_number: Annotated[int, Query(ge=0)] = 1,
    items_per_page: Annotated[int, Query(ge=1, le=1000)] = 100,
    order_by: Annotated[str | None, Query(pattern="^-?[a-zA-Z0-9_]+$")] = None,
    filter_field: Annotated[str | None, Query(pattern="^[a-zA-Z0-9_]+$")] = None,
    filter_value: Annotated[str | None, Query()] = None,
    filter_operator: Annotated[
        str, Query(pattern="^(eq|ne|gt|lt|gte|lte|like|in)$")
    ] = "eq",
) -> ApiResponse:
    """List categories with optional filtering, pagination, and ordering."""
    data, total = build_list_query(
        CategoryDB,
        page_number,
        items_per_page,
        order_by,
        filter_field,
        filter_value,
        filter_operator,
    )
    return ApiResponse(success=True, message=str(total), data=data)


@router.post("/category/")
async def create_category(
    category: Category,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Create a new category."""
    new_obj = CategoryDB.from_pydantic(category)
    new_obj.save(force_insert=True)
    return ApiResponse(
        success=True, message="Created successfully", data=new_obj.to_pydantic()
    )


@router.put("/category/")
async def update_category(
    category: Category,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Update an existing category by id."""
    if not category.id:
        raise HTTPException(
            status_code=400, detail="Category ID is required for update"
        )
    if not CategoryDB.get_or_none(CategoryDB.id == category.id):
        raise HTTPException(
            status_code=404, detail=f"Category with id={category.id} not found"
        )
    obj = CategoryDB.from_pydantic(category)
    obj.save()
    return ApiResponse(
        success=True, message="Updated successfully", data=obj.to_pydantic()
    )


@router.delete("/category/")
async def delete_category(
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
    id: Annotated[int | None, Query(title="Category ID to delete")] = None,
) -> ApiResponse:
    """Delete a category by id."""
    if id is None:
        raise HTTPException(status_code=400, detail="Category ID is required")
    existing = CategoryDB.get_or_none(CategoryDB.id == id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Category with id={id} not found")
    deleted_data = existing.to_pydantic()
    AssociationCategories.delete().where(
        AssociationCategories.category == existing
    ).execute()
    BlocklistSourceDB.delete().where(
        BlocklistSourceDB.category == existing
    ).execute()
    existing.delete_instance()
    return ApiResponse(success=True, message="Deleted successfully", data=deleted_data)
