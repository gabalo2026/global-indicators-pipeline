import pytest
from pathlib import Path

from utils.file_utils import get_folder_path


@pytest.mark.parametrize("base_path, source, dataset_name, batch_id", [
    ("temp", "world_bank", "SP.POP.TOTL", "2026-10-30"),
    ("temp", "owid", "co-emissions-per-capita", "2026-10-30"),
], ids=["world_bank", "owid"])
def test_get_folder_path(base_path, source, dataset_name, batch_id):
    expected = (base_path, source, dataset_name, f"ingest_date={batch_id}")
    actual = get_folder_path(base_path, source, dataset_name, batch_id)

    assert expected == Path(actual).parts[:]
