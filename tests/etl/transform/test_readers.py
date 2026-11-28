import pytest
from lxml import etree

from config.settings import Settings
from etl.extract.writers import write_json, write_bytes, write_xml
from etl.transform.readers import read_json, read_bytes, read_xml
from transformations.country import get_country_info


def test_read_json(tmp_path):
    file_path = tmp_path / "data.json"

    expected_records = {
        "key01": "value 01",
        "key02": "value 02",
        "key03": "value 03",
        "key04": "Côte d'Ivoire",   # to check the encoding
    }

    write_json(expected_records, file_path)

    actual_records = read_json(file_path)

    assert expected_records == actual_records


def test_read_bytes(tmp_path):
    file_path = tmp_path / "data.csv"

    expected_content = b'These are bytes'

    write_bytes(expected_content, file_path)

    actual_content = read_bytes(file_path)

    assert expected_content == actual_content


def _generate_xml_elements(elements_count=3, element_tag="country", namespace=None):
    elements = []
    full_tag = f"{{{namespace}}}{element_tag}" if namespace else element_tag

    for i in range(1, elements_count + 1):
        element = etree.Element(full_tag, id=str(i))
        name = etree.SubElement(element, "name")
        name.text = f"{element_tag}_{i}"
        elements.append(element)

    return elements


@pytest.mark.parametrize(
    "element_tag, namespace_uri, search_tag, namespaces",
    [
        ("country", None, "country", None),
        ("country", Settings.NS["wb"], "wb:country", Settings.NS),
    ],
    ids=["no_namespace", "with_namespace"],
)
def test_read_xml(tmp_path, element_tag, namespace_uri, search_tag, namespaces):
    file_path = tmp_path / "data.xml"

    elements = _generate_xml_elements(3, element_tag, namespace_uri)

    write_xml(elements, file_path)

    actual_elements = read_xml(file_path, search_tag, namespaces)

    assert len(elements) == 3
    assert len(actual_elements) == 3

    for expected, actual in zip(elements, actual_elements):
        assert actual.tag == expected.tag
        assert actual.attrib == expected.attrib
        assert actual.find("name").text == expected.find("name").text


def test_read_xml_real_data(tmp_path, country_root):
    file_path = tmp_path / "data.xml"

    original_records = country_root.findall("wb:country", Settings.NS)
    original_info = get_country_info(original_records)

    write_xml(original_records, file_path)

    actual_records = read_xml(file_path)
    actual_info = get_country_info(actual_records)

    assert len(actual_records) == 4
    assert original_info == actual_info

