"""Database operations for public vendors and vendor applications."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Vendor


class VendorRepository:
    """All vendor database queries."""

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _normalised(value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @staticmethod
    def _escaped_like(value: str) -> str:
        return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

    def list_public(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        area: str | None = None,
    ) -> tuple[list[Vendor], int]:
        """Return a stable page of approved public vendors."""

        filters = [Vendor.application_status == "approved"]
        search = self._normalised(search)
        area = self._normalised(area)

        if search:
            search_term = f"%{self._escaped_like(search)}%"
            filters.append(
                or_(
                    Vendor.name.ilike(search_term, escape="\\"),
                    Vendor.description.ilike(search_term, escape="\\"),
                    Vendor.area.ilike(search_term, escape="\\"),
                )
            )

        if area:
            filters.append(func.lower(Vendor.area) == area.casefold())

        total = self.db.scalar(select(func.count(Vendor.id)).where(*filters)) or 0
        offset = (page - 1) * page_size
        statement = (
            select(Vendor)
            .where(*filters)
            .order_by(Vendor.name.asc(), Vendor.id.asc())
            .offset(offset)
            .limit(page_size)
        )

        return list(self.db.scalars(statement)), total

    def get_public(self, vendor_id: str) -> Vendor | None:
        """Return one approved vendor by ID."""

        identifier = vendor_id.strip()
        statement = select(Vendor).where(
            Vendor.id == identifier,
            Vendor.application_status == "approved",
        )
        return self.db.scalar(statement)

    def get(self, vendor_id: str) -> Vendor | None:
        """Return one vendor by ID regardless of application status."""

        return self.db.get(Vendor, vendor_id.strip())

    def email_exists(self, email: str) -> bool:
        """Check whether the submitted vendor email is already registered."""

        statement = select(Vendor.id).where(func.lower(Vendor.email) == email.casefold())
        return self.db.scalar(statement) is not None

    def email_used_by_other(self, email: str, *, vendor_id: str) -> bool:
        """Check vendor email uniqueness when correcting a profile."""

        statement = select(Vendor.id).where(
            func.lower(Vendor.email) == email.casefold(),
            Vendor.id != vendor_id,
        )
        return self.db.scalar(statement) is not None

    def create_application(self, **values) -> Vendor:
        """Persist a pending vendor application without publishing it."""

        vendor = Vendor(application_status="pending", **values)
        self.db.add(vendor)
        self.db.flush()
        return vendor
