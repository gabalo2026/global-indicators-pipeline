import pytest
import pandas as pd
import os

from etl.transform.writers import write_parquet


def test_write_parquet(tmp_path):
    file_path = tmp_path / "data.parquet"

    columns_names = ['country_code', 'indicator_code', 'year', 'value', 'source']
    values = [
        ["AFG", "co-emissions-per-capita", 1950, float("nan"), "owid"],
    ]
    expected_df = pd.DataFrame(values, columns=columns_names)

    write_parquet(expected_df, file_path)

    actual_df = pd.read_parquet(file_path)

    pd.testing.assert_frame_equal(actual_df, expected_df)


def test_write_parquet_failed_write(tmp_path):
    file_path = tmp_path / "data.parquet"

    with pytest.raises(AttributeError):
        write_parquet([], file_path)

    assert not os.path.exists(file_path)
    assert not os.path.exists(tmp_path / "data.parquet.tmp")


def test_write_parquet_overwrite(tmp_path):
    file_path = tmp_path / "data.parquet"

    columns_names = ['country_code', 'indicator_code', 'year', 'value', 'source']
    values_01 = [
        ["AFG", "co-emissions-per-capita", 1950, float("nan"), "owid"],
    ]
    expected_df_01 = pd.DataFrame(values_01, columns=columns_names)

    write_parquet(expected_df_01, file_path)

    values_02 = [
        ["AFG", "co-emissions-per-capita", 1951, float("5.55512"), "owid"],
    ]
    expected_df_02 = pd.DataFrame(values_02, columns=columns_names)

    write_parquet(expected_df_02, file_path)

    actual_df = pd.read_parquet(file_path)

    pd.testing.assert_frame_equal(actual_df, expected_df_02)
