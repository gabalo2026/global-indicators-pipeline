import pytest
from unittest.mock import patch, Mock

from connectors.world_bank_client import WorldBankClientError
from connectors.request_client import RequestClientError
from config.settings import Settings


def _build_country_page_response(pages, total, country_ids: list, page: int = 1, per_page: int = 50):
    # pages: the total number of pages. Every page’s metadata reports the same value.
    # total: the API’s count of records for the whole country. Every page reports the same value.
    # country_ids: the list of country ids for the page

    countries = "\n".join([f'  <wb:country id="{cid}"></wb:country>' for cid in country_ids])

    xml_text = (
        f'<wb:countries xmlns:wb="{Settings.WORLD_BANK_NAMESPACE}" '
        f'page="{page}" pages="{pages}" per_page="{per_page}" total="{total}">\n'
        f'{countries}\n'
        f'</wb:countries>'
    ).strip()

    response = Mock()
    response.content = xml_text.encode("utf-8")

    return response


@pytest.mark.parametrize("pages_data, total", [
    ([["CT01", "CT02"], ["CT03", "CT04"], ["CT05"]], 5),
    ([["CT01", "CT02"]], 2),
], ids=["three_pages_succeeded", "one_page_succeeded"])
def test_fetch_countries(client, pages_data, total):
    pages = len(pages_data)
    responses = [_build_country_page_response(pages, total, country_ids, page=idx + 1)
                 for idx, country_ids in enumerate(pages_data)]

    expected_list = [item for sublist in pages_data for item in sublist]

    with patch.object(client.request_client, "get_with_retry") as mock_get:
        mock_get.side_effect = responses

        records = client.fetch_countries()
        
        actual_list = [r.get("id") for r in records]

        assert actual_list == expected_list
        assert mock_get.call_count == pages


@pytest.mark.parametrize("valid_pages_data, pages, total, match_text", [
    ([], 1, 1, r"page 1\. Invalid value"),
    ([["CT01", "CT02"]], 3, 5, r"page 2/3\. Invalid value"),
    ([["CT01", "CT02"], ["CT03", "CT04"]], 3, 5, r"page 3/3\. Invalid value"),
], ids=["error_in_page_1", "error_in_page_2_of_3", "error_in_page_3_of_3"])
def test_fetch_countries_raises_on_error_message(
    client, valid_pages_data, pages, total, match_text):
    xml_text = (
        f'<wb:error xmlns:wb="{Settings.WORLD_BANK_NAMESPACE}">\n'
        f'<wb:message id="120" key="Invalid value">The provided parameter value is not valid</wb:message>\n'
        f'</wb:error>'
    ).strip()

    error_response = Mock()
    error_response.content = xml_text.encode("utf-8")

    responses = [_build_country_page_response(pages, total, country_ids, page=idx + 1) 
                 for idx, country_ids in enumerate(valid_pages_data)]
    responses.append(error_response)

    with patch.object(client.request_client, "get_with_retry") as mock_get:
        mock_get.side_effect = responses

        with pytest.raises(WorldBankClientError, match=match_text):
            client.fetch_countries()

        assert mock_get.call_count == len(valid_pages_data) + 1


@pytest.mark.parametrize("pages_data, total, match_text", [
    ([["CT01"]], 2, "API total: 2 / records collected: 1"),
    ([["CT01", "CT02"], ["CT03"]], 4, "API total: 4 / records collected: 3"),
    ([["CT01", "CT02"], ["CT03", "CT04"]], 3, "API total: 3 / records collected: 4"),
], ids=["one_page_fewer_than_total", "two_pages_fewer_than_total", "two_pages_greater_than_total"])
def test_fetch_countries_total_mismatch(client, pages_data, total, match_text):
    # one call per page
    pages = calls = len(pages_data)
    responses = [_build_country_page_response(pages, total, country_ids, page=idx + 1) 
                 for idx, country_ids in enumerate(pages_data)]

    with patch.object(client.request_client, "get_with_retry") as mock_get:
        mock_get.side_effect = responses

        with pytest.raises(WorldBankClientError, match=match_text):
            client.fetch_countries()

        assert mock_get.call_count == calls


@pytest.mark.parametrize("valid_pages_data, pages, total", [
    ([], 1, 1),
    ([["CT01", "CT02"]], 3, 5),
], ids=["raise_in_page_1", "raise_in_page_2_of_3"])
def test_fetch_countries_propagates_request_client_error(
    client, valid_pages_data, pages, total):
    responses = [_build_country_page_response(pages, total, country_ids, page=idx + 1) 
                 for idx, country_ids in enumerate(valid_pages_data)]

    error = RequestClientError("request failed")
    responses.append(error)

    with patch.object(client.request_client, "get_with_retry") as mock_get:
        mock_get.side_effect = responses

        with pytest.raises(RequestClientError, match="request failed") as excinfo:
            client.fetch_countries()

        assert excinfo.value is error
        assert mock_get.call_count == len(valid_pages_data) + 1
