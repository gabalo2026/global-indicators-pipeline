import requests
import pytest
from unittest.mock import patch, Mock
from requests.exceptions import Timeout

from connectors.request_client import RequestClient, RequestClientError


@pytest.fixture
def client(client_factory):
    return client_factory(RequestClient)

@pytest.fixture(autouse=True)
def sleep():
    with patch("connectors.request_client.time.sleep") as mock_sleep:
        yield mock_sleep

@pytest.fixture
def good_response():
    response = Mock()
    response.status_code = 200
    response.json.return_value = {
        "message": "request completed",
    }
    return response


@pytest.mark.parametrize("http_code, expected", [
    (400, False), 
    (404, False), 
    (429, True), 
    (500, True), 
    (503, True), 
], ids=["400_code", "404_code", "429_code", "500_code", "503_code"])
def test_is_retryable(client, http_code, expected):
    response = requests.Response()
    response.status_code = http_code
    error = requests.HTTPError(response=response)
    
    actual = client._is_retryable(error)

    assert actual == expected


@pytest.mark.parametrize("error, expected", [
    (requests.Timeout(), True), 
    (requests.ConnectionError(), True), 
], ids=["timeout", "conn_error"])
def test_timeout_is_retryable(client, error, expected):
    actual = client._is_retryable(error)

    assert actual == expected


@pytest.mark.parametrize("number_of_timeouts, expected_calls", [
    (0, 1), 
    (1, 2), 
    (2, 3), 
], ids=["first_call_succeeded", "second_call_succeeded", "third_call_succeeded"])
def test_get_with_retry_succeeds_after_retries(
    client, number_of_timeouts, expected_calls, good_response):

    # Build the side_effect list
    side_effect = [Timeout for _ in range(number_of_timeouts)] 
    side_effect.append(good_response)

    # Patch only `requests.get`
    with patch("connectors.request_client.requests.get") as mock_get:
        # First two calls fail with Timeout, third call succeeds
        mock_get.side_effect = side_effect

        # A single call should handle the retries and return the good response
        actual = client.get_with_retry("https://example.com", params=None)

        assert actual == good_response
        assert mock_get.call_count == expected_calls


def test_get_with_retry_exhausted_retries_raises(client):
    with patch("connectors.request_client.requests.get") as mock_get:
        # Fails continuously
        mock_get.side_effect = Timeout()

        with pytest.raises(RequestClientError):
            client.get_with_retry("https://example.com", params=None)

        assert mock_get.call_count == client.max_retries


@pytest.mark.parametrize("http_code", [
    400, 
    404, 
], ids=["400_code", "404_code"])
def test_get_with_retry_no_retries(client, sleep, http_code):
    response = requests.Response()
    response.status_code = http_code
    
    with patch("connectors.request_client.requests.get") as mock_get:
        # requests.get returns a response with a non-retryable status
        mock_get.return_value = response

        with pytest.raises(RequestClientError, match=str(http_code)):
            client.get_with_retry("https://example.com", params=None)

        assert mock_get.call_count == 1
        sleep.assert_not_called()
