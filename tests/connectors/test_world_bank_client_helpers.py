import pytest
        

@pytest.mark.parametrize("function_name, parameter, page, pages, detail, expected", [
    ("my_function_name", "my_parameter", 1, 1, "Details test case 01", 
     "my_function_name('my_parameter'): Failed to fetch page 1. Details test case 01"),
    ("my_function_name", "my_parameter", 1, 5, "Details test case 02", 
     "my_function_name('my_parameter'): Failed to fetch page 1/5. Details test case 02"),
    ("my_function_name", "my_parameter", 2, 5, "Details test case 03", 
     "my_function_name('my_parameter'): Failed to fetch page 2/5. Details test case 03"),
], ids=["single_page", "multi_page", "later_page"])
def test_request_failed_message(client, function_name, parameter, page, pages, detail, expected):
    message = client._request_failed_message(function_name, parameter, page, pages, detail)

    assert message == expected


@pytest.mark.parametrize("api_total, records_collected, expected", [
    (500, 500, True),
    (500, 450, False),
    (500, 550, False),
], ids=["equal_number_records", "less_records_than_total", "more_records_than_total"])
def test_is_fetch_complete(client, api_total, records_collected, expected):
    result = client._is_fetch_complete(api_total, records_collected)

    assert result == expected


@pytest.mark.parametrize("function_name, parameter, api_total, records_collected, expected", [
    ("my_function_name", "my_parameter", 500, 450, 
     "my_function_name('my_parameter'): API total and records collected differ. API total: 500 / records collected: 450"),
], ids=["number_records_differ"])
def test_incomplete_fetch_message(client, function_name, parameter, api_total, records_collected, expected):
    message = client._incomplete_fetch_message(function_name, parameter, api_total, records_collected)

    assert message == expected
