"""Vendor discovery and application schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class VendorListQuery(BaseModel):
    """Supported public vendor-list parameters."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    search: str | None = Field(default=None, max_length=100)
    area: str | None = Field(default=None, max_length=150)


class VendorSummary(BaseModel):
    """Public vendor fields suitable for list cards."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str | None = None
    phone: str | None = None
    website_url: str | None = None
    area: str | None = None


class VendorDetail(VendorSummary):
    """Full public vendor profile."""

    model_config = ConfigDict(from_attributes=True)

    email: str | None = None
    address: str | None = None
    created_at: datetime
    updated_at: datetime


class VendorApplicationCreate(BaseModel):
    """Public payload for requesting a vendor listing."""

    name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    description: str | None = Field(default=None, max_length=5000)
    phone: str | None = Field(default=None, max_length=50)
    website_url: str | None = Field(default=None, max_length=2000)
    address: str | None = Field(default=None, max_length=1000)
    area: str | None = Field(default=None, max_length=150)

    @field_validator(
        "name",
        "description",
        "phone",
        "website_url",
        "address",
        "area",
        mode="before",
    )
    @classmethod
    def strip_text(cls, value):
        """Trim submitted strings and turn optional blanks into nulls."""

        if not isinstance(value, str):
            return value

        value = value.strip()
        return value or None


class VendorApplicationResponse(BaseModel):
    """Acknowledgement returned after a vendor application is stored."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: str
    application_status: str
    created_at: datetime
