import pytest
import os
import time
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


@pytest.mark.parametrize("base_path, table, batch_id", [
    ("temp", "indicators", "2026-10-30"),
    ("temp", "countries", "2026-10-30"),
], ids=["indicators", "countries"])
def test_get_silver_path(base_path, table, batch_id):
    expected = (base_path, table, f"ingest_date={batch_id}")
    actual = fu.get_silver_path(base_path, table, batch_id)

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


def _create_file(path, age_in_hours):
    path.touch()

    age_in_seconds = age_in_hours * 3600
    access_time = modification_time = time.time() - age_in_seconds
    os.utime(path, (access_time, modification_time))


@pytest.mark.parametrize("file_name, age, limit, expected, create_file", [
    ("fresh_file.txt", 1, 24, True, True),
    ("stale_file.txt", 25, 24, False, True),
    ("missing_file.txt", None, 24, False, False),
], ids=["fresh_file", "stale_file", "missing_file"])
def test_is_file_fresh(tmp_path, file_name, age, limit, expected, create_file):
    file_path = tmp_path / file_name
    if create_file:
        _create_file(file_path, age)

    actual = fu.is_file_fresh(file_path, limit)

    assert actual == expected


