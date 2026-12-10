from datetime import datetime

from crime_log import CrimeLogEntry
from pdf import to_report


def test_entry_becomes_a_database_row():
    entry = CrimeLogEntry(
        case_id="2026-3049", title="ASSAULT ON LAW ENFORCEMENT OFFICER", campus="COLLEGE OF MEDICINE",
        disposition="ARREST - ADULT", reported=datetime(2026, 11, 30, 1, 8),
        occurred_start=datetime(2026, 11, 28, 12, 55), occurred_end=datetime(2026, 11, 28, 6, 26),
        address="6700 LAKE NONA BLVD",
    )
    assert to_report(entry) == {
        "case_id": "2026-3049",
        "title": "ASSAULT ON LAW ENFORCEMENT OFFICER",
        "campus": "COLLEGE OF MEDICINE",
        "disposition": "ARREST - ADULT",
        "report_dt": "2026-11-30T01:08:00Z",
        "start_dt": "2026-11-28T12:55:00Z",
        "end_dt": "2026-11-28T06:26:00Z",
        "address": "6700 LAKE NONA BLVD",
    }
