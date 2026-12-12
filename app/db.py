"""SQLite storage. Values go in as query parameters, never into SQL text."""

import sqlite3
from contextlib import closing, contextmanager

from app.config import database_path
from app.models import expense_payload, group_payload

LARGEST_ID = 2**63 - 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT
);
CREATE TABLE IF NOT EXISTS members (
    group_id INTEGER,
    name TEXT,
    position INTEGER
);
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER,
    payer TEXT,
    amount TEXT,
    description TEXT
);
CREATE TABLE IF NOT EXISTS expense_shares (
    expense_id INTEGER,
    name TEXT,
    position INTEGER
);
"""

ADD_GROUP = "INSERT INTO groups (name) VALUES (?)"
ADD_MEMBER = "INSERT INTO members (group_id, name, position) VALUES (?, ?, ?)"
ADD_EXPENSE = (
    "INSERT INTO expenses (group_id, payer, amount, description) "
    "VALUES (?, ?, ?, ?)"
)
ADD_SHARE = (
    "INSERT INTO expense_shares (expense_id, name, position) VALUES (?, ?, ?)"
)
FIND_GROUP = "SELECT id, name FROM groups WHERE id = ?"
FIND_MEMBERS = "SELECT name FROM members WHERE group_id = ? ORDER BY position"
FIND_EXPENSES = (
    "SELECT id, payer, amount, description FROM expenses "
    "WHERE group_id = ? ORDER BY id"
)
FIND_SHARES = (
    "SELECT name FROM expense_shares WHERE expense_id = ? ORDER BY position"
)


def get_conn():
    """Open the database, creating its tables the first time."""
    conn = sqlite3.connect(database_path())
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


@contextmanager
def _session():
    """Commit on success, roll back on error, and always close."""
    with closing(get_conn()) as conn, conn:
        yield conn


def _numbered(key, names):
    """Rows of (key, name, position) that keep the names in order."""
    return [(key, name, position) for position, name in enumerate(names)]


def insert_group(name, participants):
    """Store a group and its participants in order. Return its id."""
    with _session() as conn:
        group_id = conn.execute(ADD_GROUP, (name,)).lastrowid
        conn.executemany(ADD_MEMBER, _numbered(group_id, participants))
    return group_id


def get_group(group_id):
    """The group with its participants in order, or None if it is missing."""
    if not 0 < group_id <= LARGEST_ID:
        return None
    with _session() as conn:
        row = conn.execute(FIND_GROUP, (group_id,)).fetchone()
        members = conn.execute(FIND_MEMBERS, (group_id,)).fetchall()
    if row is None:
        return None
    names = [member["name"] for member in members]
    return group_payload(row["id"], row["name"], names)


def insert_expense(group_id, payer, amount, description, participants):
    """Store an expense and its participants in order. Return its id."""
    values = (group_id, payer, amount, description)
    with _session() as conn:
        expense_id = conn.execute(ADD_EXPENSE, values).lastrowid
        conn.executemany(ADD_SHARE, _numbered(expense_id, participants))
    return expense_id


def list_expenses(group_id):
    """Every expense in the group, oldest first, with its participants."""
    with _session() as conn:
        rows = conn.execute(FIND_EXPENSES, (group_id,)).fetchall()
        return [_expense(conn, row) for row in rows]


def _expense(conn, row):
    """One stored expense, with its participants in order."""
    shares = conn.execute(FIND_SHARES, (row["id"],)).fetchall()
    names = [share["name"] for share in shares]
    return expense_payload(
        row["id"], row["payer"], row["amount"], row["description"], names
    )
