"""Per-category remote blocklist source (URL + format)."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Literal

from peewee import (
    AutoField,
    CharField,
    DateTimeField,
    ForeignKeyField,
    Model,
)
from pydantic import BaseModel, ConfigDict, Field, field_validator

from api.models.category import CategoryDB

LOGGER = logging.getLogger(__name__)

BlocklistFormatName = Literal["plain", "hosts"]


class BlocklistSource(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "category_id": 1,
                "url": "https://v.firebog.net/hosts/AdguardDNS.txt",
                "format": "plain",
            },
        }
    )
    id: int | None = Field(default=None, title="Source ID")
    category_id: int = Field(title="Category ID")
    url: str = Field(min_length=1, max_length=2048, title="Blocklist URL")
    format: BlocklistFormatName = Field(title="Blocklist line format")
    updated_at: datetime | None = Field(default=None, title="Last updated")

    @field_validator("url")
    @classmethod
    def url_must_be_http(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return cleaned


class BlocklistSourceListItem(BaseModel):
    """Category row joined with optional source for the Configuration UI."""

    category_id: int
    category_name: str
    category_description: str = ""
    url: str | None = None
    format: BlocklistFormatName | None = None
    has_builtin_default: bool = False
    updated_at: datetime | None = None


class BlocklistSourceValidateRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)
    format: BlocklistFormatName

    @field_validator("url")
    @classmethod
    def url_must_be_http(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return cleaned


class BlocklistSourceValidateResult(BaseModel):
    ok: bool
    message: str
    sample_domains: int = 0
    bytes_read: int = 0


class BlocklistSourceDB(Model):
    id = AutoField(primary_key=True)
    category = ForeignKeyField(CategoryDB, unique=True, index=True)
    url = CharField(max_length=2048)
    format = CharField(max_length=16)
    updated_at = DateTimeField(null=True)

    class Meta:
        table_name = "blocklist_source"

    def __repr__(self) -> str:
        return (
            f"<BlocklistSourceDB id={self.id} category_id={self.category_id} "
            f"format={self.format}>"
        )

    @classmethod
    def from_pydantic(cls, source: BlocklistSource) -> BlocklistSourceDB:
        return cls(
            id=source.id,
            category=source.category_id,
            url=source.url,
            format=source.format,
            updated_at=source.updated_at or datetime.now(timezone.utc),
        )

    def to_pydantic(self) -> BlocklistSource:
        fmt: BlocklistFormatName = "hosts" if self.format == "hosts" else "plain"
        return BlocklistSource(
            id=self.id,
            category_id=self.category_id,
            url=self.url,
            format=fmt,
            updated_at=self.updated_at,
        )
