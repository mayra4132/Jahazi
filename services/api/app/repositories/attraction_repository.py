"""Database operations for attraction discovery."""

from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Attraction


class AttractionRepository:
    """All attraction database queries."""

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _normalised(value: str | None) -> str | None:
        """Trim an optional text filter and convert blanks to None."""

        if value is None:
            return None
        value = value.strip()
        return value or None

    @staticmethod
    def _escaped_like(value: str) -> str:
        """Escape SQL LIKE wildcard characters in user search text."""

        return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

    def list_active(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        category: str | None = None,
        area: str | None = None,
        price_band: str | None = None,
        min_latitude: Decimal | None = None,
        max_latitude: Decimal | None = None,
        min_longitude: Decimal | None = None,
        max_longitude: Decimal | None = None,
        has_coordinates: bool | None = None,
    ) -> tuple[list[Attraction], int]:
        """Return a stable, filtered page of active attractions and total count."""

        filters = [Attraction.is_active.is_(True)]

        search = self._normalised(search)
        category = self._normalised(category)
        area = self._normalised(area)
        price_band = self._normalised(price_band)

        if search:
            search_term = f"%{self._escaped_like(search)}%"
            filters.append(
                or_(
                    Attraction.name.ilike(search_term, escape="\\"),
                    Attraction.short_description.ilike(search_term, escape="\\"),
                    Attraction.description.ilike(search_term, escape="\\"),
                    Attraction.category.ilike(search_term, escape="\\"),
                    Attraction.area.ilike(search_term, escape="\\"),
                )
            )

        if category:
            filters.append(func.lower(Attraction.category) == category.casefold())

        if area:
            filters.append(func.lower(Attraction.area) == area.casefold())

        if price_band:
            filters.append(func.lower(Attraction.price_band) == price_band.casefold())

        if min_latitude is not None:
            filters.append(Attraction.latitude >= min_latitude)
        if max_latitude is not None:
            filters.append(Attraction.latitude <= max_latitude)
        if min_longitude is not None:
            filters.append(Attraction.longitude >= min_longitude)
        if max_longitude is not None:
            filters.append(Attraction.longitude <= max_longitude)

        if has_coordinates is True:
            filters.extend(
                [
                    Attraction.latitude.is_not(None),
                    Attraction.longitude.is_not(None),
                ]
            )
        elif has_coordinates is False:
            filters.append(
                or_(
                    Attraction.latitude.is_(None),
                    Attraction.longitude.is_(None),
                )
            )

        total = self.db.scalar(select(func.count(Attraction.id)).where(*filters)) or 0

        offset = (page - 1) * page_size
        statement = (
            select(Attraction)
            .where(*filters)
            .order_by(Attraction.name.asc(), Attraction.id.asc())
            .offset(offset)
            .limit(page_size)
        )

        return list(self.db.scalars(statement)), total

    def get_active(self, attraction_identifier: str) -> Attraction | None:
        """Find an active attraction by UUID-style ID or stable slug."""

        identifier = attraction_identifier.strip()
        statement = select(Attraction).where(
            Attraction.is_active.is_(True),
            or_(
                Attraction.id == identifier,
                Attraction.slug == identifier,
            ),
        )
        return self.db.scalar(statement)

    def get(self, attraction_identifier: str) -> Attraction | None:
        """Find an attraction by ID or slug regardless of public state."""

        identifier = attraction_identifier.strip()
        return self.db.scalar(
            select(Attraction).where(
                or_(
                    Attraction.id == identifier,
                    Attraction.slug == identifier,
                )
            )
        )

    def slug_exists(self, slug: str, *, excluding_id: str | None = None) -> bool:
        """Check slug uniqueness for a manual correction."""

        filters = [Attraction.slug == slug]
        if excluding_id is not None:
            filters.append(Attraction.id != excluding_id)
        return self.db.scalar(select(Attraction.id).where(*filters)) is not None

    def source_exists(
        self,
        *,
        source_name: str | None,
        source_identifier: str | None,
        excluding_id: str | None = None,
    ) -> bool:
        """Check the attraction source-key uniqueness constraint."""

        if not source_name or not source_identifier:
            return False

        filters = [
            Attraction.source_name == source_name,
            Attraction.source_identifier == source_identifier,
        ]
        if excluding_id is not None:
            filters.append(Attraction.id != excluding_id)
        return self.db.scalar(select(Attraction.id).where(*filters)) is not None
