from pathlib import Path

from jahazi_data.settings import PipelinePaths


def test_required_paths_are_rooted_in_repository(tmp_path: Path) -> None:
    paths = PipelinePaths(repository_root=tmp_path)

    assert paths.raw_directory == tmp_path / "data" / "raw"
    assert paths.config_directory == tmp_path / "services" / "data_pipeline" / "config"
