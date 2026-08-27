import argparse
from collections.abc import Sequence

from jahazi_data.provenance import create_run_id
from jahazi_data.settings import PipelinePaths


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jahazi-data",
        description="JAHAZI tourism data pipeline utilities.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser(
        "check-workspace",
        help="Verify required configuration and local data directories.",
    )
    subparsers.add_parser(
        "new-run-id",
        help="Create a UTC run identifier for scrape provenance.",
    )
    return parser


def check_workspace(paths: PipelinePaths) -> int:
    missing = [path for path in paths.required_paths() if not path.exists()]
    if missing:
        for path in missing:
            print(f"MISSING {path}")
        return 1

    print(f"JAHAZI workspace ready: {paths.repository_root}")
    return 0


def main(arguments: Sequence[str] | None = None) -> int:
    parser = build_parser()
    parsed = parser.parse_args(arguments)

    if parsed.command == "check-workspace":
        return check_workspace(PipelinePaths.from_environment())
    if parsed.command == "new-run-id":
        print(create_run_id())
        return 0

    parser.error(f"Unknown command: {parsed.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

