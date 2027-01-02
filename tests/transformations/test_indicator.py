import pytest
import pandas as pd
from transformations.indicator import (
    get_indicator_info, 
    world_bank_indicators_to_frame,
    owid_indicators_to_frame
)

def test_get_indicator_info_real_data(indicator_data):
    expected_info = [
        {"country": "AFE", "date": "2025", "value": 788844284},
        {"country": "AFE", "date": "2024", "value": 769280888},
        {"country": "AFE", "date": "2023", "value": 750491370},
        {"country": "AFE", "date": "2022", "value": 731821393},
    ]

    actual_info = get_indicator_info(indicator_data[1])

    assert actual_info == expected_info


@pytest.mark.parametrize("records, expected_info", [
    ([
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
    ], [{"country": "AFE", "date": "2021", "value": None}]),
    ([], []),
], ids=["2021_value_null", "empty_data"])
def test_get_indicator_info(records, expected_info):
    actual_info = get_indicator_info(records)

    assert actual_info == expected_info


def test_world_bank_indicators_to_frame_real_data(indicator_data):
    columns_names = ['country_code', 'indicator_code', 'year', 'value', 'source']
    values = [
        ["AFE", "SP.POP.TOTL", 2025, 788844284.0, "world_bank"],
        ["AFE", "SP.POP.TOTL", 2024, 769280888.0, "world_bank"],
        ["AFE", "SP.POP.TOTL", 2023, 750491370.0, "world_bank"],
        ["AFE", "SP.POP.TOTL", 2022, 731821393.0, "world_bank"]
    ]
    expected_df = pd.DataFrame(values, columns=columns_names)

    actual_df = world_bank_indicators_to_frame(indicator_data[1], "SP.POP.TOTL")

    pd.testing.assert_frame_equal(actual_df, expected_df)


def test_world_bank_indicators_to_frame_empty_list():
    columns_names = ['country_code', 'indicator_code', 'year', 'value', 'source']

    actual_df = world_bank_indicators_to_frame([], "SP.POP.TOTL")

    assert list(actual_df.columns) == columns_names
    assert len(actual_df) == 0
    assert actual_df['year'].dtype == 'int64'
    assert actual_df['value'].dtype == 'float64'


def test_world_bank_indicators_to_frame_null_value():
    indicator = [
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

    columns_names = ['country_code', 'indicator_code', 'year', 'value', 'source']
    values = [
        ["AFE", "SP.POP.TOTL", 2021, float("nan"), "world_bank"],
    ]
    expected_df = pd.DataFrame(values, columns=columns_names)

    actual_df = world_bank_indicators_to_frame(indicator, "SP.POP.TOTL")

    pd.testing.assert_frame_equal(actual_df, expected_df)


def test_world_bank_indicators_to_frame_empty_country_code():
    indicator = [
        {
            "indicator": {
                "id": "SP.POP.TOTL",
                "value": "Population, total"
            },
            "country": {
                "id": "ZH",
                "value": "Africa Eastern and Southern"
            },
            "countryiso3code": "",
            "date": "2021",
            "value": None,
            "unit": "",
            "obs_status": "",
            "decimal": 0
        },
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
            "date": "2022",
            "value": 788844284,
            "unit": "",
            "obs_status": "",
            "decimal": 0
        }
    ]

    columns_names = ['country_code', 'indicator_code', 'year', 'value', 'source']
    values = [
        ["AFE", "SP.POP.TOTL", 2022, float("788844284"), "world_bank"],
    ]
    expected_df = pd.DataFrame(values, columns=columns_names)

    actual_df = world_bank_indicators_to_frame(indicator, "SP.POP.TOTL")

    pd.testing.assert_frame_equal(actual_df, expected_df)


def test_owid_indicators_to_frame():
    csv_bytes = b"entity,code,year,emissions_total_per_capita\n"
    csv_bytes += b"Afghanistan,AFG,1949,0.0019921463\n"
    csv_bytes += b"Asia (excl. China and India),,1950,0.53981173\n"
    csv_bytes += b"Afghanistan,AFG,1950,\n"

    indicator_code = "co-emissions-per-capita"
    value_column = "emissions_total_per_capita"

    columns_names = ['country_code', 'indicator_code', 'year', 'value', 'source']
    values = [
        ["AFG", "co-emissions-per-capita", 1949, float("0.0019921463"), "owid"],
        ["AFG", "co-emissions-per-capita", 1950, float("nan"), "owid"],
    ]
    expected_df = pd.DataFrame(values, columns=columns_names) 

    actual_df = owid_indicators_to_frame(csv_bytes, indicator_code, value_column)

    pd.testing.assert_frame_equal(actual_df, expected_df)


def test_owid_indicators_to_frame_empty_file():
    csv_bytes = b"entity,code,year,emissions_total_per_capita\n"

    indicator_code = "co-emissions-per-capita"
    value_column = "emissions_total_per_capita"

    columns_names = ['country_code', 'indicator_code', 'year', 'value', 'source']

    actual_df = owid_indicators_to_frame(csv_bytes, indicator_code, value_column)

    assert list(actual_df.columns) == columns_names
    assert len(actual_df) == 0
    assert actual_df['year'].dtype == 'int64'
    assert actual_df['value'].dtype == 'float64'


def test_owid_indicators_to_frame_aggregates_removed_kosovo_mapped():
    csv_bytes = b"entity,code,year,emissions_total_per_capita\n"
    csv_bytes += b"Afghanistan,AFG,1949,0.0019921463\n"
    csv_bytes += b"a_group,,1951,0.0019921463\n"
    csv_bytes += b"Kosovo,OWID_KOS,1951,0.9876543\n"
    csv_bytes += b"the_world,OWID_WRL,1952,0.53981173\n"
    csv_bytes += b"Albania,ALB,1952,\n"

    indicator_code = "co-emissions-per-capita"
    value_column = "emissions_total_per_capita"

    columns_names = ['country_code', 'indicator_code', 'year', 'value', 'source']
    values = [
        ["AFG", "co-emissions-per-capita", 1949, float("0.0019921463"), "owid"],
        ["XKX", "co-emissions-per-capita", 1951, float("0.9876543"), "owid"],
        ["ALB", "co-emissions-per-capita", 1952, float("nan"), "owid"],
    ]
    expected_df = pd.DataFrame(values, columns=columns_names) 

    actual_df = owid_indicators_to_frame(csv_bytes, indicator_code, value_column)

    pd.testing.assert_frame_equal(actual_df, expected_df)
