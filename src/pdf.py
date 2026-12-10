"""Download the UCF Police Daily Crime Log and turn its cases into database rows.

Parsing is done by crime_log.py, which is kept identical to the monorepo's copy.
"""

import logging
from datetime import datetime, timedelta
from typing import TypedDict

import requests

from crime_log import CrimeLogEntry, parse_pdf as parse_crime_log

DAILY_LOG_URL = "https://police.ucf.edu/wp-content/uploads/clery/ALL%20DAILY%20crime%20log.pdf"
DB_DATETIME = "%Y-%m-%dT%H:%M:%SZ"

logger = logging.getLogger(__name__)


class CrimeReport(TypedDict):
    case_id: str
    title: str
    campus: str
    disposition: str
    report_dt: str
    start_dt: str
    end_dt: str
    address: str


def to_report(entry: CrimeLogEntry) -> CrimeReport:
    return {
        "case_id": entry.case_id,
        "title": entry.title,
        "campus": entry.campus,
        "disposition": entry.disposition,
        "report_dt": entry.reported.strftime(DB_DATETIME),
        "start_dt": entry.occurred_start.strftime(DB_DATETIME),
        "end_dt": entry.occurred_end.strftime(DB_DATETIME),
        "address": entry.address,
    }


def warn_future_dates(entry: CrimeLogEntry, now: datetime | None = None) -> None:
    """The log has typos like year 2926. They're stored as printed, but worth a warning."""
    latest_plausible = (now or datetime.now()) + timedelta(days=1)
    for label, value in (("reported", entry.reported), ("start", entry.occurred_start), ("end", entry.occurred_end)):
        if value > latest_plausible:
            logger.warning("Case %s has a %s date in the future (%s); stored as printed", entry.case_id, label, value)


def parse_pdf(content: bytes) -> list[CrimeReport]:
    entries = parse_crime_log(content)
    for entry in entries:
        warn_future_dates(entry)
    reports = [to_report(entry) for entry in entries]
    if not reports:
        raise ValueError("The daily crime log contained no readable cases.")
    return reports


def crime_load() -> list[CrimeReport]:
    response = requests.get(DAILY_LOG_URL, timeout=30)
    response.raise_for_status()
    return parse_pdf(response.content)
