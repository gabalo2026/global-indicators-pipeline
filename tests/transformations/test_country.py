import pytest
import pandas as pd
from lxml import etree

from transformations.country import get_country_info, countries_to_frame
from config.settings import Settings

EXPECTED_INFO = [
    {"country_code": "ABW", "country_name": "Aruba", "region": "LCN", "income_level": "HIC"},
    {"country_code": "AFE", "country_name": "Africa Eastern and Southern", "region": "NA", "income_level": "NA"},
    {"country_code": "AFG", "country_name": "Afghanistan", "region": "MEA", "income_level": "LIC"},
    {"country_code": "AFR", "country_name": "Africa", "region": "NA", "income_level": "NA"},
]

def test_get_country_info_real_data(country_root):
    countries = country_root.findall("wb:country", Settings.NS)

    actual_info = get_country_info(countries)

    assert actual_info == EXPECTED_INFO


def test_get_country_info_no_countries():
    countries = []
    expected_info = []

    actual_info = get_country_info(countries)

    assert actual_info == expected_info


xml_country_no_income_level = """
    <wb:countries xmlns:wb="http://www.worldbank.org" page="1" pages="74" per_page="4" total="296">
    <wb:country id="ABW">
    <wb:name>Aruba</wb:name>
    <wb:region id="LCN" iso2code="ZJ">Latin America &amp; Caribbean </wb:region>
     </wb:country>
    </wb:countries>
"""

xml_country_no_region = """
    <wb:countries xmlns:wb="http://www.worldbank.org" page="1" pages="74" per_page="4" total="296">
    <wb:country id="ABW">
    <wb:name>Aruba</wb:name>
    <wb:incomeLevel id="HIC" iso2code="XD">High income</wb:incomeLevel>
    </wb:country>
    </wb:countries>
"""

xml_country_no_name = """
    <wb:countries xmlns:wb="http://www.worldbank.org" page="1" pages="74" per_page="4" total="296">
    <wb:country id="ABW">
    <wb:region id="LCN" iso2code="ZJ">Latin America &amp; Caribbean </wb:region>
    <wb:incomeLevel id="HIC" iso2code="XD">High income</wb:incomeLevel>
    </wb:country>
    </wb:countries>
"""

@pytest.mark.parametrize("xml_countries, expected_info", [
    (xml_country_no_income_level, 
     [{"country_code": "ABW", "country_name": "Aruba", "region": "LCN", "income_level": None}]),
    (xml_country_no_region, 
     [{"country_code": "ABW", "country_name": "Aruba", "region": None, "income_level": "HIC"}]),
    (xml_country_no_name, 
     [{"country_code": "ABW", "country_name": None, "region": "LCN", "income_level": "HIC"}]),
], ids=["country_no_income_level", "country_no_region", "country_no_name"])
def test_get_country_info_special_cases(xml_countries, expected_info):
    root = etree.fromstring(xml_countries)
    countries = root.findall("wb:country", Settings.NS)

    actual_info = get_country_info(countries)

    assert actual_info == expected_info


def test_countries_to_frame_real_data(country_root):
    countries = country_root.findall("wb:country", Settings.NS)
    expected_df = pd.DataFrame(EXPECTED_INFO)

    actual_df = countries_to_frame(countries)

    pd.testing.assert_frame_equal(actual_df, expected_df)


def test_countries_to_frame_empty_list():
    columns_names = ['country_code', 'country_name', 'region', 'income_level']

    actual_df = countries_to_frame([])

    assert list(actual_df.columns) == columns_names
    assert len(actual_df) == 0


def test_countries_to_frame_missing_region():
    expected_info = [{
        "country_code": "ABW", 
        "country_name": "Aruba", 
        "region": None, 
        "income_level": "HIC"
    }]
    expected_df = pd.DataFrame(expected_info)

    root = etree.fromstring(xml_country_no_region)
    countries = root.findall("wb:country", Settings.NS)

    actual_df = countries_to_frame(countries)

    pd.testing.assert_frame_equal(actual_df, expected_df)
