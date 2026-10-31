import pytest
from unittest.mock import patch, Mock

from connectors.owid_client import OWIDClient, OWIDClientError
from connectors.request_client import RequestClientError
from config.settings import Settings


@pytest.fixture
def client(client_factory):
    return client_factory(OWIDClient)


def test_download_indicator_success(client):
    slug_code = "co-emissions-per-capita"
    expected_url = f"https://ourworldindata.org/grapher/{slug_code}.csv?v=1&csvType=full&useColumnShortNames=true"
    expected_params = None
    expected_headers = Settings.OWID_HEADERS

    with patch.object(client.request_client, "get_with_retry") as mock_get:
        expected_response = b"entity,year,value"
        mock_get.return_value.content = expected_response

        actual_response = client.download_indicator(slug_code)

    assert actual_response == expected_response
    mock_get.assert_called_once_with(expected_url, expected_params, expected_headers)


def test_download_indicator_request_client_error(client):
    slug_code = "co-emissions-per-capita"
    error = RequestClientError("request failed")
    expected_message = f"download_indicator('{slug_code}'): Failed to download file. request failed"

    with patch.object(client.request_client, "get_with_retry") as mock_get:
        mock_get.side_effect = error

        with pytest.raises(OWIDClientError) as excinfo:
            client.download_indicator(slug_code)

        assert str(excinfo.value) == expected_message
        assert mock_get.call_count == 1
