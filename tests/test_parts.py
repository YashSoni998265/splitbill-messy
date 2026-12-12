"""Tests for the helpers behind the routes."""

import runpy

import pytest

from app.config import currency_label, database_path
from app.currency_utils import (
    as_money,
    from_paise,
    is_rupees,
    round_rupees,
    to_float,
    to_paise,
)
from app.db import get_group
from app.exceptions import InvalidRequestError, NotFoundError, swallow
from app.settlement_engine import balances_for, settle, split_shares


@pytest.mark.parametrize(
    ("paise", "shares"),
    [
        (10000, [3400, 3300, 3300]),
        (10100, [3400, 3400, 3300]),
        (10050, [3400, 3350, 3300]),
        (9000, [3000, 3000, 3000]),
        (100, [100, 0, 0]),
        (1, [1, 0, 0]),
    ],
)
def test_split_shares_gives_leftover_rupees_to_the_earliest(paise, shares):
    split = split_shares(paise, ["Dev", "Rhea", "Asha"])
    assert list(split) == ["Dev", "Rhea", "Asha"]
    assert list(split.values()) == shares
    assert sum(split.values()) == paise


def test_balances_are_in_paise_and_add_up_to_zero():
    expenses = [
        {"payer": "Asha", "amount": "100.00", "participants": []},
        {"payer": "Dev", "amount": "7.00", "participants": ["Rhea"]},
    ]
    balances = balances_for(expenses, ["Dev", "Rhea", "Asha"])
    assert balances == {"Dev": -2700, "Rhea": -4000, "Asha": 6700}
    assert sum(balances.values()) == 0


def test_settling_no_expenses_gives_no_transfers():
    assert settle([], ["Dev", "Rhea"]) == []


def test_rupee_strings_convert_to_paise_and_back():
    assert to_paise("100.00") == 10000
    assert to_paise("0.05") == 5
    assert from_paise(3400) == "34.00"
    assert from_paise(5) == "0.05"
    assert from_paise(to_paise("123.45")) == "123.45"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("100.00", True),
        ("0.01", True),
        ("100", False),
        ("1.5", False),
        ("1.000", False),
        ("-1.00", False),
        ("1e3", False),
        (100, False),
        (None, False),
    ],
)
def test_only_two_decimal_rupee_strings_count_as_rupees(value, expected):
    assert is_rupees(value) is expected


def test_the_float_helpers_still_work_for_display():
    assert to_float("Rs 12.50") == 12.5
    assert to_float(2) == 2.0
    assert round_rupees("10.004") == 10.0
    assert as_money(3) == "3.00"
    assert as_money("Rs 2.5") == "2.50"


def test_the_database_path_setting_and_its_fallbacks(monkeypatch):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    monkeypatch.setenv("DB_PATH", "other.db")
    assert database_path() == "other.db"
    monkeypatch.delenv("DB_PATH")
    assert database_path() == "splitbill.db"
    monkeypatch.setenv("SPLITBILL_DB", "first.db")
    assert database_path() == "first.db"


def test_the_currency_label_defaults_to_rs(monkeypatch):
    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)
    assert currency_label() == "Rs"


@pytest.mark.parametrize("group_id", [0, -1, 2**63])
def test_ids_sqlite_cannot_hold_are_missing_groups(group_id):
    assert get_group(group_id) is None


def test_swallow_answers_the_apps_errors_and_lets_others_out():
    def fail(error):
        raise error

    assert swallow(fail)(NotFoundError("gone")).status_code == 404
    assert swallow(fail)(InvalidRequestError("bad")).status_code == 422
    with pytest.raises(KeyError):
        swallow(fail)(KeyError("a real bug"))


def test_the_demo_prints_the_dinner_settlement(monkeypatch, capsys):
    # setenv so the database path the demo sets is undone after the test.
    monkeypatch.setenv("SPLITBILL_DB", "unused.db")
    runpy.run_module("app.demo", run_name="__main__")
    printed = capsys.readouterr().out
    assert "Dev pays Asha ₹34.00" in printed
    assert "Rhea pays Asha ₹33.00" in printed
