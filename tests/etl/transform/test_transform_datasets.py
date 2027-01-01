import pytest
import os
import re
import pandas as pd
from unittest.mock import call, Mock, create_autospec

from config.settings import Settings
from etl.transform.transform_datasets import (
    MAP_FUNCTIONS,
    convert_owid_indicator,
    convert_world_bank_indicator,
    convert_countries,
    transform_dataset,
    transform_table,
    transform_to_silver
)
from etl.transform.readers import read_bytes, read_json, read_xml


@pytest.fixture(autouse=True)
def bronze_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(Settings, "BRONZE_DATA_PATH", str(tmp_path))


@pytest.fixture(autouse=True)
def silver_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(Settings, "SILVER_DATA_PATH", str(tmp_path))


@pytest.fixture()
def world_bank_data_parts():
    columns_names = ['country_code', 'indicator_code', 'year', 'value', 'source']
    values = [
        ["AFE", "SP.POP.TOTL", 2025, 788844284.0, "world_bank"],
        ["AFE", "SP.POP.TOTL", 2024, 769280888.0, "world_bank"],
        ["AFE", "SP.POP.TOTL", 2023, 750491370.0, "world_bank"],
        ["AFE", "SP.POP.TOTL", 2022, 731821393.0, "world_bank"]
    ]
    return columns_names, values


@pytest.fixture()
def indicator_records(indicator_data):
    return indicator_data[1]


def test_convert_world_bank_indicator(indicator_records, world_bank_data_parts):
    columns_names, values = world_bank_data_parts
    expected_df = pd.DataFrame(values, columns=columns_names)

    actual_df = convert_world_bank_indicator(indicator_records, {"code": "SP.POP.TOTL"})

    pd.testing.assert_frame_equal(actual_df, expected_df)


def test_convert_owid_indicator():
    csv_bytes = b"entity,code,year,emissions_total_per_capita\n"
    csv_bytes += b"Afghanistan,AFG,1949,0.0019921463\n"
    csv_bytes += b"Asia (excl. China and India),,1950,0.53981173\n"
    csv_bytes += b"Afghanistan,AFG,1950,\n"

    columns_names = ['country_code', 'indicator_code', 'year', 'value', 'source']
    values = [
        ["AFG", "co-emissions-per-capita", 1949, float("0.0019921463"), "owid"],
        ["AFG", "co-emissions-per-capita", 1950, float("nan"), "owid"],
    ]
    expected_df = pd.DataFrame(values, columns=columns_names) 

    dataset_info = {
        "code": "co-emissions-per-capita", 
        "value_column": "emissions_total_per_capita"
    }

    actual_df = convert_owid_indicator(csv_bytes, dataset_info)

    pd.testing.assert_frame_equal(actual_df, expected_df)


EXPECTED_INFO = [
    {"country_code": "ABW", "country_name": "Aruba", "region": "LCN", "income_level": "HIC"},
    {"country_code": "AFE", "country_name": "Africa Eastern and Southern", "region": "NA", "income_level": "NA"},
    {"country_code": "AFG", "country_name": "Afghanistan", "region": "MEA", "income_level": "LIC"},
    {"country_code": "AFR", "country_name": "Africa", "region": "NA", "income_level": "NA"},
]


def test_convert_countries(country_root):
    countries = country_root.findall("wb:country", Settings.NS)
    expected_df = pd.DataFrame(EXPECTED_INFO)
    dataset_info = {"code": "countries"}

    actual_df = convert_countries(countries, dataset_info)

    pd.testing.assert_frame_equal(actual_df, expected_df)


@pytest.mark.parametrize("source, category, expected_convertor, expected_reader", [
    ("world_bank", "indicator", convert_world_bank_indicator, read_json),
    ("world_bank", "countries", convert_countries, read_xml),
    ("owid", "indicator", convert_owid_indicator, read_bytes),
], ids=["world_bank_indicator", "world_bank_countries", "owid_indicator"])
def test_map_functions(source, category, expected_convertor, expected_reader):
    convert_func, read_func = MAP_FUNCTIONS[(source, category)]

    assert convert_func == expected_convertor
    assert read_func == expected_reader


def test_transform_dataset(tmp_path, monkeypatch, 
                                     world_bank_data_parts, indicator_records, logger):
    columns_names, values = world_bank_data_parts
    expected_df = pd.DataFrame(values, columns=columns_names)
    convert_func = Mock(return_value=expected_df)

    read_func = Mock(return_value=indicator_records)

    monkeypatch.setitem(MAP_FUNCTIONS, ("world_bank", "indicator"), (convert_func, read_func))

    dataset_info = {
        "code": "SP.POP.TOTL", 
        "source": "world_bank", 
        "category": "indicator",
        "data_file": "data.json",
    } 

    actual_df = transform_dataset(logger, "2026-11-05", dataset_info)

    read_func.assert_called_once_with(str(tmp_path / "world_bank" / "SP.POP.TOTL" / "ingest_date=2026-11-05" / "data.json")) 
    convert_func.assert_called_once_with(indicator_records, dataset_info)
    pd.testing.assert_frame_equal(actual_df, expected_df)   


