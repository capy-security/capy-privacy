from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from peewee import SqliteDatabase

from api.db import get_database_fastapi
from api.models.api import ApiResponse
from api.models.category import CategoryDB
from api.models.metric import Metric, MetricDB
from api.db.query import build_list_query
from api.security import check_authorization

router = APIRouter()


@router.get("/metric/")
async def list_metrics(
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
    """List metrics with optional filtering, pagination, and ordering."""
    data, total = build_list_query(
        MetricDB,
        page_number,
        items_per_page,
        order_by,
        filter_field,
        filter_value,
        filter_operator,
    )
    return ApiResponse(success=True, message=str(total), data=data)


@router.post("/metric/")
async def create_metric(
    metric: Metric,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Create a new metric entry."""
    if metric.category_id and not CategoryDB.get_or_none(
        CategoryDB.id == metric.category_id
    ):
        raise HTTPException(
            status_code=400, detail=f"Category with id={metric.category_id} not found"
        )
    new_obj = MetricDB.from_pydantic(metric)
    new_obj.save(force_insert=True)
    return ApiResponse(
        success=True, message="Created successfully", data=new_obj.to_pydantic()
    )


@router.put("/metric/")
async def update_metric(
    metric: Metric,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Update an existing metric by id."""
    if not metric.id:
        raise HTTPException(status_code=400, detail="Metric ID is required for update")
    if not MetricDB.get_or_none(MetricDB.id == metric.id):
        raise HTTPException(
            status_code=404, detail=f"Metric with id={metric.id} not found"
        )
    if metric.category_id and not CategoryDB.get_or_none(
        CategoryDB.id == metric.category_id
    ):
        raise HTTPException(
            status_code=400, detail=f"Category with id={metric.category_id} not found"
        )
    obj = MetricDB.from_pydantic(metric)
    obj.save()
    return ApiResponse(
        success=True, message="Updated successfully", data=obj.to_pydantic()
    )


@router.delete("/metric/")
async def delete_metric(
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
    id: Annotated[int | None, Query(title="Metric ID to delete")] = None,
) -> ApiResponse:
    """Delete a metric by id."""
    if id is None:
        raise HTTPException(status_code=400, detail="Metric ID is required")
    existing = MetricDB.get_or_none(MetricDB.id == id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Metric with id={id} not found")
    deleted_data = existing.to_pydantic()
    existing.delete_instance()
    return ApiResponse(success=True, message="Deleted successfully", data=deleted_data)
