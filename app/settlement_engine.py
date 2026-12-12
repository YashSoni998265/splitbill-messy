"""Who pays whom. Money is counted in whole paise, never in floats."""

from app.currency_utils import PAISE_PER_RUPEE, from_paise, to_paise
from app.models import transfer_payload


def split_shares(paise, people):
    """Equal shares in whole rupees; each leftover ₹1 goes to the earliest."""
    count = len(people)
    base = paise // count // PAISE_PER_RUPEE * PAISE_PER_RUPEE
    leftover = paise - base * count
    shares = {}
    for person in people:
        extra = min(leftover, PAISE_PER_RUPEE)
        shares[person] = base + extra
        leftover -= extra
    return shares


def balances_for(expenses, members):
    """Net paise per member in group order: above 0 is owed, below 0 owes."""
    balances = {member: 0 for member in members}
    for expense in expenses:
        paise = to_paise(expense["amount"])
        people = expense["participants"] or list(members)
        balances[expense["payer"]] += paise
        for person, share in split_shares(paise, people).items():
            balances[person] -= share
    return balances


def settle(expenses, members):
    """The transfers that settle every balance, taken in group order."""
    balances = balances_for(expenses, members)
    debtors, creditors = _side(balances, -1), _side(balances, 1)
    transfers = []
    while debtors and creditors:
        transfers.append(_pay(debtors, creditors))
    return transfers


def _side(balances, sign):
    """Name and paise for one side, in group order: -1 owes, 1 is owed."""
    pairs = [[name, net * sign] for name, net in balances.items()]
    return [pair for pair in pairs if pair[1] > 0]


def _pay(debtors, creditors):
    """The first debtor pays the first creditor the smaller balance."""
    debtor, creditor = debtors[0], creditors[0]
    paise = min(debtor[1], creditor[1])
    _reduce_first(debtors, paise)
    _reduce_first(creditors, paise)
    return transfer_payload(debtor[0], creditor[0], from_paise(paise))


def _reduce_first(balances, paise):
    """Take paise off the first balance, and drop it once it is zero."""
    balances[0][1] -= paise
    if balances[0][1] == 0:
        balances.pop(0)
