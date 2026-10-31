import pytest
from pathlib import Path

import utils.file_utils as fu


@pytest.mark.parametrize("base_path, source, dataset_name, batch_id", [
    ("temp", "world_bank", "SP.POP.TOTL", "2026-10-30"),
    ("temp", "owid", "co-emissions-per-capita", "2026-10-30"),
], ids=["world_bank", "owid"])
def test_get_folder_path(base_path, source, dataset_name, batch_id):
    expected = (base_path, source, dataset_name, f"ingest_date={batch_id}")
    actual = fu.get_folder_path(base_path, source, dataset_name, batch_id)

    assert expected == Path(actual).parts[:]


@pytest.mark.parametrize("path", [
    ("folder_01"),
    ("folder_01/folder_02/folder_03"),
], ids=["single_path", "nested_path"])
def test_ensure_directory_exists(tmp_path, path):
    folder_path = tmp_path / path
    assert not folder_path.exists()

    fu.ensure_directory_exists(folder_path)

    assert folder_path.is_dir()


def test_ensure_directory_exists_calling_twice(tmp_path):
    folder_path = tmp_path / "folder_01"
    assert not folder_path.exists()

    fu.ensure_directory_exists(folder_path)

    assert folder_path.is_dir()

    fu.ensure_directory_exists(folder_path)

    assert folder_path.is_dir()


@pytest.mark.parametrize("file_name, expected, create_file", [
    ("existing_file", True, True),
    ("missing_file", False, False),
], ids=["existing_file", "missing_file"])
def test_file_exists(tmp_path, file_name, expected, create_file):
    file = tmp_path / file_name
    if create_file:
        file.write_text("Hello World!")

    actual = fu.file_exists(file)

    assert actual == expected
