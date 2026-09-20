"""Database models for the attractions application."""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    event,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def generate_uuid() -> str:
    """Generate a UUID string stored as a portable 36-character value."""

    return str(uuid.uuid4())


class ItineraryStatus(str, enum.Enum):
    """Allowed itinerary status values."""

    DRAFT = "draft"
    ACTIVE = "active"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class ItineraryItemType(str, enum.Enum):
    """Allowed itinerary item categories."""

    ATTRACTION = "attraction"
    EVENT = "event"
    TRANSPORT = "transport"
    MEAL = "meal"
    CUSTOM = "custom"


class SourceEntityType(str, enum.Enum):
    """Entities that may have source records."""

    ATTRACTION = "attraction"
    EVENT = "event"
    VENDOR = "vendor"


class User(Base):
    """Registered application user."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('traveller', 'vendor', 'admin')",
            name="ck_users_role",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
    )
    email: Mapped[str] = mapped_column(
        String(320),
        nullable=False,
        unique=True,
        index=True,
    )
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    full_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
        index=True,
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="traveller",
        server_default="traveller",
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    favourites: Mapped[list["Favourite"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    itineraries: Mapped[list["Itinerary"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    chat_sessions: Mapped[list["ChatSession"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class Vendor(Base):
    """Business or organisation managing attractions or events."""

    __tablename__ = "vendors"

    __table_args__ = (
        CheckConstraint(
            "application_status IN ('pending', 'approved', 'rejected')",
            name="ck_vendors_application_status",
        ),
        Index(
            "ix_vendors_public_area_name",
            "application_status",
            "area",
            "name",
            "id",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
    )
    email: Mapped[str | None] = mapped_column(
        String(320),
        nullable=True,
        unique=True,
    )
    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    phone: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )
    website_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    address: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    area: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
        index=True,
    )
    application_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="approved",
        server_default="approved",
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    attractions: Mapped[list["Attraction"]] = relationship(
        back_populates="vendor",
    )
    events: Mapped[list["Event"]] = relationship(
        back_populates="vendor",
    )


class Attraction(Base):
    """Tourism attraction displayed by the application."""

    __tablename__ = "attractions"

    __table_args__ = (
        UniqueConstraint(
            "source_name",
            "source_identifier",
            name="uq_attractions_source",
        ),
        CheckConstraint(
            "latitude IS NULL OR latitude BETWEEN -90 AND 90",
            name="ck_attractions_latitude",
        ),
        CheckConstraint(
            "longitude IS NULL OR longitude BETWEEN -180 AND 180",
            name="ck_attractions_longitude",
        ),
        CheckConstraint(
            "length(trim(name)) > 0",
            name="ck_attractions_name_not_blank",
        ),
        CheckConstraint(
            "length(trim(slug)) > 0",
            name="ck_attractions_slug_not_blank",
        ),
        CheckConstraint(
            "length(trim(category)) > 0",
            name="ck_attractions_category_not_blank",
        ),
        CheckConstraint(
            "length(trim(area)) > 0",
            name="ck_attractions_area_not_blank",
        ),
        CheckConstraint(
            """
            source_name IS NULL
            OR length(trim(source_name)) > 0
            """,
            name="ck_attractions_source_name_not_blank",
        ),
        CheckConstraint(
            """
            source_identifier IS NULL
            OR length(trim(source_identifier)) > 0
            """,
            name="ck_attractions_source_identifier_not_blank",
        ),
        Index(
            "ix_attractions_category_area",
            "category",
            "area",
        ),
        Index(
            "ix_attractions_active_category_area_name",
            "is_active",
            "category",
            "area",
            "name",
            "id",
        ),
        Index(
            "ix_attractions_coordinates",
            "latitude",
            "longitude",
        ),
        Index(
            "ix_attractions_active_price_band",
            "is_active",
            "price_band",
            "name",
            "id",
        ),
        Index(
            "ix_attractions_active_coordinates",
            "is_active",
            "latitude",
            "longitude",
            "name",
            "id",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
    )
    vendor_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey(
            "vendors.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )
    name: Mapped[str] = mapped_column(
        String(250),
        nullable=False,
        index=True,
    )
    slug: Mapped[str] = mapped_column(
        String(280),
        nullable=False,
        unique=True,
        index=True,
    )
    category: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        index=True,
    )
    area: Mapped[str] = mapped_column(
        String(180),
        nullable=False,
        index=True,
    )
    latitude: Mapped[Decimal | None] = mapped_column(
        Numeric(9, 6),
        nullable=True,
    )
    longitude: Mapped[Decimal | None] = mapped_column(
        Numeric(9, 6),
        nullable=True,
    )
    short_description: Mapped[str | None] = mapped_column(
        String(600),
        nullable=True,
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    price_band: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    opening_info: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    image_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    video_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    source_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    source_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    source_identifier: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    vendor: Mapped["Vendor | None"] = relationship(
        back_populates="attractions",
    )
    events: Mapped[list["Event"]] = relationship(
        back_populates="attraction",
    )
    favourites: Mapped[list["Favourite"]] = relationship(
        back_populates="attraction",
        cascade="all, delete-orphan",
    )
    itinerary_items: Mapped[list["ItineraryItem"]] = relationship(
        back_populates="attraction",
    )


class Event(Base):
    """Event organised by a vendor or hosted at an attraction."""

    __tablename__ = "events"

    __table_args__ = (
        UniqueConstraint(
            "source_name",
            "source_identifier",
            name="uq_events_source",
        ),
        CheckConstraint(
            "latitude IS NULL OR latitude BETWEEN -90 AND 90",
            name="ck_events_latitude",
        ),
        CheckConstraint(
            "longitude IS NULL OR longitude BETWEEN -180 AND 180",
            name="ck_events_longitude",
        ),
        CheckConstraint(
            "end_at IS NULL OR end_at >= start_at",
            name="ck_events_valid_dates",
        ),
        CheckConstraint(
            "length(trim(category)) > 0",
            name="ck_events_category_not_blank",
        ),
        CheckConstraint(
            "publication_status IN ('published', 'unpublished')",
            name="ck_events_publication_status",
        ),
        CheckConstraint(
            "moderation_status IN ('pending', 'approved', 'rejected')",
            name="ck_events_moderation_status",
        ),
        Index(
            "ix_events_coordinates",
            "latitude",
            "longitude",
        ),
        Index(
            "ix_events_category_start",
            "category",
            "start_at",
            "id",
        ),
        Index(
            "ix_events_published_start",
            "is_published",
            "start_at",
            "id",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
    )
    vendor_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey(
            "vendors.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )
    attraction_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey(
            "attractions.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )
    name: Mapped[str] = mapped_column(
        String(250),
        nullable=False,
        index=True,
    )
    category: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        default="General",
        server_default="General",
        index=True,
    )
    latitude: Mapped[Decimal | None] = mapped_column(
        Numeric(9, 6),
        nullable=True,
    )
    longitude: Mapped[Decimal | None] = mapped_column(
        Numeric(9, 6),
        nullable=True,
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    price_band: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    image_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    video_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    source_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    source_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    source_identifier: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    start_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        index=True,
    )
    end_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )
    is_published: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
    publication_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="published",
        server_default="published",
        index=True,
    )

    moderation_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="approved",
        server_default="approved",
        index=True,
    )

    assigned_to: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    updated_by: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    published_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    published_by: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    moderated_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    moderated_by: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    moderation_note: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    vendor: Mapped["Vendor | None"] = relationship(
        back_populates="events",
    )
    attraction: Mapped["Attraction | None"] = relationship(
        back_populates="events",
    )
    itinerary_items: Mapped[list["ItineraryItem"]] = relationship(
        back_populates="event",
    )


class Favourite(Base):
    """Connection between a user and a saved attraction."""

    __tablename__ = "favourites"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "attraction_id",
            name="uq_favourites_user_attraction",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    attraction_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "attractions.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped["User"] = relationship(
        back_populates="favourites",
    )
    attraction: Mapped["Attraction"] = relationship(
        back_populates="favourites",
    )


class Itinerary(Base):
    """Complete travel plan belonging to one user."""

    __tablename__ = "itineraries"

    __table_args__ = (
        CheckConstraint(
            "end_date IS NULL OR start_date IS NULL OR end_date >= start_date",
            name="ck_itineraries_valid_dates",
        ),
        Index(
            "ix_itineraries_user_updated_id",
            "user_id",
            "updated_at",
            "id",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(
        String(250),
        nullable=False,
        index=True,
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    start_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        index=True,
    )
    end_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )
    status: Mapped[ItineraryStatus] = mapped_column(
        Enum(
            ItineraryStatus,
            values_callable=lambda values: [item.value for item in values],
            name="itinerary_status",
        ),
        nullable=False,
        default=ItineraryStatus.DRAFT,
        server_default=ItineraryStatus.DRAFT.value,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user: Mapped["User"] = relationship(
        back_populates="itineraries",
    )
    days: Mapped[list["ItineraryDay"]] = relationship(
        back_populates="itinerary",
        cascade="all, delete-orphan",
        order_by="ItineraryDay.day_number",
    )


class ItineraryDay(Base):
    """One day within an itinerary."""

    __tablename__ = "itinerary_days"

    __table_args__ = (
        UniqueConstraint(
            "itinerary_id",
            "day_number",
            name="uq_itinerary_days_number",
        ),
        CheckConstraint(
            "day_number >= 1",
            name="ck_itinerary_days_positive_number",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
    )
    itinerary_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "itineraries.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    day_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )
    title: Mapped[str | None] = mapped_column(
        String(250),
        nullable=True,
    )
    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    itinerary: Mapped["Itinerary"] = relationship(
        back_populates="days",
    )
    items: Mapped[list["ItineraryItem"]] = relationship(
        back_populates="itinerary_day",
        cascade="all, delete-orphan",
        order_by="ItineraryItem.position",
    )


class ItineraryItem(Base):
    """Scheduled attraction, event, meal, transport or custom item."""

    __tablename__ = "itinerary_items"

    __table_args__ = (
        UniqueConstraint(
            "itinerary_day_id",
            "position",
            name="uq_itinerary_items_position",
        ),
        CheckConstraint(
            "position >= 1",
            name="ck_itinerary_items_positive_position",
        ),
        CheckConstraint(
            "end_time IS NULL OR start_time IS NULL OR end_time >= start_time",
            name="ck_itinerary_items_valid_times",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
    )
    itinerary_day_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "itinerary_days.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    attraction_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey(
            "attractions.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )
    event_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey(
            "events.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )
    item_type: Mapped[ItineraryItemType] = mapped_column(
        Enum(
            ItineraryItemType,
            values_callable=lambda values: [item.value for item in values],
            name="itinerary_item_type",
        ),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(
        String(250),
        nullable=False,
    )
    position: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    start_time: Mapped[time | None] = mapped_column(
        Time,
        nullable=True,
    )
    end_time: Mapped[time | None] = mapped_column(
        Time,
        nullable=True,
    )
    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    itinerary_day: Mapped["ItineraryDay"] = relationship(
        back_populates="items",
    )
    attraction: Mapped["Attraction | None"] = relationship(
        back_populates="itinerary_items",
    )
    event: Mapped["Event | None"] = relationship(
        back_populates="itinerary_items",
    )


class SourceRecord(Base):
    """External source and retrieval history for an entity."""

    __tablename__ = "source_records"

    __table_args__ = (
        UniqueConstraint(
            "entity_type",
            "source_name",
            "source_identifier",
            name="uq_source_records_external_source",
        ),
        CheckConstraint(
            "length(trim(entity_id)) > 0",
            name="ck_source_records_entity_id_not_blank",
        ),
        CheckConstraint(
            "length(trim(source_name)) > 0",
            name="ck_source_records_source_name_not_blank",
        ),
        CheckConstraint(
            "length(trim(source_identifier)) > 0",
            name="ck_source_records_source_identifier_not_blank",
        ),
        Index(
            "ix_source_records_entity",
            "entity_type",
            "entity_id",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
    )
    entity_type: Mapped[SourceEntityType] = mapped_column(
        Enum(
            SourceEntityType,
            values_callable=lambda values: [item.value for item in values],
            name="source_entity_type",
        ),
        nullable=False,
        index=True,
    )
    entity_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        index=True,
    )
    source_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )
    source_identifier: Mapped[str] = mapped_column(
        String(300),
        nullable=False,
        index=True,
    )
    source_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    raw_data: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
    )
    retrieved_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )
    last_checked_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )
    content_hash: Mapped[str | None] = mapped_column(
        String(70),
        nullable=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )


@event.listens_for(ItineraryItem, "before_insert")
@event.listens_for(ItineraryItem, "before_update")
def validate_itinerary_item_reference(
    _mapper,
    _connection,
    target: ItineraryItem,
) -> None:
    """Enforce itinerary reference rules in the ORM without relying on a database-specific CHECK."""

    item_type = target.item_type

    if isinstance(item_type, str):
        item_type_value = item_type
    else:
        item_type_value = item_type.value

    if item_type_value == ItineraryItemType.ATTRACTION.value:
        if not target.attraction_id or target.event_id is not None:
            raise ValueError(
                "Attraction itinerary items require attraction_id and must not set event_id."
            )
        return

    if item_type_value == ItineraryItemType.EVENT.value:
        if not target.event_id or target.attraction_id is not None:
            raise ValueError(
                "Event itinerary items require event_id and must not set attraction_id."
            )
        return

    if target.attraction_id is not None or target.event_id is not None:
        raise ValueError(
            "Transport, meal and custom itinerary items must not reference an attraction or event."
        )


class ChatSession(Base):
    """A persistent conversation between a user and the JAHAZI assistant."""

    __tablename__ = "chat_sessions"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    title: Mapped[str | None] = mapped_column(
        String(250),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user: Mapped["User"] = relationship(
        back_populates="chat_sessions",
    )
    messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at",
    )


class ChatMessage(Base):
    """One user or assistant message within a chat session."""

    __tablename__ = "chat_messages"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
    )
    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "chat_sessions.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    provider: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    model: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )
    success: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )
    error_code: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        index=True,
    )

    session: Mapped["ChatSession"] = relationship(
        back_populates="messages",
    )

class InteractionEvent(Base):
    """A lightweight record of a user interaction with JAHAZI."""

    __tablename__ = "interaction_events"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
    )
    user_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey(
            "users.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
    )
    entity_type: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )
    entity_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
    )
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        index=True,
    )