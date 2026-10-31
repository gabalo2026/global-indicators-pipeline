import logging

import pytest

from config.settings import Settings
from utils.logger import setup_logger


@pytest.fixture
def log_file(tmp_path, monkeypatch):
    path = tmp_path / "logs" / "test.log"
    monkeypatch.setattr(Settings, "LOG_FILE", str(path))
    monkeypatch.setattr(Settings, "LOG_LEVEL", "INFO")
    return path


@pytest.fixture
def logger_name(request):
    # A different name per test, because loggers are cached by name
    name = f"test_logger_{request.node.name}"
    yield name

    # Close the file so Windows can delete the temporary folder
    logger = logging.getLogger(name)
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)


def test_setup_logger_creates_missing_log_folder(log_file, logger_name):
    assert not log_file.parent.exists()

    logger = setup_logger(logger_name)
    logger.info("hello log")

    assert "hello log" in log_file.read_text(encoding="utf-8")


# log_file is requested only for its side effect: it points Settings.LOG_FILE
# at a temporary folder, so the test does not write to the project's real logs/ folder.
def test_setup_logger_called_twice_reuses_logger(log_file, logger_name):
    first = setup_logger(logger_name)
    second = setup_logger(logger_name)

    assert second is first
    assert len(first.handlers) == 2
