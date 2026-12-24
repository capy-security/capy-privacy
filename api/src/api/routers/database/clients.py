from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from peewee import SqliteDatabase

from api.db import get_database_fastapi
from api.models.api import ApiResponse
from api.models.client import Client, ClientDB
from api.models.group import AssociationClients
from api.db.query import build_list_query
from api.security import check_authorization

router = APIRouter()


@router.get("/client/")
async def list_clients(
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
    """List clients with optional filtering, pagination, and ordering."""
    data, total = build_list_query(
        ClientDB,
        page_number,
        items_per_page,
        order_by,
        filter_field,
        filter_value,
        filter_operator,
    )
    return ApiResponse(success=True, message=str(total), data=data)


@router.post("/client/")
async def create_client(
    client: Client,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Create a new client."""
    new_obj = ClientDB.from_pydantic(client)
    new_obj.save(force_insert=True)
    return ApiResponse(
        success=True, message="Created successfully", data=new_obj.to_pydantic()
    )


@router.put("/client/")
async def update_client(
    client: Client,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Update an existing client by id."""
    if not client.id:
        raise HTTPException(status_code=400, detail="Client ID is required for update")
    if not ClientDB.get_or_none(ClientDB.id == client.id):
        raise HTTPException(
            status_code=404, detail=f"Client with id={client.id} not found"
        )
    obj = ClientDB.from_pydantic(client)
    obj.save()
    return ApiResponse(
        success=True, message="Updated successfully", data=obj.to_pydantic()
    )


@router.delete("/client/")
async def delete_client(
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
    id: Annotated[int | None, Query(title="Client ID to delete")] = None,
) -> ApiResponse:
    """Delete a client by id."""
    if id is None:
        raise HTTPException(status_code=400, detail="Client ID is required")
    existing = ClientDB.get_or_none(ClientDB.id == id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Client with id={id} not found")
    deleted_data = existing.to_pydantic()
    AssociationClients.delete().where(AssociationClients.client == existing).execute()
    existing.delete_instance()
    return ApiResponse(success=True, message="Deleted successfully", data=deleted_data)
