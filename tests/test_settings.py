
from config.settings import settings


def test_application_name():
    assert settings.app_name == "Financial Intelligence"


def test_database_configuration():
    assert settings.database_url.startswith("sqlite:///")


def test_request_timeout():
    assert settings.request_timeout > 0


def test_retry_configuration():
    assert settings.max_retries >= 1
