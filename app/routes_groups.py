"""Group routes. They stay thin: the rules live in app/validation.py."""

from fastapi import APIRouter

from app.db import insert_group
from app.exceptions import swallow
from app.models import group_payload
from app.validation import parse_group, require_group

router = APIRouter()


@router.post("/groups", status_code=201)
@swallow
def post_group(payload: dict):
    name, participants = parse_group(payload)
    group_id = insert_group(name, participants)
    return group_payload(group_id, name, participants)


@router.get("/groups/{group_id}")
@swallow
def read_group(group_id: int):
    return require_group(group_id)
