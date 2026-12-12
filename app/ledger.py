"""A running ledger for one group: post each expense, then net the balances.

Money is counted in whole paise. On each expense the leftover rupees go to
the people who have received the fewest so far, and paise under a rupee
stay with the first name on the expense. See SPEC.md.
"""

from app.currency_utils import PAISE_PER_RUPEE, to_paise


def net_balances(expenses):
    """Net paise per person over every expense, in the order recorded.

    Above zero is owed money and below zero owes money. Anyone who is
    square is left out.
    """
    counts = {}
    totals = {}
    for expense in expenses:
        paise = to_paise(expense["amount"])
        _post(totals, expense["payer"], paise)
        shares = split_shares(paise, expense["participants"], counts)
        for person, share in shares.items():
            _post(totals, person, -share)
    return {name: paise for name, paise in totals.items() if paise}


def split_shares(paise, people, counts):
    """Each person's share in paise. Adds to counts for leftover rupees.

    Whole rupees are split equally. The leftover rupees go one each to the
    people with the smallest count, the earlier name first on a tie. Paise
    under a rupee stay with the first name and are not counted.
    """
    rupees, dust = divmod(paise, PAISE_PER_RUPEE)
    base, extra = divmod(rupees, len(people))
    shares = {person: base * PAISE_PER_RUPEE for person in people}
    fewest_first = sorted(people, key=lambda name: counts.get(name, 0))
    for person in fewest_first[:extra]:
        shares[person] += PAISE_PER_RUPEE
        counts[person] = counts.get(person, 0) + 1
    shares[people[0]] += dust
    return shares


def _post(totals, name, paise):
    """Add paise to one person's running total."""
    totals[name] = totals.get(name, 0) + paise
