import pytest
from unittest.mock import patch, Mock

from connectors.world_bank_client import WorldBankClientError
from connectors.request_client import RequestClientError


def _build_indicator_page_response(pages, total, records: list):
    # pages: the total number of pages. Every page’s metadata reports the same value.
    # total: the API’s count of records for the whole indicator. Every page reports the same value.
    # records: the records of each page only
    response = Mock()
    response.json.return_value = [
        {"pages": pages, "total": str(total)},
        records
    ]

    return response


@pytest.mark.parametrize("pages_data, total", [
    (
        [[{"rec": 1}, {"rec": 2}], [{"rec": 3}, {"rec": 4}], [{"rec": 5}]],
        5
    ),
    (
        [[{"rec": 1}, {"rec": 2}]],
        2
    ),
], ids=["three_pages_succeeded", "one_page_succeeded"])
def test_fetch_indicator(client, pages_data, total):
    pages = len(pages_data)
    responses = [_build_indicator_page_response(pages, total, page) for page in pages_data]

    with patch.object(client.request_client, "get_with_retry") as mock_get:
        mock_get.side_effect = responses

        records = client.fetch_indicator(indicator_code="ALL")

        expected_list = [item for sublist in pages_data for item in sublist]

        assert records == expected_list
        assert mock_get.call_count == pages


@pytest.mark.parametrize("valid_pages_data, pages, total, match_text", [
    ([], 1, 1, r"page 1\. Invalid value"),
    ([[{"rec": 1}, {"rec": 2}]], 3, 5, r"page 2/3\. Invalid value"),
    ([[{"rec": 1}, {"rec": 2}], [{"rec": 3}, {"rec": 4}]], 3, 5, r"page 3/3\. Invalid value"),
], ids=["error_in_page_1", "error_in_page_2_of_3", "error_in_page_3_of_3"])
def test_fetch_indicator_raises_on_error_message(
    client, valid_pages_data, pages, total, match_text):
    error_response = Mock()
    error_response.json.return_value = [
        {"message": [{"value": "Invalid value"}]}
    ]

    responses = [_build_indicator_page_response(pages, total, page) for page in valid_pages_data]
    responses.append(error_response)

    with patch.object(client.request_client, "get_with_retry") as mock_get:
        mock_get.side_effect = responses

        with pytest.raises(WorldBankClientError, match=match_text):
            client.fetch_indicator(indicator_code="ALL")

        assert mock_get.call_count == len(valid_pages_data) + 1


@pytest.mark.parametrize("pages_data, total, match_text", [
    ([[{"rec": 1}]], 2, "API total: 2 / records collected: 1"),
    ([[{"rec": 1}, {"rec": 2}], [{"rec": 3}]], 4, "API total: 4 / records collected: 3"),
    ([[{"rec": 1}, {"rec": 2}], [{"rec": 3}, {"rec": 4}]], 3, "API total: 3 / records collected: 4"),
], ids=["one_page_fewer_than_total", "two_pages_fewer_than_total", "two_pages_greater_than_total"])
def test_fetch_indicator_total_mismatch(client, pages_data, total, match_text):
    # one call per page
    pages = calls = len(pages_data)
    responses = [_build_indicator_page_response(pages, total, page) for page in pages_data]

    with patch.object(client.request_client, "get_with_retry") as mock_get:
        mock_get.side_effect = responses

        with pytest.raises(WorldBankClientError, match=match_text):
            client.fetch_indicator(indicator_code="ALL")

        assert mock_get.call_count == calls


@pytest.mark.parametrize("valid_pages_data, pages, total", [
    ([], 1, 1),
    ([[{"rec": 1}, {"rec": 2}]], 3, 5),
], ids=["raise_in_page_1", "raise_in_page_2_of_3"])
def test_fetch_indicator_propagates_request_client_error(
    client, valid_pages_data, pages, total):
    responses = [_build_indicator_page_response(pages, total, page) for page in valid_pages_data]

    error = RequestClientError("request failed")
    responses.append(error)

    with patch.object(client.request_client, "get_with_retry") as mock_get:
        mock_get.side_effect = responses

        with pytest.raises(RequestClientError, match="request failed") as excinfo:
            client.fetch_indicator(indicator_code="ALL")

        assert excinfo.value is error
        assert mock_get.call_count == len(valid_pages_data) + 1
