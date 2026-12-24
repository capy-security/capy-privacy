import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from peewee import SqliteDatabase

from api.db import get_database_fastapi
from api.models.api import ApiResponse
from api.models.category import CategoryDB
from api.models.client import ClientDB
from api.models.group import AssociationCategories, AssociationClients, Group, GroupDB
from api.db.query import build_list_query
from api.security import check_authorization

logger = logging.getLogger(__name__)

router = APIRouter()


def _enforce_client_exclusivity(prefer_group: GroupDB | None = None) -> None:
    """Ensure each client belongs to at most one group.

    If ``prefer_group`` is set and owns the client, that association is kept;
    otherwise the lowest group id wins (heals legacy multi-assign rows).
    """
    by_client: dict[int, list[AssociationClients]] = {}
    for row in AssociationClients.select():
        by_client.setdefault(row.client_id, []).append(row)

    for client_id, assocs in by_client.items():
        if len(assocs) <= 1:
            continue
        keep = None
        if prefer_group is not None:
            keep = next((a for a in assocs if a.group_id == prefer_group.id), None)
        if keep is None:
            keep = min(assocs, key=lambda a: a.group_id)
        for extra in assocs:
            if extra.group_id == keep.group_id:
                continue
            AssociationClients.delete().where(
                (AssociationClients.group == extra.group_id)
                & (AssociationClients.client == client_id)
            ).execute()
            logger.info(
                f"Moved client id={client_id} off group id={extra.group_id} "
                f"(exclusive to group id={keep.group_id})"
            )


def _sync_group_associations(
    group_obj: GroupDB, category_ids: list[int], client_ids: list[int]
):
    """Replace existing M2M associations for a group with the provided ids.

    Categories may belong to many groups. Clients are exclusive: assigning a
    client to this group removes it from every other group.
    """
    AssociationCategories.delete().where(
        AssociationCategories.group == group_obj
    ).execute()
    for cat_id in category_ids:
        cat = CategoryDB.get_or_none(CategoryDB.id == cat_id)
        if cat:
            AssociationCategories.create(group=group_obj, category=cat)
        else:
            logger.warning(f"Category with id {cat_id} not found, skipping")

    AssociationClients.delete().where(AssociationClients.group == group_obj).execute()
    for cli_id in client_ids:
        cli = ClientDB.get_or_none(ClientDB.id == cli_id)
        if not cli:
            logger.warning(f"Client with id {cli_id} not found, skipping")
            continue
        # One policy per device: drop any prior ownership before linking here.
        AssociationClients.delete().where(
            (AssociationClients.client == cli) & (AssociationClients.group != group_obj)
        ).execute()
        AssociationClients.create(group=group_obj, client=cli)

    _enforce_client_exclusivity(prefer_group=group_obj)


@router.get("/group/")
async def list_groups(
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
    """List groups with optional filtering, pagination, and ordering."""
    data, total = build_list_query(
        GroupDB,
        page_number,
        items_per_page,
        order_by,
        filter_field,
        filter_value,
        filter_operator,
    )
    return ApiResponse(success=True, message=str(total), data=data)


@router.post("/group/")
async def create_group(
    group: Group,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Create a new group with category and client associations."""
    new_obj = GroupDB.create(name=group.name)
    _sync_group_associations(new_obj, group.categories_ids, group.clients_ids)
    return ApiResponse(
        success=True, message="Created successfully", data=new_obj.to_pydantic()
    )


@router.put("/group/")
async def update_group(
    group: Group,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Update an existing group by id, including its associations."""
    if not group.id:
        raise HTTPException(status_code=400, detail="Group ID is required for update")
    existing = GroupDB.get_or_none(GroupDB.id == group.id)
    if not existing:
        raise HTTPException(
            status_code=404, detail=f"Group with id={group.id} not found"
        )

    existing.name = group.name
    existing.save()
    _sync_group_associations(existing, group.categories_ids, group.clients_ids)
    return ApiResponse(
        success=True, message="Updated successfully", data=existing.to_pydantic()
    )


@router.delete("/group/")
async def delete_group(
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
    id: Annotated[int | None, Query(title="Group ID to delete")] = None,
) -> ApiResponse:
    """Delete a group by id, including its associations."""
    if id is None:
        raise HTTPException(status_code=400, detail="Group ID is required")
    existing = GroupDB.get_or_none(GroupDB.id == id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Group with id={id} not found")
    deleted_data = existing.to_pydantic()

    AssociationCategories.delete().where(
        AssociationCategories.group == existing
    ).execute()
    AssociationClients.delete().where(AssociationClients.group == existing).execute()
    existing.delete_instance()
    return ApiResponse(success=True, message="Deleted successfully", data=deleted_data)
