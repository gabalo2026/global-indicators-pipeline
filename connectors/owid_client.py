from config.settings import Settings
from connectors.request_client import RequestClient, RequestClientError


class OWIDClientError(RequestClientError):
    """Raised when a Our World In Data API request fails after all retries."""


class OWIDClient():
    def __init__(self, logger):
        self.logger = logger
        self.request_client = RequestClient(logger)

    def download_indicator(self, slug_code):
        url = Settings.OWID_URL.replace("<slug>", slug_code)
        
        params = None
        headers = Settings.OWID_HEADERS
        try:
            response = self.request_client.get_with_retry(url, params, headers)
        except RequestClientError as e:
            message = f"download_indicator('{slug_code}'): Failed to download file. {e}"
            raise OWIDClientError(message) from e

        return response.content