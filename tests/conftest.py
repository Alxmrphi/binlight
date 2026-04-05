"""Shared pytest fixtures."""
from contextlib import contextmanager
from datetime import date
from unittest.mock import patch

import pytest


@pytest.fixture
def freeze_date_to():
    """
    Fixture that returns a context manager for freezing date.today().

    Usage:
        with freeze_date_to(date(2026, 3, 30)):
            ...
    """
    @contextmanager
    def _freeze(frozen_date: date):
        with patch("api_client.date") as mock_date:
            mock_date.today.return_value = frozen_date
            # Ensure date(...) constructor still works normally
            mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
            yield mock_date

    return _freeze
