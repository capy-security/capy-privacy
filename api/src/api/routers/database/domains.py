from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from peewee import SqliteDatabase

from api.db import get_database_fastapi
from api.models.api import ApiResponse
from api.models.category import CategoryDB
from api.models.domain import Domain, DomainDB
from api.db.query import build_list_query
from api.security import check_authorization

router = APIRouter()


@router.get("/domain/")
async def list_domains(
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
    """List domains with optional filtering, pagination, and ordering."""
    data, total = build_list_query(
        DomainDB,
        page_number,
        items_per_page,
        order_by,
        filter_field,
        filter_value,
        filter_operator,
    )
    return ApiResponse(success=True, message=str(total), data=data)


@router.post("/domain/")
async def create_domain(
    domain: Domain,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Create a new domain. Validates that the referenced category exists."""
    if not CategoryDB.get_or_none(CategoryDB.id == domain.category_id):
        raise HTTPException(
            status_code=400, detail=f"Category with id={domain.category_id} not found"
        )
    new_obj = DomainDB.from_pydantic(domain)
    new_obj.save(force_insert=True)
    return ApiResponse(
        success=True, message="Created successfully", data=new_obj.to_pydantic()
    )


@router.put("/domain/")
async def update_domain(
    domain: Domain,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Update an existing domain by id."""
    if not domain.id:
        raise HTTPException(status_code=400, detail="Domain ID is required for update")
    if not DomainDB.get_or_none(DomainDB.id == domain.id):
        raise HTTPException(
            status_code=404, detail=f"Domain with id={domain.id} not found"
        )
    if not CategoryDB.get_or_none(CategoryDB.id == domain.category_id):
        raise HTTPException(
            status_code=400, detail=f"Category with id={domain.category_id} not found"
        )
    obj = DomainDB.from_pydantic(domain)
    obj.save()
    return ApiResponse(
        success=True, message="Updated successfully", data=obj.to_pydantic()
    )


@router.delete("/domain/")
async def delete_domain(
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
    id: Annotated[int | None, Query(title="Domain ID to delete")] = None,
) -> ApiResponse:
    """Delete a domain by id."""
    if id is None:
        raise HTTPException(status_code=400, detail="Domain ID is required")
    existing = DomainDB.get_or_none(DomainDB.id == id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Domain with id={id} not found")
    deleted_data = existing.to_pydantic()
    existing.delete_instance()
    return ApiResponse(success=True, message="Deleted successfully", data=deleted_data)
