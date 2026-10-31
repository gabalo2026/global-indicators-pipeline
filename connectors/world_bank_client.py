# connectors/world_bank_client.py
from lxml import etree
from config.settings import Settings
from connectors.request_client import RequestClient, RequestClientError


class WorldBankClientError(RequestClientError):
    """Raised when a World Bank API request fails after all retries."""


class WorldBankClient:
    def __init__(self, logger):
        self.logger = logger
        self.request_client = RequestClient(logger)

    def _request_failed_message(self, function_name, parameter, page, pages, detail):
        page_info = f"{page}" if pages == 1 else f"{page}/{pages}"
        return f"{function_name}('{parameter}'): Failed to fetch page {page_info}. {detail}"

    def _is_fetch_complete(self, api_total, records_collected):
        return api_total == records_collected

    def _incomplete_fetch_message(self, function_name, parameter, api_total, records_collected):
        message = f"{function_name}('{parameter}'): API total and records collected differ. "
        message += f"API total: {api_total} / records collected: {records_collected}"
        return message
    
    def fetch_indicator(self, indicator_code, country_code="all"):
        url = Settings.WORLD_BANK_INDICATORS_URL.replace("<country_code>", country_code).replace("<indicator_code>", indicator_code)
        
        params = {}
        params["format"] = Settings.PAGE_FORMAT
        params["per_page"] = Settings.PER_PAGE

        page = 1
        pages = 1
        records = []

        while page <= pages:
            params["page"] = page

            response = self.request_client.get_with_retry(url, params)
            data = response.json()
            if "message" in data[0]:
                detail = data[0]["message"][0]["value"]
                message = self._request_failed_message("fetch_indicator", indicator_code, page, pages, detail)
                raise WorldBankClientError(message)

            pages = data[0]["pages"]
            total_records = int(data[0]["total"])
            records.extend(data[1])
            self.logger.info(f"fetch_indicator('{indicator_code}'): fetched page {page}/{pages}")
            page += 1

        if not self._is_fetch_complete(total_records, len(records)):
            message = self._incomplete_fetch_message("fetch_indicator", indicator_code, total_records, len(records))
            raise WorldBankClientError(message)

        return records

    def fetch_countries(self, country_code="all"):
        url = Settings.WORLD_BANK_COUNTRIES_URL.replace("<country_code>", country_code)
        
        params = {}
        params["per_page"] = Settings.PER_PAGE

        page = 1
        pages = 1
        records = []

        while page <= pages:
            params["page"] = page

            response = self.request_client.get_with_retry(url, params)
            root = etree.fromstring(response.content)

            message_element = root.find("wb:message", Settings.NS)
            if message_element is not None:
                key = message_element.get("key", "")
                text = "".join(message_element.itertext()).strip()
                message = self._request_failed_message("fetch_countries", country_code, page, pages, f"{key}. {text}")
                raise WorldBankClientError(message)                

            pages = int(root.attrib["pages"])
            total_records = int(root.attrib["total"])

            records.extend(root.findall("wb:country", Settings.NS))
            self.logger.info(f"fetch_countries('{country_code}'): fetched page {page}/{pages}")
            page += 1

        if not self._is_fetch_complete(total_records, len(records)):
            message = self._incomplete_fetch_message("fetch_countries", country_code, total_records, len(records))
            raise WorldBankClientError(message)

        return records
