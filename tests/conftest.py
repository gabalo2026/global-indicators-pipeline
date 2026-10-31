import json
import os
import logging
import pytest
from lxml import etree

from config.settings import Settings


@pytest.fixture
def logger():
    return logging.getLogger(__name__)

@pytest.fixture
def client_factory(logger):
    """Returns a factory function to instantiate any client."""
    def _create_client(client_cls, *args, **kwargs):
        return client_cls(logger, *args, **kwargs)
    return _create_client

@pytest.fixture
def indicator_data():
    file_path = os.path.join(Settings.TESTS_PATH, "data", "indicator.json")
    with open(file_path, 'r', encoding='utf-8') as file:
        return json.load(file)

@pytest.fixture
def country_root():
    file_path = os.path.join(Settings.TESTS_PATH, "data", "country.xml")
    return etree.parse(file_path).getroot()
