from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from typing import Literal

from pydantic import BaseModel, Field, StrictInt, field_validator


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
    fixed_theme_ids: list[int] | None = None


class GroupFixedThemesInput(BaseModel):
    fixed_theme_ids: list[int]


class GroupJoinInput(BaseModel):
    invite_code: str | None = Field(default=None, max_length=64)


class GroupMessageInput(BaseModel):
    content: str = Field(min_length=1, max_length=1000)


class GroupChatSettingsInput(BaseModel):
    enabled: bool


class GroupMemberMuteInput(BaseModel):
    muted: bool


class GroupPollInput(BaseModel):
    question: str = Field(min_length=1, max_length=300)
    options: list[str] = Field(min_length=2, max_length=12)
    multiple: bool = False

    @field_validator("question")
    @classmethod
    def clean_question(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Informe a pergunta da enquete.")
        return value

    @field_validator("options")
    @classmethod
    def clean_options(cls, value: list[str]) -> list[str]:
        options = [option.strip() for option in value]
        if any(not option or len(option) > 100 for option in options):
            raise ValueError("Cada opção deve ter entre 1 e 100 caracteres.")
        if len({option.casefold() for option in options}) != len(options):
            raise ValueError("As opções devem ser diferentes.")
        return options


class GroupPollVoteInput(BaseModel):
    option_ids: list[int] = Field(max_length=12)


class GroupEventInput(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=2000)
    starts_at: datetime
    time_zone: str | None = Field(default=None, max_length=80)
    cycle_id: int | None = Field(default=None, gt=0)
    location: str = Field(default="", max_length=300)
    duration_minutes: int = Field(default=60, ge=15, le=480)

    @field_validator("time_zone")
    @classmethod
    def validate_time_zone(cls, value: str | None) -> str | None:
        if value is not None:
            try:
                ZoneInfo(value)
            except (ValueError, ZoneInfoNotFoundError) as exc:
                raise ValueError("Informe um fuso horário válido.") from exc
        return value

    @field_validator("title", "description")
    @classmethod
    def clean_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Este campo não pode ficar vazio.")
        return value

    @field_validator("starts_at", mode="before")
    @classmethod
    def local_datetime(cls, value: object) -> object:
        if not isinstance(value, str):
            raise ValueError("Informe data e hora locais.")
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Informe data e hora válidas.") from exc
        if "T" not in value or parsed.tzinfo is not None:
            raise ValueError("Informe data e hora locais, sem fuso horário.")
        if parsed.second or parsed.microsecond:
            raise ValueError("Informe a hora com precisão de minutos.")
        return parsed


class GroupEventResponseInput(BaseModel):
    response: Literal["going", "not_going", "maybe"]


class CycleSelectInput(BaseModel):
    cycle_key: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}(?:-\d+)?$")
    book_id: int | None = Field(default=None, gt=0)
    expected_cycle_id: int | None = Field(default=None, gt=0)


class ProgressInput(BaseModel):
    current_page: int = Field(ge=0)
    cycle_id: int | None = Field(default=None, gt=0)

class CycleReviewInput(BaseModel):
    rating: StrictInt = Field(ge=1, le=5)
    review_text: str = Field(default="", max_length=2000)

    @field_validator("review_text")
    @classmethod
    def clean_review(cls, value: str) -> str:
        return value.strip()


class ExternalBookImportInput(BaseModel):
    external_id: str = Field(min_length=3, max_length=80)
    title: str = Field(min_length=1, max_length=300)
    author: str = Field(min_length=1, max_length=300)
    page_count: int = Field(gt=0, le=20_000)
    isbn: str | None = Field(default=None, max_length=32)
    cover_url: str | None = Field(default=None, max_length=800)
    theme_names: list[str] = Field(default_factory=list)

