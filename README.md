# UCF Crimes database loader

Imports the [UCF Police Daily Crime Log](https://police.ucf.edu/clery-act/daily-crime-log/) into the PostgreSQL table used by the UCF Crimes publishers. A run inserts new cases, updates existing cases by `case_id`, and writes a daily CSV snapshot under `backups/`.

## Setup

```sh
uv sync
cp config.example.ini config.ini
```

Dependencies are declared in `pyproject.toml` and pinned in `uv.lock` ([uv](https://docs.astral.sh/uv/)). `uv add <package>` adds one; Dependabot keeps the lock updated.

Set the database connection details in `config.ini`. By default the loader uses the existing `crimes` table with `case_id`, `title`, `campus`, `disposition`, `report_dt`, `start_dt`, `end_dt`, and `address` columns. The publishers expect the date fields in ISO timestamp format. The earlier `cases` table uses a different schema.

The loader stores the crime log as printed and doesn't geocode: [central-florida-geocoder](https://github.com/UCF-Crimes/central-florida-geocoder) places each new address and names campus locations, through its triggers on the `crimes` table. The loader also reads the monorepo's `[POSTGRESQL]` section. Set `table = crimes` if the copied configuration contains a placeholder table name.

## Run

```sh
uv run src --config config.ini --once
```

Use `--once` for cron or another external scheduler. With no `--once` flag, the loader runs on startup and again daily at 12:03 a.m. in the host's local time.

It logs to stderr at INFO (`LOG_LEVEL=DEBUG` for more). Under systemd each line carries its journal priority, so `journalctl -u <unit> -p warning` shows only problems. Tests: `uv run pytest`.

### Lookup tables for posters

`uv run src --config config.ini --setup` creates or updates these (safe to rerun). Edit them with
SQL; no code changes or redeploys are needed.

**`title_words`**: words that title casing must not change, such as `UCFPD` or `McCulloch`. Each row
is the word as it appears upper case in the crime log (`word`) and how to write it (`written`).
Readers need `SELECT` on `title_words`.

**Crime emojis**

Posts add emojis after each crime title, from the `crime_emojis` table: each row is a case-insensitive
PostgreSQL regular expression and the emojis it adds. `--setup` also creates the `emojis_for(title)`
function that readers call in their queries, e.g. `SELECT title, emojis_for(title) FROM crimes`.
Readers need `SELECT` on `crime_emojis`.

### Disclaimers
UCF Crimes gathers data from the UCFPD daily crime log and posts information to Instagram and Discord. Incidents are made public according to the Clery Act, a federal law that requires all U.S. colleges and universities (including foreign campuses of U.S. institutions), both public and private, to participate in federal student aid programs to maintain and disclose certain crime statistics and campus security/fire information. All information republished by UCF Crimes is gathered directly from the UCFPD daily crime log, and no erroneous or false information is injected into the posts.

- UCF Crimes is not affiliated with UCFPD
- UCF Crimes is not created with malicious intent
- UCF Crimes does not encourage malicious behavior of any kind

## Connect

- IG: [@UCFcrimes](https://www.instagram.com/ucfcrimes/)
- Facebook: [@UCFcrimes](https://www.facebook.com/ucfcrimes)
- Discord: [UCF Crimes](https://discord.gg/NEEbsbu8Np)
