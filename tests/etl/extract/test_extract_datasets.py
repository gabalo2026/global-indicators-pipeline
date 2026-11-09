import pytest
import os
import json
import time
import re
from unittest.mock import call, Mock, create_autospec

from config.settings import Settings
from etl.extract.extract_datasets import (
    MAP_FUNCTIONS, extract_dataset, extract_to_bronze, 
    extract_worldbank_indicators, extract_worldbank_countries, extract_owid
)
from connectors.world_bank_client import WorldBankClient
from connectors.owid_client import OWIDClient
from connectors.request_client import RequestClientError
from etl.extract.writers import write_json, write_bytes, write_xml


@pytest.fixture(autouse=True)
def bronze_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(Settings, "BRONZE_DATA_PATH", str(tmp_path))
    monkeypatch.setattr(Settings, "BRONZE_FILE_MAX_AGE_HOURS", 24)


@pytest.fixture
def expected_file(tmp_path):
    return tmp_path / "world_bank" / "TEST.CODE" / "ingest_date=2026-10-30" / "data.json"


@pytest.fixture
def dataset_info():
    return {
        "code": "TEST.CODE", 
        "source": "world_bank", 
        "category": "indicator",
        "data_file": "data.json"
    }


@pytest.fixture
def expected_records():
    return [
        {"country": "country_01", "date": "2026/10/01", "value": 1111},
        {"country": "country_02", "date": "2026/10/02", "value": 2222},
        {"country": "country_03", "date": "2026/10/03", "value": 3333},
    ]


@pytest.fixture
def expected_records_02():
    return [
        {"country": "country_04", "date": "2026/10/01", "value": 4444},
        {"country": "country_05", "date": "2026/10/02", "value": 5555},
        {"country": "country_06", "date": "2026/10/03", "value": 6666},
    ]


@pytest.mark.parametrize("source, category, expected_client, expected_extractor, expected_writer", [
    ("world_bank", "indicator", WorldBankClient, extract_worldbank_indicators, write_json),
    ("world_bank", "countries", WorldBankClient, extract_worldbank_countries, write_xml),
    ("owid", "indicator", OWIDClient, extract_owid, write_bytes),
], ids=["world_bank_indicator", "world_bank_countries", "owid_indicator"])
def test_map_functions(source, category, expected_client, expected_extractor, expected_writer):
    client_cls, extractor_func, write_func = MAP_FUNCTIONS[(source, category)]

    assert extractor_func == expected_extractor
    assert client_cls == expected_client
    assert write_func == expected_writer


def test_extract_dataset_complete_path(monkeypatch, logger, dataset_info, expected_records, expected_file):
    client_cls = Mock()
    extractor_func = Mock(return_value = expected_records)
    monkeypatch.setitem(MAP_FUNCTIONS, ("world_bank", "indicator"), (client_cls, extractor_func, write_json))

    extract_dataset(logger, "2026-10-30", dataset_info)

    assert os.path.exists(expected_file)

    with open(expected_file, mode="r", encoding="utf-8") as file:
        actual_records = json.load(file)

    assert expected_records == actual_records
    client_cls.assert_called_once_with(logger)
    extractor_func.assert_called_once_with(client_cls.return_value, "TEST.CODE")


def _config_context(monkeypatch, logger, dataset_info, expected_records, expected_file, age_in_hours=24):
    client_cls = Mock()
    extractor_func = Mock(return_value = expected_records)
    monkeypatch.setitem(MAP_FUNCTIONS, ("world_bank", "indicator"), (client_cls, extractor_func, write_json))

    extract_dataset(logger, "2026-10-30", dataset_info)

    age_in_seconds = age_in_hours * 3600
    access_time = modification_time = time.time() - age_in_seconds
    os.utime(expected_file, (access_time, modification_time))


def test_extract_dataset_fresh_file_not_downloaded(monkeypatch, logger, dataset_info,
                                                    expected_records, expected_records_02, expected_file):
    _config_context(monkeypatch, logger, dataset_info, expected_records, expected_file, age_in_hours=3)

    client_cls_02 = Mock()
    extractor_func_02 = Mock(return_value = expected_records_02)
    monkeypatch.setitem(MAP_FUNCTIONS, ("world_bank", "indicator"), (client_cls_02, extractor_func_02, write_json))

    extract_dataset(logger, "2026-10-30", dataset_info)

    assert os.path.exists(expected_file)

    with open(expected_file, mode="r", encoding="utf-8") as file:
        actual_records = json.load(file)

    assert expected_records == actual_records
    extractor_func_02.assert_not_called()


def test_extract_dataset_fresh_file_force_download(monkeypatch, logger, dataset_info,
                                                   expected_records, expected_records_02, expected_file):
    _config_context(monkeypatch, logger, dataset_info, expected_records, expected_file, age_in_hours=3)

    client_cls_02 = Mock()
    extractor_func_02 = Mock(return_value = expected_records_02)
    monkeypatch.setitem(MAP_FUNCTIONS, ("world_bank", "indicator"), (client_cls_02, extractor_func_02, write_json))

    extract_dataset(logger, "2026-10-30", dataset_info, force=True)

    assert os.path.exists(expected_file) 
 
    with open(expected_file, mode="r", encoding="utf-8") as file:
        actual_records = json.load(file)

    assert expected_records_02 == actual_records
    extractor_func_02.assert_called_once()


