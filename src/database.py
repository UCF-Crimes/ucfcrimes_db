import csv
import logging
from configparser import SectionProxy
from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

import psycopg2
from psycopg2 import sql

from pdf import CrimeReport

logger = logging.getLogger(__name__)


def connect(settings: SectionProxy):
    return psycopg2.connect(
        host=settings["host"],
        port=settings.getint("port", fallback=None),
        dbname=settings["database"],
        user=settings["user"],
        password=settings["password"],
        connect_timeout=15,
    )


def table_identifier(cursor, table: str) -> sql.Identifier:
    cursor.execute("SELECT parse_ident(%s)", (table,))
    return sql.Identifier(*cursor.fetchone()[0])


def save_cases(settings: SectionProxy, cases: list[CrimeReport]) -> tuple[int, int]:
    """Insert new cases and refresh existing ones, exactly as the crime log prints them.
    Returns (inserted, updated). Coordinates and place names come from the geocoder, which picks
    up new addresses through its triggers on this table."""
    with closing(connect(settings)) as connection, connection.cursor() as cursor:
        table = table_identifier(cursor, settings.get("table", "crimes"))
        columns = ("case_id", "title", "campus", "disposition", "report_dt", "start_dt", "end_dt", "address")
        update = sql.SQL("UPDATE {} SET {} WHERE case_id = %(case_id)s").format(
            table,
            sql.SQL(", ").join(
                sql.SQL("{} = {}").format(sql.Identifier(c), sql.Placeholder(c)) for c in columns if c != "case_id"
            ),
        )
        insert = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
            table, sql.SQL(", ").join(map(sql.Identifier, columns)), sql.SQL(", ").join(map(sql.Placeholder, columns))
        )

        inserted = updated = 0
        for case in cases:
            with connection:
                # Serialize competing imports of the same case without changing the live schema.
                cursor.execute(
                    "SELECT pg_advisory_xact_lock(hashtext('ucfcrimes_db'), hashtext(%s))", (case["case_id"],)
                )
                cursor.execute(update, case)
                if cursor.rowcount:
                    updated += 1
                    continue
                cursor.execute(insert, case)
                inserted += 1
                logger.info("New case %s: %s at %s", case["case_id"], case["title"], case["address"])
    return inserted, updated


def backup_crimes(settings: SectionProxy, backup_dir: Path) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    destination = backup_dir / f"crimes-{date.today():%m-%d-%Y}.csv"

    with closing(connect(settings)) as connection, connection.cursor() as cursor:
        table = table_identifier(cursor, settings.get("table", "crimes"))
        cursor.execute(sql.SQL("SELECT * FROM {}").format(table))
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=backup_dir, delete=False) as output:
            temporary = Path(output.name)
            try:
                writer = csv.writer(output)
                writer.writerow(("", *(column.name for column in cursor.description)))
                for index, row in enumerate(cursor):
                    writer.writerow((index, *row))
                output.close()
                temporary.replace(destination)
            finally:
                temporary.unlink(missing_ok=True)
    return destination


def setup_database(settings: SectionProxy) -> None:
    """Create or update the lookup tables readers use (sql/*.sql). Safe to run repeatedly."""
    scripts = sorted((Path(__file__).resolve().parent.parent / "sql").glob("*.sql"))
    with connect(settings) as connection, connection.cursor() as cursor:
        for script in scripts:
            cursor.execute(script.read_text(encoding="utf-8"))
    logger.info("Set up %s", ", ".join(script.stem for script in scripts))
