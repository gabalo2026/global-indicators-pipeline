import pytest
from transformations.indicator import get_indicator_info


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