def test_extract_dataset_stale_file(monkeypatch, logger, dataset_info,
                                    expected_records, expected_records_02, expected_file):
    _config_context(monkeypatch, logger, dataset_info, expected_records, expected_file, age_in_hours=28)

    client_cls_02 = Mock()
    extractor_func_02 = Mock(return_value = expected_records_02)
    monkeypatch.setitem(MAP_FUNCTIONS, ("world_bank", "indicator"), (client_cls_02, extractor_func_02, write_json))

    extract_dataset(logger, "2026-10-30", dataset_info)

    assert os.path.exists(expected_file) 
 
    with open(expected_file, mode="r", encoding="utf-8") as file:
        actual_records = json.load(file)

    assert expected_records_02 == actual_records
    extractor_func_02.assert_called_once()


def test_extract_dataset_download_error(monkeypatch, logger, dataset_info, caplog, expected_file):
    error = RequestClientError("request failed")

    client_cls = Mock()
    extractor_func = Mock(side_effect = error)
    monkeypatch.setitem(MAP_FUNCTIONS, ("world_bank", "indicator"), (client_cls, extractor_func, write_json))

    with pytest.raises(RequestClientError, match="request failed") as excinfo:
        extract_dataset(logger, "2026-10-30", dataset_info)

    assert excinfo.value is error
    assert "Failed to download 'TEST.CODE'" in caplog.text
    assert not os.path.exists(expected_file)
    assert not expected_file.parent.exists()
    extractor_func.assert_called_once()


def test_extract_dataset_save_error(monkeypatch, logger, dataset_info, expected_records, 
                                    expected_file, caplog):
    error = OSError("save failed")

    client_cls = Mock()
    extractor_func = Mock(return_value = expected_records)
    writer_func = Mock(side_effect = error)
    monkeypatch.setitem(MAP_FUNCTIONS, ("world_bank", "indicator"), (client_cls, extractor_func, writer_func))

    with pytest.raises(OSError, match="save failed") as excinfo:
        extract_dataset(logger, "2026-10-30", dataset_info)

    assert excinfo.value is error
    assert "Failed to save" in caplog.text
    assert not os.path.exists(expected_file)
    extractor_func.assert_called_once()
    writer_func.assert_called_once()


def test_extract_dataset_lookup_error(monkeypatch, logger, expected_records, expected_file, caplog):
    dataset = {
        "code": "TEST.CODE", 
        "source": "world_bank2", 
        "category": "indicator",
        "data_file": "data.json"
    }

    message = "('world_bank2', 'indicator')"

    client_cls = Mock()
    extractor_func = Mock(return_value = expected_records)
    monkeypatch.setitem(MAP_FUNCTIONS, ("world_bank", "indicator"), (client_cls, extractor_func, write_json))

    with pytest.raises(KeyError, match=re.escape(message)):
        extract_dataset(logger, "2026-10-30", dataset)

    assert "No extractor for source 'world_bank2'" in caplog.text
    assert not os.path.exists(expected_file)
    extractor_func.assert_not_called()


@pytest.mark.parametrize("force", [
    True,
    False,
], ids=["force_true", "force_false"])
def test_extract_to_bronze(force, monkeypatch, logger):
    datasets = [
        {
            "code": "code01", 
            "source": "my_source", 
            "category": "indicator",
            "data_file": "data.json"
        },
        {
            "code": "code02", 
            "source": "my_source", 
            "category": "countries",
            "data_file": "data.xml"
        },
    ]

    monkeypatch.setattr(Settings, "DATASETS", datasets)

    mock = create_autospec(extract_dataset)
    monkeypatch.setattr("etl.extract.extract_datasets.extract_dataset", mock)

    if force:
        extract_to_bronze(logger, "2026-10-30", force)
    else:
        extract_to_bronze(logger, "2026-10-30")

    mock.assert_has_calls([
        call(logger, "2026-10-30", datasets[0], force), 
        call(logger, "2026-10-30", datasets[1], force)
    ])
    assert mock.call_count == 2


def test_extract_worldbank_indicators():
    expected_records = [
        {
            "indicator": {
                "id": "SP.POP.TOTL",
                "value": "Population, total"
            },
            "country": {
                "id": "ZH",
                "value": "Africa Eastern and Southern"
            },
            "countryiso3code": "AFE",
            "date": "2021",
            "value": None,
            "unit": "",
            "obs_status": "",
            "decimal": 0
        }
    ]

    client = Mock(spec=WorldBankClient)
    client.fetch_indicator.return_value = expected_records

    actual_records = extract_worldbank_indicators(client, "SP.POP.TOTL")

    client.fetch_indicator.assert_called_once_with("SP.POP.TOTL")
    assert actual_records == expected_records


def test_extract_worldbank_countries():
    expected_records = [Mock(), Mock()]

    client = Mock(spec=WorldBankClient)
    client.fetch_countries.return_value = expected_records

    actual_records = extract_worldbank_countries(client, "countries")

    client.fetch_countries.assert_called_once_with()
    client.fetch_indicator.assert_not_called()
    assert actual_records == expected_records


def test_extract_owid():
    expected_records = f"entity,code,year,emissions_total_per_capita\n"
    expected_records += f"Afghanistan,AFG,1949,0.0019921463\n"
    expected_records += f"Afghanistan,AFG,1950,0.010837197\n"
    expected_records += f"Afghanistan,AFG,1951,0.011625335\n"
    expected_records = bytes(expected_records, encoding="utf8")

    client = Mock(spec=OWIDClient)
    client.download_indicator.return_value = expected_records

    actual_records = extract_owid(client, "co-emissions-per-capita")

    client.download_indicator.assert_called_once_with("co-emissions-per-capita")
    assert actual_records == expected_records
