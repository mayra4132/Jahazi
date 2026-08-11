from pathlib import Path
import sys

# Add the backend directory to Python's import path
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

import json

from app.ai.embeddings import validate_place_record


def main() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    data_file = backend_dir / "data" / "places.json"

    with data_file.open(
        "r",
        encoding="utf-8",
    ) as file:
        places = json.load(file)

    if not isinstance(places, list):
        raise ValueError(
            "places.json must contain a list of place records."
        )

    invalid_records = 0

    for index, place in enumerate(places, start=1):
        result = validate_place_record(place)

        if result.is_valid:
            print(
                f"[PASS] Record {index}: "
                f"{place.get('name', 'Unknown')}"
            )
            continue

        invalid_records += 1

        print(
            f"[FAIL] Record {index}: "
            f"{place.get('name', 'Unknown')}"
        )

        for error in result.errors:
            print(f"       - {error}")

    print()
    print(f"Total records: {len(places)}")
    print(f"Valid records: {len(places) - invalid_records}")
    print(f"Invalid records: {invalid_records}")

    if invalid_records:
        raise SystemExit(1)


if __name__ == "__main__":
    main()