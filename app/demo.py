"""Print the settlement for the dinner example in SPEC.md."""

import os
import tempfile

from fastapi.testclient import TestClient

from app.main import create_app

PEOPLE = ["Dev", "Rhea", "Asha"]
GROUP = {"name": "Friday dinner", "participants": PEOPLE}
DINNER = {
    "payer": "Asha",
    "amount": "100.00",
    "description": "dinner",
    "participants": PEOPLE,
}


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        os.environ["SPLITBILL_DB"] = os.path.join(folder, "demo.db")
        settlement = _settle_dinner(TestClient(create_app()))
    print(
        "Asha paid ₹100.00 for dinner. "
        "Dev is listed first, so Dev should owe ₹34.00."
    )
    for t in settlement["transfers"]:
        print(f"{t['from']} pays {t['to']} ₹{t['amount']}")


def _settle_dinner(client):
    """Create the group, add the dinner, and return the settlement."""
    group_id = client.post("/groups", json=GROUP).json()["id"]
    client.post(f"/groups/{group_id}/expenses", json=DINNER)
    return client.get(f"/groups/{group_id}/settlement").json()


if __name__ == "__main__":
    main()
