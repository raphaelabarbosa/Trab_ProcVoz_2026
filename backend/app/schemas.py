from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class RegisterInput(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=8, max_length=128)
    theme_ids: list[int] = Field(default_factory=list)


class LoginInput(BaseModel):
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=1, max_length=128)


class ProfileUpdateInput(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    theme_ids: list[int] = Field(default_factory=list)


class SkoobImportInput(BaseModel):
    token: str = Field(min_length=20, max_length=2000)


class SkoobPublicImportInput(BaseModel):
    username: str = Field(min_length=2, max_length=100)


class GroupCreateInput(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str = Field(default="", max_length=600)
    visibility: Literal["public", "private"] = "public"
    theme_mode: Literal["free", "fixed", "rotating_match"] = "free"
    fixed_theme_id: int | None = None


class GroupJoinInput(BaseModel):
    invite_code: str | None = Field(default=None, max_length=64)


class GroupMessageInput(BaseModel):
    content: str = Field(min_length=1, max_length=1000)


class CycleSelectInput(BaseModel):
    cycle_key: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}(?:-\d+)?$")
    book_id: int | None = Field(default=None, gt=0)
    expected_cycle_id: int | None = Field(default=None, gt=0)


class ProgressInput(BaseModel):
    current_page: int = Field(ge=0)
    cycle_id: int | None = Field(default=None, gt=0)


class ExternalBookImportInput(BaseModel):
    external_id: str = Field(min_length=3, max_length=80)
    title: str = Field(min_length=1, max_length=300)
    author: str = Field(min_length=1, max_length=300)
    page_count: int = Field(gt=0, le=20_000)
    isbn: str | None = Field(default=None, max_length=32)
    cover_url: str | None = Field(default=None, max_length=800)
    theme_names: list[str] = Field(default_factory=list)

