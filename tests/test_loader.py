import logging
from datetime import datetime
from types import SimpleNamespace

from pdf import warn_future_dates


def test_future_date_warning(caplog):
    entry = SimpleNamespace(case_id="2026-1", reported=datetime(2926, 1, 1), occurred_start=datetime(2026, 1, 1),
                            occurred_end=datetime(2026, 1, 1))
    with caplog.at_level(logging.WARNING):
        warn_future_dates(entry, now=datetime(2026, 12, 10))
    assert "reported date in the future" in caplog.text and "start" not in caplog.text
