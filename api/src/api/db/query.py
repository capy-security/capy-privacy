"""Shared filtering, pagination, and ordering for database list endpoints."""

from fastapi import HTTPException, Query
from peewee import BooleanField, IntegerField, Model


def convert_filter_value(field, value: str):
    """Convert a string filter value to the appropriate type based on the field type."""
    if isinstance(field, BooleanField):
        value_lower = value.lower().strip()
        if value_lower in ("1", "true", "yes", "on"):
            return True
        elif value_lower in ("0", "false", "no", "off"):
            return False
        try:
            return bool(int(value))
        except (ValueError, TypeError):
            raise ValueError(f"Cannot convert '{value}' to boolean")
    elif isinstance(field, IntegerField):
        try:
            return int(value)
        except (ValueError, TypeError):
            raise ValueError(f"Cannot convert '{value}' to integer")
    return value


def build_list_query(
    model_class: type[Model],
    page_number: int,
    items_per_page: int,
    order_by: str | None,
    filter_field: str | None,
    filter_value: str | None,
    filter_operator: str,
) -> tuple[list, int]:
    """
    Build a filtered, ordered, paginated query for any Peewee model.
    Returns (list of pydantic objects, total count).
    """
    base_query = model_class.select()

    if filter_field and filter_value:
        if not hasattr(model_class, filter_field):
            raise HTTPException(
                status_code=400,
                detail=f"Field '{filter_field}' does not exist in table '{model_class._meta.table_name}'",
            )
        field = getattr(model_class, filter_field)
        try:
            converted = convert_filter_value(field, filter_value)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

        ops = {
            "eq": lambda: field == converted,
            "ne": lambda: field != converted,
            "gt": lambda: field > converted,
            "lt": lambda: field < converted,
            "gte": lambda: field >= converted,
            "lte": lambda: field <= converted,
            "like": lambda: field.contains(converted),
        }
        if filter_operator == "in":
            values = []
            for v in filter_value.split(","):
                try:
                    values.append(convert_filter_value(field, v.strip()))
                except ValueError as e:
                    raise HTTPException(status_code=400, detail=str(e))
            base_query = base_query.where(field.in_(values))
        elif filter_operator in ops:
            base_query = base_query.where(ops[filter_operator]())
        else:
            raise HTTPException(
                status_code=400, detail=f"Invalid filter operator: {filter_operator}"
            )

    total = base_query.count()

    if page_number == 0:
        page_number = max(1, (total - 1) // items_per_page + 1)

    if order_by:
        desc_order = order_by.startswith("-")
        order_field = order_by.lstrip("-")
        if not hasattr(model_class, order_field):
            raise HTTPException(
                status_code=400,
                detail=f"Order field '{order_field}' does not exist",
            )
        attr = getattr(model_class, order_field)
        base_query = base_query.order_by(attr.desc() if desc_order else attr)
    else:
        base_query = base_query.order_by(model_class.id)

    base_query = base_query.paginate(page_number, items_per_page)
    data = [obj.to_pydantic() for obj in base_query]
    return data, total


LIST_PARAMS = {
    "page_number": (int, Query(title="Page number (0 = last page)", ge=0, default=1)),
    "items_per_page": (int, Query(title="Items per page", ge=1, le=1000, default=100)),
    "order_by": (
        str | None,
        Query(
            title="Order by field (prefix with - for desc)",
            pattern="^-?[a-zA-Z0-9_]+$",
            default=None,
        ),
    ),
    "filter_field": (
        str | None,
        Query(title="Field to filter on", pattern="^[a-zA-Z0-9_]+$", default=None),
    ),
    "filter_value": (str | None, Query(title="Value to filter by", default=None)),
    "filter_operator": (
        str,
        Query(
            title="Filter operator",
            pattern="^(eq|ne|gt|lt|gte|lte|like|in)$",
            default="eq",
        ),
    ),
}
