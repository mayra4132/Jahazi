"""Insert, read and delete one staging attraction."""

import sys
import uuid
from pathlib import Path

from sqlalchemy import select


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.db.session import SessionLocal
from app.models import Attraction


def main() -> None:
    unique_value = uuid.uuid4().hex[:10]

    slug = f"staging-smoke-{unique_value}"

    attraction = Attraction(
        name=f"Staging Smoke {unique_value}",
        slug=slug,
        category="Test",
        area="Staging",
        short_description=(
            "Temporary staging verification record."
        ),
        is_active=True,
    )

    with SessionLocal() as db:
        try:
            db.add(attraction)
            db.commit()
            db.refresh(attraction)

            inserted_id = attraction.id

            found = db.scalar(
                select(Attraction).where(
                    Attraction.id == inserted_id
                )
            )

            if found is None:
                raise RuntimeError(
                    "READ failed after INSERT."
                )

            db.delete(found)
            db.commit()

            deleted = db.scalar(
                select(Attraction).where(
                    Attraction.id == inserted_id
                )
            )

            if deleted is not None:
                raise RuntimeError(
                    "DELETE verification failed."
                )

            print("PASS: insert/read/delete")
            print(f"Temporary slug: {slug}")

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    main()
