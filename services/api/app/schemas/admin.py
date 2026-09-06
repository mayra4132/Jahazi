"""Administrative manual-correction request contracts."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class AttractionCorrection(BaseModel):
    """Editable attraction fields approved for manual correction."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    vendor_id: str | None = Field(default=None, min_length=1, max_length=36)
    name: str | None = Field(default=None, min_length=1, max_length=250)
    slug: str | None = Field(default=None, min_length=1, max_length=280)
    category: str | None = Field(default=None, min_length=1, max_length=150)
    area: str | None = Field(default=None, min_length=1, max_length=180)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    short_description: str | None = Field(default=None, max_length=600)
    description: str | None = None
    price_band: str | None = Field(default=None, max_length=100)
    opening_info: str | None = None
    image_url: str | None = None
    video_url: str | None = None
    source_url: str | None = None
    source_name: str | None = Field(default=None, max_length=100)
    source_identifier: str | None = Field(default=None, max_length=255)
    is_active: bool | None = None

    @field_validator(
        "vendor_id",
        "short_description",
        "description",
        "price_band",
        "opening_info",
        "image_url",
        "video_url",
        "source_url",
        "source_name",
        "source_identifier",
        mode="before",
    )
    @classmethod
    def blank_optional_text_to_none(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @model_validator(mode="after")
    def reject_null_required_fields(self) -> "AttractionCorrection":
        if not self.model_fields_set:
            raise ValueError("At least one attraction field must be supplied")
        for field in ("name", "slug", "category", "area", "is_active"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class VendorCorrection(BaseModel):
    """Editable vendor profile fields approved for manual correction."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    email: EmailStr | None = None
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    phone: str | None = Field(default=None, max_length=50)
    website_url: str | None = None
    address: str | None = None
    area: str | None = Field(default=None, max_length=150)

    @field_validator(
        "description",
        "phone",
        "website_url",
        "address",
        "area",
        mode="before",
    )
    @classmethod
    def blank_optional_text_to_none(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @model_validator(mode="after")
    def reject_null_required_name(self) -> "VendorCorrection":
        if not self.model_fields_set:
            raise ValueError("At least one vendor field must be supplied")
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("name cannot be null")
        return self
