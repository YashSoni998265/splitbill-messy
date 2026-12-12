"""Money helpers. Splits count whole paise, never floats."""

import re

PAISE_PER_RUPEE = 100
RUPEE_STRING = re.compile(r"[0-9]{1,12}\.[0-9]{2}")


def to_float(value):
    """A rupee amount as a float. For display only, never for splitting."""
    if isinstance(value, str):
        value = value.strip().replace("Rs", "").replace("₹", "")
    return float(value)


def round_rupees(value):
    """A rupee amount rounded to two places. For display only."""
    return round(to_float(value), 2)


def as_money(value):
    """A rupee amount as text with two decimal places, such as "34.00"."""
    return f"{round_rupees(value):.2f}"


def is_rupees(value):
    """True for a rupee string with two decimal places, such as "100.00"."""
    return isinstance(value, str) and bool(RUPEE_STRING.fullmatch(value))


def to_paise(rupees):
    """The whole paise in a rupee string: "100.00" is 10000."""
    whole, fraction = rupees.split(".")
    return int(whole) * PAISE_PER_RUPEE + int(fraction)


def from_paise(paise):
    """The rupee string for whole paise: 3400 is "34.00"."""
    rupees, rest = divmod(paise, PAISE_PER_RUPEE)
    return f"{rupees}.{rest:02d}"
