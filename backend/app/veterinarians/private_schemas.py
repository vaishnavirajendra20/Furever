"""Contracts for veterinarian accounts and private PetDog reports."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class VeterinarianRegister(BaseModel):
    login_id: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=160)
    clinic_name: str | None = Field(default=None, max_length=160)
    registration_id: str | None = Field(default=None, max_length=120)


class VeterinarianLogin(BaseModel):
    login_id: str
    password: str


class VeterinarianGrantCreate(BaseModel):
    login_id: str = Field(min_length=3, max_length=64)


class OwnerVisitSummaryCreate(BaseModel):
    visit_at: datetime
    original_text: str = Field(min_length=1, max_length=5000)
    treatment: str | None = Field(default=None, max_length=3000)
    follow_up: str | None = Field(default=None, max_length=3000)

    @field_validator("visit_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("visit_at must include a timezone offset")
        return value


class VeterinarianReportCreate(BaseModel):
    visit_at: datetime
    original_text: str = Field(min_length=1, max_length=5000)
    treatment: str | None = Field(default=None, max_length=3000)
    follow_up: str | None = Field(default=None, max_length=3000)

    @field_validator("visit_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("visit_at must include a timezone offset")
        return value


__all__ = ["VeterinarianRegister", "VeterinarianLogin", "VeterinarianGrantCreate", "OwnerVisitSummaryCreate", "VeterinarianReportCreate"]
