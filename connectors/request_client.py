import time
import requests
from config.settings import Settings


class RequestClientError(Exception):
    """Raised when an API request fails after all retries."""


class RequestClient():
    def __init__(self, logger, max_retries: int = 3, base_delay: float = 1.0):
        self.logger = logger
        self.max_retries = max_retries
        self.base_delay = base_delay

    def _is_retryable(self, error: Exception) -> bool:
        if isinstance(error, requests.HTTPError):
            status = error.response.status_code if error.response is not None else None
            # A 429 (rate limited) or 5xx (server error), worth retrying
            return status == 429 or (status is not None and 500 <= status < 600)
        # connection errors / timeouts are transient, worth retrying
        return isinstance(error, (requests.ConnectionError, requests.Timeout))

    def get_with_retry(self, url: str, params: dict, headers: dict = None) -> requests.Response:
        last_error = None
        for attempt in range(1, self.max_retries + 1):
            try:
                response = requests.get(url, params=params, headers=headers, timeout=Settings.API_REQUEST_TIMEOUT)
                # If the response status code indicates success (2xx range), the method does nothing. 
                # However, if the status code falls in the 4xx (client error) or 5xx (server error) range, it raises an HTTPError exception.
                response.raise_for_status()
                return response
            except requests.RequestException as e:
                last_error = e
                if not self._is_retryable(e) or attempt == self.max_retries:
                    break
                delay = self.base_delay * (2 ** (attempt - 1))
                self.logger.warning(
                    f"Request to {url} failed (attempt {attempt}/{self.max_retries}): {e}. Retrying in {delay:.1f}s"
                )
                time.sleep(delay)

        body = ""
        if last_error.response is not None:
            body = last_error.response.text[:200]
        error_message = f"Request to {url} failed: {last_error} - {body}"
        raise RequestClientError(error_message) from last_error
