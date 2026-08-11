"""Load processed attraction JSON."""

import argparse
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.db.session import SessionLocal
from app.loaders.database_loader import (
    load_json_file,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Load processed attraction "
            "records into the database."
        )
    )

    parser.add_argument(
        "path",
        help=(
            "Path to a JSON file "
            "containing a list of records."
        ),
    )

    arguments = parser.parse_args()

    with SessionLocal() as db:
        report = load_json_file(
            db,
            arguments.path,
        )

    print(report.to_dict())


if __name__ == "__main__":
    main()