def test_transform_dataset_lookup_error(monkeypatch, logger, caplog):
    convert_func = Mock()
    read_func = Mock()

    monkeypatch.setitem(MAP_FUNCTIONS, ("world_bank", "indicator"), (convert_func, read_func))

    dataset_info = {
        "code": "SP.POP.TOTL", 
        "source": "world_bank2", 
        "category": "indicator",
        "data_file": "data.json",
    }

    message = "('world_bank2', 'indicator')"

    with pytest.raises(KeyError, match=re.escape(message)):
        transform_dataset(logger, "2026-11-05", dataset_info)

    assert "No convertor for source 'world_bank2'" in caplog.text
    read_func.assert_not_called()
    convert_func.assert_not_called()


def test_transform_dataset_read_failure(monkeypatch, logger, caplog):
    convert_func = Mock()
    error = OSError("read failed")
    read_func = Mock(side_effect=error)

    monkeypatch.setitem(MAP_FUNCTIONS, ("world_bank", "indicator"), (convert_func, read_func))

    dataset_info = {
        "code": "SP.POP.TOTL", 
        "source": "world_bank", 
        "category": "indicator",
        "data_file": "data.json",
    }

    with pytest.raises(OSError, match="read failed") as excinfo:
        transform_dataset(logger, "2026-11-05", dataset_info)

    assert excinfo.value is error
    assert "Failed to read 'SP.POP.TOTL'" in caplog.text
    convert_func.assert_not_called()


def test_transform_dataset_convert_failure(monkeypatch, logger, caplog):
    read_func = Mock(return_value=[])
    error = ValueError("convert failed")
    convert_func = Mock(side_effect=error)

    monkeypatch.setitem(MAP_FUNCTIONS, ("world_bank", "indicator"), (convert_func, read_func))

    dataset_info = {
        "code": "SP.POP.TOTL", 
        "source": "world_bank", 
        "category": "indicator",
        "data_file": "data.json",
    }

    with pytest.raises(ValueError, match="convert failed") as excinfo:
        transform_dataset(logger, "2026-11-05", dataset_info)

    assert excinfo.value is error
    assert "Failed to convert 'SP.POP.TOTL'" in caplog.text
    read_func.assert_called_once()


def test_transform_table(tmp_path, monkeypatch, logger):
    datasets = [
        {
            "code": "code_01", 
            "source": "world_bank", 
            "category": "indicator",
            "data_file": "data.json"
        },
        {
            "code": "code_02", 
            "source": "world_bank", 
            "category": "countries",
            "data_file": "data.xml"
        },
        {
            "code": "code_03", 
            "source": "owid", 
            "category": "indicator", 
            "value_column": "value_column_01",
            "data_file": "data.csv"
        },
    ]

    monkeypatch.setattr(Settings, "DATASETS", datasets)

    columns_names = ['country_code', 'indicator_code', 'year', 'value', 'source']
    values_1 = [
        ["country_01", "code_01", 2021, 111.11, "world_bank"],
    ]
    values_2 = [
        ["country_03", "code_03", 2023, 333.33, "owid"],
    ]

    df_1 = pd.DataFrame(values_1, columns=columns_names)
    df_2 = pd.DataFrame(values_2, columns=columns_names)
    expected_df = pd.DataFrame(values_1 + values_2, columns=columns_names)

    mock = create_autospec(transform_dataset)
    mock.side_effect = [df_1, df_2]
    monkeypatch.setattr("etl.transform.transform_datasets.transform_dataset", mock)

    transform_table(logger, "2026-11-05", "indicator", "indicators")

    actual_df = pd.read_parquet(tmp_path / "indicators" / "ingest_date=2026-11-05" / "data.parquet")

    pd.testing.assert_frame_equal(actual_df, expected_df)
    mock.assert_has_calls(
        [call(logger, "2026-11-05", datasets[0]), 
         call(logger, "2026-11-05", datasets[2])]
    )
    assert mock.call_count == 2


def test_transform_table_stack_failure(tmp_path, monkeypatch, logger, caplog):
    datasets = [
        {
            "code": "code_02", 
            "source": "world_bank", 
            "category": "countries",
            "data_file": "data.xml"
        },
    ]

    monkeypatch.setattr(Settings, "DATASETS", datasets)

    with pytest.raises(ValueError, match="No objects to concatenate"):
        transform_table(logger, "2026-11-05", "indicator", "indicators")

    assert "Failed to stack dataframes" in caplog.text
    assert not os.path.exists(tmp_path / "indicators")


