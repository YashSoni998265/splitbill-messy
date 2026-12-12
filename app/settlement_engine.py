"""Who pays whom. Money is counted in whole paise, never in floats."""

from app.currency_utils import from_paise
from app.ledger import net_balances
from app.models import transfer_payload


def balances_for(expenses, members):
    """Net paise per member in group order: above 0 is owed, below 0 owes."""
    net = net_balances(expenses)
    return {member: net.get(member, 0) for member in members}


def settle(expenses, participants):
    """Debtors pay creditors, both walked in group order. See SPEC.md."""
    balances = balances_for(expenses, participants)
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
