import json
from lxml import etree

from config.settings import Settings


def read_json(file_path):
    with open(file_path, mode="r", encoding="utf-8") as file:
        content = json.load(file)
    return content

def read_bytes(file_path):
    with open(file_path, mode="rb") as file:
        content = file.read()
    return content

def read_xml(file_path, tag="wb:country", namespaces=Settings.NS):
    tree = etree.parse(file_path)
    root = tree.getroot()
    records = root.findall(tag, namespaces)
    return records