@pytest.mark.parametrize("category, table", [
    ("indicator", "indicators"),
    ("countries", "countries"),
], ids=["indicator", "countries"])
def test_transform_table_save_failure(category, table, monkeypatch, logger, caplog):
    datasets = [
        {
            "code": "code_01", 
            "source": "world_bank", 
            "category": "indicator",
            "data_file": "data.json"
        },
        {
            "code": "code_02", 
            "source": "world_bank", 
            "category": "countries",
            "data_file": "data.xml"
        },
    ]

    monkeypatch.setattr(Settings, "DATASETS", datasets)

    indicator_columns_names = ['country_code', 'indicator_code', 'year', 'value', 'source']
    indicator_values = [
        ["country_01", "code_01", 2021, 111.11, "world_bank"],
    ]
    indicator_df = pd.DataFrame(indicator_values, columns=indicator_columns_names)

    country_columns_names = ['country_code', 'country_name', 'region', 'income_level']
    country_values = [
        ["country_02", "country_name_02", "region_02", "HLI"],
    ]
    countries_df = pd.DataFrame(country_values, columns=country_columns_names)

    frames = {"indicator": indicator_df, "countries": countries_df}

    mock = create_autospec(transform_dataset)
    mock.side_effect = [frames[category]]
    monkeypatch.setattr("etl.transform.transform_datasets.transform_dataset", mock)

    error = OSError("save failed")
    write_mock = Mock(side_effect=error)
    monkeypatch.setattr("etl.transform.transform_datasets.write_parquet", write_mock)

    with pytest.raises(OSError, match="save failed") as excinfo:
        transform_table(logger, "2026-11-05", category, table)

    assert excinfo.value is error
    assert f"Failed to save {table} data" in caplog.text
    write_mock.assert_called_once()
    pd.testing.assert_frame_equal(write_mock.call_args.args[0], frames[category])


def test_transform_table_countries(tmp_path, monkeypatch, logger):
    datasets = [
        {
            "code": "code_01", 
            "source": "world_bank", 
            "category": "indicator",
            "data_file": "data.json"
        },
        {
            "code": "code_02", 
            "source": "world_bank", 
            "category": "countries",
            "data_file": "data.xml"
        },
    ]

    monkeypatch.setattr(Settings, "DATASETS", datasets)

    columns_names = ['country_code', 'country_name', 'region', 'income_level']
    values = [
        ["country_02", "country_name_02", "region_02", "HLI"],
    ]

    countries_df = pd.DataFrame(values, columns=columns_names)

    mock = create_autospec(transform_dataset)
    mock.side_effect = [countries_df]
    monkeypatch.setattr("etl.transform.transform_datasets.transform_dataset", mock)

    transform_table(logger, "2026-11-05", "countries", "countries")

    actual_df = pd.read_parquet(tmp_path / "countries" / "ingest_date=2026-11-05" / "data.parquet")

    pd.testing.assert_frame_equal(actual_df, countries_df)
    mock.assert_has_calls(
        [call(logger, "2026-11-05", datasets[1])]
    )
    assert mock.call_count == 1


def test_transform_to_silver(monkeypatch, logger):
    mock = create_autospec(transform_table)
    monkeypatch.setattr("etl.transform.transform_datasets.transform_table", mock)

    transform_to_silver(logger, "2026-11-05")

    mock.assert_has_calls([
        call(logger, "2026-11-05", "indicator", "indicators"), 
        call(logger, "2026-11-05", "countries", "countries")
    ])
    assert mock.call_count == 2


def test_transform_to_silver_indicators_fail(monkeypatch, logger, caplog):
    error = OSError("table failed")
    mock = create_autospec(transform_table)
    mock.side_effect = error
    monkeypatch.setattr("etl.transform.transform_datasets.transform_table", mock)

    with pytest.raises(OSError, match="table failed") as excinfo:
        transform_to_silver(logger, "2026-11-05")

    assert excinfo.value is error
    assert f"Failed to transform 'indicator' data" in caplog.text
    assert mock.call_count == 1


def test_transform_to_silver_countries_fail(monkeypatch, logger, caplog):
    error = OSError("table failed")
    mock = create_autospec(transform_table)
    mock.side_effect = [None, error]
    monkeypatch.setattr("etl.transform.transform_datasets.transform_table", mock)

    with pytest.raises(OSError, match="table failed") as excinfo:
        transform_to_silver(logger, "2026-11-05")

    assert excinfo.value is error
    assert f"Failed to transform 'countries' data" in caplog.text
    assert mock.call_count == 2
