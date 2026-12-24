from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from peewee import SqliteDatabase

from api.db import get_database_fastapi
from api.dnsdist import (
    try_add_allowed_ip,
    try_remove_allowed_ip,
    try_sync_acl_from_database,
)
from api.models.allowed_ip import AllowedIP, AllowedIPDB
from api.models.api import ApiResponse
from api.db.query import build_list_query
from api.security import check_authorization

router = APIRouter()


@router.get("/allowed_ip/")
async def list_allowed_ips(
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
    """List allowed IPs/CIDRs with optional filtering, pagination, and ordering."""
    data, total = build_list_query(
        AllowedIPDB,
        page_number,
        items_per_page,
        order_by,
        filter_field,
        filter_value,
        filter_operator,
    )
    return ApiResponse(success=True, message=str(total), data=data)


@router.post("/allowed_ip/")
async def create_allowed_ip(
    allowed_ip: AllowedIP,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Allow an IP address or CIDR network to use the DNS resolver (default-deny allowlist)."""
    existing = AllowedIPDB.get_or_none(AllowedIPDB.ip == allowed_ip.ip)
    if existing:
        if not try_add_allowed_ip(existing.ip):
            try_sync_acl_from_database()
        return ApiResponse(
            success=True,
            message="Entry already allowed",
            data=existing.to_pydantic(),
        )
    new_obj = AllowedIPDB.from_pydantic(allowed_ip)
    new_obj.save(force_insert=True)
    if not try_add_allowed_ip(new_obj.ip):
        try_sync_acl_from_database()
    return ApiResponse(
        success=True, message="Allowed successfully", data=new_obj.to_pydantic()
    )


@router.delete("/allowed_ip/")
async def delete_allowed_ip(
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
    id: Annotated[int | None, Query(title="Allowed IP ID to delete")] = None,
    ip: Annotated[
        str | None,
        Query(title="Allowed IP address or CIDR to delete"),
    ] = None,
) -> ApiResponse:
    """Remove an IP or CIDR from the DNS allowlist by id or address."""
    if id is not None:
        existing = AllowedIPDB.get_or_none(AllowedIPDB.id == id)
    elif ip is not None:
        existing = AllowedIPDB.get_or_none(AllowedIPDB.ip == ip.strip())
    else:
        raise HTTPException(status_code=400, detail="Allowed IP id or ip is required")
    if not existing:
        raise HTTPException(status_code=404, detail="Allowed IP not found")
    deleted_data = existing.to_pydantic()
    existing.delete_instance()
    if not try_remove_allowed_ip(deleted_data.ip):
        try_sync_acl_from_database()
    return ApiResponse(
        success=True, message="Removed from allowlist", data=deleted_data
    )
