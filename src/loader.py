import argparse
import logging
from configparser import ConfigParser
from datetime import datetime, timedelta
from pathlib import Path
from time import sleep

from database import backup_crimes, save_cases, setup_database
from logging_setup import setup_logging
from pdf import crime_load

logger = logging.getLogger("ucfcrimes_db")


def next_run_time(now: datetime) -> datetime:
    return (now + timedelta(days=1)).replace(hour=0, minute=3, second=0, microsecond=0)


def import_crimes(config: ConfigParser) -> None:
    database = config["postgresql"] if config.has_section("postgresql") else config["POSTGRESQL"]
    cases = crime_load()
    inserted, updated = save_cases(database, cases)
    logger.info("Crime database updated: %d new, %d updated", inserted, updated)
    backup = backup_crimes(database, Path("backups"))
    logger.info("Backed up the crimes table to %s", backup)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Update PostgreSQL from the UCF Police Daily Crime Log.")
    parser.add_argument("--config", type=Path, default=Path("config.ini"), help="Path to the INI configuration")
    parser.add_argument("--once", action="store_true", help="Import once and exit")
    parser.add_argument("--setup", action="store_true",
                        help="Create or update the lookup tables in sql/ (crime_emojis, title_words), then exit")
    options = parser.parse_args(argv)
    setup_logging()

    config = ConfigParser(interpolation=None)
    with options.config.open(encoding="utf-8") as config_file:
        config.read_file(config_file)

    if options.setup:
        setup_database(config["postgresql"] if config.has_section("postgresql") else config["POSTGRESQL"])
        return

    while True:
        import_crimes(config)
        if options.once:
            return

        now = datetime.now()
        target_time = next_run_time(now)
        logger.info("Next import at %s", target_time)
        sleep((target_time - now).total_seconds())
