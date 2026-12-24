from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from peewee import SqliteDatabase

from api.db import get_database_fastapi
from api.models.api import ApiResponse
from api.models.domain import DomainDB
from api.models.statistic import Statistic, StatisticDB
from api.db.query import build_list_query
from api.security import check_authorization

router = APIRouter()


@router.get("/statistic/")
async def list_statistics(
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
    """List statistics with optional filtering, pagination, and ordering."""
    data, total = build_list_query(
        StatisticDB,
        page_number,
        items_per_page,
        order_by,
        filter_field,
        filter_value,
        filter_operator,
    )
    return ApiResponse(success=True, message=str(total), data=data)


@router.post("/statistic/")
async def create_statistic(
    statistic: Statistic,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Create a new statistic entry. Validates that the referenced domain exists."""
    if not DomainDB.get_or_none(DomainDB.id == statistic.domain_id):
        raise HTTPException(
            status_code=400, detail=f"Domain with id={statistic.domain_id} not found"
        )
    new_obj = StatisticDB.from_pydantic(statistic)
    new_obj.save(force_insert=True)
    return ApiResponse(
        success=True, message="Created successfully", data=new_obj.to_pydantic()
    )


@router.put("/statistic/")
async def update_statistic(
    statistic: Statistic,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Update an existing statistic by id."""
    if not statistic.id:
        raise HTTPException(
            status_code=400, detail="Statistic ID is required for update"
        )
    if not StatisticDB.get_or_none(StatisticDB.id == statistic.id):
        raise HTTPException(
            status_code=404, detail=f"Statistic with id={statistic.id} not found"
        )
    if not DomainDB.get_or_none(DomainDB.id == statistic.domain_id):
        raise HTTPException(
            status_code=400, detail=f"Domain with id={statistic.domain_id} not found"
        )
    obj = StatisticDB.from_pydantic(statistic)
    obj.save()
    return ApiResponse(
        success=True, message="Updated successfully", data=obj.to_pydantic()
    )


@router.delete("/statistic/")
async def delete_statistic(
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
    id: Annotated[int | None, Query(title="Statistic ID to delete")] = None,
) -> ApiResponse:
    """Delete a statistic by id."""
    if id is None:
        raise HTTPException(status_code=400, detail="Statistic ID is required")
    existing = StatisticDB.get_or_none(StatisticDB.id == id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Statistic with id={id} not found")
    deleted_data = existing.to_pydantic()
    existing.delete_instance()
    return ApiResponse(success=True, message="Deleted successfully", data=deleted_data)
