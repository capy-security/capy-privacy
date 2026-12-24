from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from peewee import SqliteDatabase

from api.db import get_database_fastapi
from api.models.api import ApiResponse
from api.models.user import User, UserDB
from api.db.query import build_list_query
from api.security import check_authorization

router = APIRouter()


@router.get("/user/")
async def list_users(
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
    """List users with optional filtering, pagination, and ordering. Passwords are masked."""
    data, total = build_list_query(
        UserDB,
        page_number,
        items_per_page,
        order_by,
        filter_field,
        filter_value,
        filter_operator,
    )
    return ApiResponse(success=True, message=str(total), data=data)


@router.post("/user/")
async def create_user(
    user: User,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Create a new user. Plain-text passwords are automatically hashed by the User model."""
    if not user.password or user.password == "********":
        raise HTTPException(
            status_code=400, detail="A valid password is required to create a user"
        )
    new_obj = UserDB.from_pydantic(user)
    new_obj.save(force_insert=True)
    return ApiResponse(
        success=True, message="Created successfully", data=new_obj.to_pydantic()
    )


@router.put("/user/")
async def update_user(
    user: User,
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
) -> ApiResponse:
    """Update an existing user by id. Password is re-hashed if changed."""
    if not user.id:
        raise HTTPException(status_code=400, detail="User ID is required for update")
    existing = UserDB.get_or_none(UserDB.id == user.id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"User with id={user.id} not found")

    if not user.password or user.password == "********":
        user.password = existing.password

    obj = UserDB.from_pydantic(user)
    obj.save()
    return ApiResponse(
        success=True, message="Updated successfully", data=obj.to_pydantic()
    )


@router.delete("/user/")
async def delete_user(
    database: Annotated[SqliteDatabase, Depends(get_database_fastapi)],
    authorization: Annotated[str, Depends(check_authorization)],
    id: Annotated[int | None, Query(title="User ID to delete")] = None,
) -> ApiResponse:
    """Delete a user by id."""
    if id is None:
        raise HTTPException(status_code=400, detail="User ID is required")
    existing = UserDB.get_or_none(UserDB.id == id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"User with id={id} not found")
    deleted_data = existing.to_pydantic()
    existing.delete_instance()
    return ApiResponse(success=True, message="Deleted successfully", data=deleted_data)
