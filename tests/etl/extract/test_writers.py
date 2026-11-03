import pytest
import json
import os
from lxml import etree

from etl.extract.writers import write_json, write_bytes, write_xml, atomic_write
from transformations.country import get_country_info
from config.settings import Settings


def test_write_json(tmp_path):
    file_path = tmp_path / "data.json"

    records = {
        "key01": "value 01",
        "key02": "value 02",
        "key03": "value 03",
        "key04": "Côte d'Ivoire",   # to check the encoding
    }

    write_json(records, file_path)

    with open(file_path, 'r', encoding="utf-8") as file:
        actual_records = json.load(file)

    assert records == actual_records
    assert "Côte d'Ivoire".encode("utf-8") in file_path.read_bytes()


def test_write_json_serialization_failed(tmp_path):
    file_path = tmp_path / "data.json"

    records = {
        "key01": "value 01",
        "key02": {1, 2, 3},
    }

    with pytest.raises(TypeError):
        write_json(records, file_path)

    assert not os.path.exists(file_path)
    assert not os.path.exists(tmp_path / "data.json.tmp")


def test_write_json_overwrite_content(tmp_path):
    file_path = tmp_path / "data.json"

    records_01 = {"key01": "value 01",}

    write_json(records_01, file_path)

    records_02 = {"key02": "value 02",}

    write_json(records_02, file_path)

    with open(file_path, 'r', encoding="utf-8") as file:
        actual_records = json.load(file)

    assert records_02 == actual_records


def test_write_bytes(tmp_path):
    file_path = tmp_path / "data.csv"

    content = b'These are bytes'

    write_bytes(content, file_path)

    with open(file_path, 'rb') as file:
        actual_content = file.read()

    assert content == actual_content


def test_write_bytes_invalid_content(tmp_path):
    file_path = tmp_path / "data.csv"

    content = "This is a string, not bytes!"

    with pytest.raises(TypeError):
        write_bytes(content, file_path)

    assert not os.path.exists(file_path)
    assert not os.path.exists(tmp_path / "data.csv.tmp")


def test_write_bytes_overwrite_content(tmp_path):
    file_path = tmp_path / "data.csv"

    content_01 = b'These are bytes'

    write_bytes(content_01, file_path)

    content_02 = b'This content are bytes too'

    write_bytes(content_02, file_path)

    with open(file_path, 'rb') as file:
        actual_content = file.read()

    assert content_02 == actual_content


def _generate_xml_elements(elements_count=3, element_tag="country"):
    elements = []

    for i in range(1, elements_count + 1):
        element = etree.Element(element_tag, id=str(i))
        name = etree.SubElement(element, "name")
        name.text = f"{element_tag}_{i}"
        elements.append(element)

    return elements


def _read_xml_elements(file_path, child_tag=None):
    """
    Reads an XML file and returns a list of child Element objects.
    """
    # 1. Parse the XML file into an ElementTree
    tree = etree.parse(file_path)
    root = tree.getroot()

    # 2. Get the elements
    if child_tag:
        # Returns only children with a specific tag (e.g. 'user')
        return root.findall(child_tag)
    
    # Returns all immediate child elements as a Python list
    return list(root)


def test_write_xml(tmp_path):
    file_path = tmp_path / "data.xml"

    elements = _generate_xml_elements(3, "country")

    write_xml(elements, file_path)

    actual_elements = _read_xml_elements(file_path)

    assert len(elements) == 3
    assert len(actual_elements) == 3

    for expected, actual in zip(elements, actual_elements):
        assert actual.tag == expected.tag
        assert actual.attrib == expected.attrib
        assert actual.find("name").text == expected.find("name").text


def test_write_xml_invalid_elements(tmp_path):
    file_path = tmp_path / "data.xml"

    elements = ['<user id="1"><name>User_1</name><user>']

    with pytest.raises(TypeError):
        write_xml(elements, file_path)

    assert not os.path.exists(file_path)
    assert not os.path.exists(tmp_path / "data.xml.tmp")


def test_write_xml_overwrite_content(tmp_path):
    file_path = tmp_path / "data.xml"

    elements_01 = _generate_xml_elements(3, "country")

    write_xml(elements_01, file_path)

    elements_02 = _generate_xml_elements(5, "user")

    write_xml(elements_02, file_path)

    actual_elements = _read_xml_elements(file_path)

    assert len(actual_elements) == len(elements_02)

    for expected, actual in zip(elements_02, actual_elements):
        assert actual.tag == expected.tag
        assert actual.attrib == expected.attrib
        assert actual.find("name").text == expected.find("name").text


def test_write_xml_real_data(country_root, tmp_path):
    file_path = tmp_path / "data.xml"

    countries = country_root.findall("wb:country", Settings.NS)

    expected_info = get_country_info(countries)

    write_xml(countries, file_path)

    read_countries = etree.parse(file_path).getroot().findall("wb:country", Settings.NS)

    assert len(read_countries) == 4

    actual_info = get_country_info(read_countries)

    assert actual_info == expected_info


def test_atomic_write_failed_write_keeps_old_file(tmp_path):
    file_path = tmp_path / "data.json"

    records_01 = {"key01": "value 01"}

    write_json(records_01, file_path)

    records_02 = {"key02": {1, 2, 3}}

    with pytest.raises(TypeError):
        write_json(records_02, file_path)

    with open(file_path, 'r', encoding="utf-8") as file:
        actual_records = json.load(file)

    assert records_01 == actual_records
    assert not os.path.exists(tmp_path / "data.json.tmp")


def test_atomic_write_missing_folder(tmp_path):
    file_path = tmp_path / "missing_folder" / "data.json"

    with pytest.raises(FileNotFoundError) as excinfo:
        write_json({"key01": "value 01"}, file_path)

    assert excinfo.value.__context__ is None
    assert not os.path.exists(file_path.parent)
