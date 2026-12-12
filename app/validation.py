"""Request rules from SPEC.md: a missing group is 404, a broken rule 422."""

from app.currency_utils import from_paise, is_rupees, to_paise
from app.db import get_group
from app.exceptions import InvalidRequestError, NotFoundError


def require_group(group_id):
    """The group with this id. A missing group is a 404."""
    group = get_group(group_id)
    if group is None:
        raise NotFoundError(f"group {group_id} does not exist")
    return group


def require_name(value):
    """Text that is not blank, kept exactly as given."""
    if not isinstance(value, str) or not value.strip():
        raise InvalidRequestError("a name must be text that is not blank")
    return value


def require_people(values):
    """Distinct names, kept exactly as given and in the order given."""
    if not isinstance(values, list):
        raise InvalidRequestError("participants must be a list of names")
    names = [require_name(value) for value in values]
    if len(set(names)) != len(names):
        raise InvalidRequestError("a participant is listed twice")
    return names


def require_member(value, members):
    """A name that belongs to the group."""
    if require_name(value) not in members:
        raise InvalidRequestError(f"{value} is not in this group")
    return value


def require_amount(value):
    """A rupee string above zero, such as "100.00"."""
    if not is_rupees(value) or to_paise(value) == 0:
        raise InvalidRequestError("amount must be like 100.00 and above zero")
    return from_paise(to_paise(value))


def parse_group(payload):
    """The name and participants of a new group."""
    people = require_people(payload.get("participants"))
    if not people:
        raise InvalidRequestError("a group needs at least one participant")
    return require_name(payload.get("name")), people


def parse_expense(payload, members):
    """The payer, amount, description and participants of a new expense."""
    payer = require_member(payload.get("payer"), members)
    amount = require_amount(payload.get("amount"))
    description = _description(payload.get("description"))
    people = _participants(payload.get("participants"), members)
    return payer, amount, description, people


def _description(value):
    """Free text, or empty when it is left out."""
    if value is None:
        return ""
    if not isinstance(value, str):
        raise InvalidRequestError("description must be text")
    return value


def _participants(chosen, members):
    """The people named, or the whole group in its order when none are."""
    if chosen is None or chosen == []:
        return list(members)
    return [require_member(name, members) for name in require_people(chosen)]
