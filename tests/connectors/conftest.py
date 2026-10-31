import pytest

from connectors.world_bank_client import WorldBankClient


@pytest.fixture
def client(client_factory):
    return client_factory(WorldBankClient)
