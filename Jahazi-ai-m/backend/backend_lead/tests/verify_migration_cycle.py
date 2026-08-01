"""Verify upgrade, downgrade and re-upgrade behavior."""

import subprocess
import sys


COMMANDS = [
    [
        sys.executable,
        "-m",
        "alembic",
        "upgrade",
        "head",
    ],
    [
        sys.executable,
        "-m",
        "alembic",
        "downgrade",
        "base",
    ],
    [
        sys.executable,
        "-m",
        "alembic",
        "upgrade",
        "head",
    ],
    [
        sys.executable,
        "-m",
        "alembic",
        "current",
    ],
]


def main() -> None:
    for command in COMMANDS:
        print(
            "\nRunning:",
            " ".join(command),
        )

        subprocess.run(
            command,
            check=True,
        )

    print(
        "\nPASS: upgrade, downgrade "
        "and re-upgrade completed."
    )


if __name__ == "__main__":
    main()