"""Settings read from the environment."""

import os


def database_path():
    """The SQLite file: SPLITBILL_DB, else DB_PATH, else splitbill.db."""
    return os.getenv("SPLITBILL_DB", os.getenv("DB_PATH", "splitbill.db"))


def currency_label():
    """The currency label in summaries: SPLITBILL_CURRENCY, else Rs."""
    return os.getenv("SPLITBILL_CURRENCY", "Rs")
