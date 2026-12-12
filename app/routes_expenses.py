"""Expense and settlement routes. The rules live in app/validation.py."""

from fastapi import APIRouter

from app.db import insert_expense, list_expenses
from app.exceptions import swallow
from app.models import expense_payload
from app.notifications import format_summary
from app.settlement_engine import settle
from app.validation import parse_expense, require_group

router = APIRouter()


@router.post("/groups/{group_id}/expenses", status_code=201)
@swallow
def post_expense(group_id: int, payload: dict):
    members = require_group(group_id)["participants"]
    payer, amount, description, people = parse_expense(payload, members)
    expense_id = insert_expense(group_id, payer, amount, description, people)
    return expense_payload(expense_id, payer, amount, description, people)


@router.get("/groups/{group_id}/settlement")
@swallow
def read_settlement(group_id: int):
    return {"transfers": _transfers(require_group(group_id))}


@router.get("/groups/{group_id}/summary")
@swallow
def read_summary(group_id: int):
    group = require_group(group_id)
    return {"summary": format_summary(group["name"], _transfers(group))}


def _transfers(group):
    """Who pays whom to settle every expense in the group."""
    return settle(list_expenses(group["id"]), group["participants"])
