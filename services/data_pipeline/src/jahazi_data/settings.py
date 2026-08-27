import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PipelinePaths:
    repository_root: Path

    @classmethod
    def from_environment(cls) -> "PipelinePaths":
        configured_root = os.getenv("JAHAZI_REPO_ROOT")
        if configured_root:
            return cls(repository_root=Path(configured_root).expanduser().resolve())

        repository_root = Path(__file__).resolve().parents[4]
        return cls(repository_root=repository_root)

    @property
    def config_directory(self) -> Path:
        return self.repository_root / "services" / "data_pipeline" / "config"

    @property
    def raw_directory(self) -> Path:
        return self.repository_root / "data" / "raw"

    @property
    def interim_directory(self) -> Path:
        return self.repository_root / "data" / "interim"

    @property
    def processed_directory(self) -> Path:
        return self.repository_root / "data" / "processed"

    def required_paths(self) -> tuple[Path, ...]:
        return (
            self.config_directory / "categories.yaml",
            self.config_directory / "data_schema.yaml",
            self.config_directory / "source_urls.yaml",
            self.raw_directory,
            self.interim_directory,
            self.processed_directory,
        )

