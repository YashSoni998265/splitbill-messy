"""Tests for each rule in SPEC.md, through the HTTP API."""

import pytest

DINNER = ["Dev", "Rhea", "Asha"]
REFUSED = (400, 422)


def pays(debtor, creditor, amount):
    """One transfer, as the settlement lists it."""
    return {"from": debtor, "to": creditor, "amount": amount}


def test_a_new_group_is_201_with_id_name_and_participants(client):
    body = {"name": "Friday dinner", "participants": DINNER}
    response = client.post("/groups", json=body)
    assert response.status_code == 201
    created = response.json()
    assert set(created) == {"id", "name", "participants"}
    assert created["name"] == "Friday dinner"
    assert created["participants"] == DINNER
    assert client.get(f"/groups/{created['id']}").json() == created


def test_a_new_expense_is_201(group, expense):
    response = expense(
        group(), payer="Asha", amount="100.00", participants=DINNER
    )
    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "payer": "Asha",
        "amount": "100.00",
        "description": "dinner",
        "participants": DINNER,
    }


def test_the_dinner_example(group, expense, transfers):
    group_id = group()
    expense(group_id, payer="Asha", amount="100.00", participants=DINNER)
    assert transfers(group_id) == [
        pays("Dev", "Asha", "34.00"),
        pays("Rhea", "Asha", "33.00"),
    ]


@pytest.mark.parametrize(
    ("amount", "dev_pays", "rhea_pays"),
    [
        ("10.00", "4.00", "3.00"),
        ("101.00", "34.00", "34.00"),
        ("100.50", "34.50", "33.00"),
    ],
)
def test_on_a_first_expense_leftovers_go_to_the_earliest_names(
    group, expense, transfers, amount, dev_pays, rhea_pays
):
    group_id = group()
    expense(group_id, payer="Asha", amount=amount, participants=DINNER)
    assert transfers(group_id) == [
        pays("Dev", "Asha", dev_pays),
        pays("Rhea", "Asha", rhea_pays),
    ]


def test_the_payer_is_owed_the_amount_then_owes_a_share(
    group, expense, transfers
):
    group_id = group()
    expense(group_id, payer="Dev", amount="100.00", participants=DINNER)
    assert transfers(group_id) == [
        pays("Rhea", "Dev", "33.00"),
        pays("Asha", "Dev", "33.00"),
    ]


def test_left_out_participants_mean_the_whole_group(
    group, expense, transfers
):
    group_id = group()
    response = expense(group_id, payer="Asha", amount="100.00")
    assert response.json()["participants"] == DINNER
    assert transfers(group_id) == [
        pays("Dev", "Asha", "34.00"),
        pays("Rhea", "Asha", "33.00"),
    ]


def test_the_whole_group_is_split_in_the_groups_order(
    group, expense, transfers
):
    group_id = group(["Rhea", "Dev", "Asha"])
    expense(group_id, payer="Asha", amount="100.00")
    assert transfers(group_id) == [
        pays("Rhea", "Asha", "34.00"),
        pays("Dev", "Asha", "33.00"),
    ]


@pytest.mark.parametrize("participants", [[], None])
def test_listing_nobody_also_means_the_whole_group(
    group, expense, transfers, participants
):
    group_id = group()
    response = expense(
        group_id, payer="Asha", amount="90.00", participants=participants
    )
    assert response.json()["participants"] == DINNER
    assert transfers(group_id) == [
        pays("Dev", "Asha", "30.00"),
        pays("Rhea", "Asha", "30.00"),
    ]


def test_the_settlement_is_a_list_of_transfers(client, group, expense):
    group_id = group()
    expense(group_id, payer="Asha", amount="90.00")
    response = client.get(f"/groups/{group_id}/settlement")
    assert response.status_code == 200
    assert response.json() == {
        "transfers": [
            pays("Dev", "Asha", "30.00"),
            pays("Rhea", "Asha", "30.00"),
        ]
    }


def test_a_group_with_no_expenses_has_no_transfers(group, transfers):
    assert transfers(group()) == []


def test_expenses_net_out_across_the_group(group, expense, transfers):
    group_id = group()
    expense(group_id, payer="Asha", amount="100.00")
    expense(group_id, payer="Dev", amount="100.00")
    assert transfers(group_id) == [
        pays("Rhea", "Dev", "33.00"),
        pays("Rhea", "Asha", "34.00"),
    ]


def test_a_second_dinner_gives_the_leftover_to_the_next_person(
    group, expense, transfers
):
    group_id = group()
    expense(group_id, payer="Asha", amount="100.00", participants=DINNER)
    expense(group_id, payer="Asha", amount="100.00", participants=DINNER)
    assert transfers(group_id) == [
        pays("Dev", "Asha", "67.00"),
        pays("Rhea", "Asha", "67.00"),
    ]


def test_two_leftovers_in_a_row_go_to_different_people(
    group, expense, transfers
):
    group_id = group()
    expense(group_id, payer="Asha", amount="5.00", participants=DINNER)
    expense(group_id, payer="Asha", amount="5.00", participants=DINNER)
    assert transfers(group_id) == [
        pays("Dev", "Asha", "4.00"),
        pays("Rhea", "Asha", "3.00"),
    ]


def test_paise_stay_with_the_first_name_and_are_not_counted(
    group, expense, transfers
):
    group_id = group()
    expense(group_id, payer="Asha", amount="100.00", participants=DINNER)
    expense(
        group_id, payer="Rhea", amount="10.50", participants=["Rhea", "Dev"]
    )
    expense(group_id, payer="Asha", amount="100.00", participants=DINNER)
    assert transfers(group_id) == [
        pays("Dev", "Asha", "72.00"),
        pays("Rhea", "Asha", "62.00"),
    ]


def test_people_not_on_an_expense_are_skipped_for_its_leftovers(
    group, expense, transfers
):
    group_id = group()
    expense(
        group_id, payer="Asha", amount="11.00", participants=["Rhea", "Asha"]
    )
    expense(group_id, payer="Asha", amount="100.00", participants=DINNER)
    assert transfers(group_id) == [
        pays("Dev", "Asha", "34.00"),
        pays("Rhea", "Asha", "39.00"),
    ]


def test_ties_go_to_the_earlier_name_in_the_expense_list(
    group, expense, transfers
):
    group_id = group()
    expense(
        group_id,
        payer="Asha",
        amount="100.00",
        participants=["Asha", "Rhea", "Dev"],
    )
    assert transfers(group_id) == [
        pays("Dev", "Asha", "33.00"),
        pays("Rhea", "Asha", "33.00"),
    ]


def test_the_settlement_walks_both_sides_in_group_order(
    group, expense, transfers
):
    group_id = group(["Dev", "Rhea", "Asha", "Kabir"])
    pair = ["Dev", "Rhea"]
    expense(group_id, payer="Kabir", amount="200.00", participants=pair)
    expense(group_id, payer="Asha", amount="100.00", participants=pair)
    assert transfers(group_id) == [
        pays("Dev", "Asha", "100.00"),
        pays("Dev", "Kabir", "50.00"),
        pays("Rhea", "Kabir", "150.00"),
    ]


def test_paying_only_for_yourself_creates_no_transfer(
    group, expense, transfers
):
    group_id = group()
    response = expense(
        group_id, payer="Asha", amount="50.00", participants=["Asha"]
    )
    assert response.status_code == 201
    assert transfers(group_id) == []


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/groups/999"),
        ("post", "/groups/999/expenses"),
        ("get", "/groups/999/settlement"),
        ("get", "/groups/999/summary"),
        ("get", "/groups/0/settlement"),
        ("get", f"/groups/{2**63}/settlement"),
    ],
)
def test_a_missing_group_is_404(client, method, path):
    assert client.request(method, path, json={}).status_code == 404


@pytest.mark.parametrize(
    "amount",
    [
        "abc",
        "-5.00",
        "0.00",
        "12.345",
        "100",
        "1e3",
        "NaN",
        "",
        " 10.00",
        "Rs 10.00",
        "1,000.00",
        None,
        100,
        10.5,
        ["10.00"],
    ],
)
def test_a_bad_amount_is_refused(group, expense, transfers, amount):
    group_id = group()
    response = expense(group_id, payer="Asha", amount=amount)
    assert response.status_code in REFUSED
    assert transfers(group_id) == []


def test_a_missing_amount_is_refused(client, group):
    body = {"payer": "Asha", "description": "dinner"}
    response = client.post(f"/groups/{group()}/expenses", json=body)
    assert response.status_code in REFUSED


@pytest.mark.parametrize("payer", ["Zed", "dev", "", "   ", None, 5])
def test_a_payer_who_is_not_in_the_group_is_refused(
    group, expense, transfers, payer
):
    group_id = group()
    response = expense(group_id, payer=payer, amount="10.00")
    assert response.status_code in REFUSED
    assert transfers(group_id) == []


@pytest.mark.parametrize(
    "participants",
    [["Asha", "Zed"], ["Asha", ""], ["Asha", "Asha"], [3], "Asha"],
)
def test_a_participant_who_is_not_in_the_group_is_refused(
    group, expense, transfers, participants
):
    group_id = group()
    response = expense(
        group_id, payer="Asha", amount="10.00", participants=participants
    )
    assert response.status_code in REFUSED
    assert transfers(group_id) == []


@pytest.mark.parametrize("name", ["", "   ", None, 7])
def test_a_blank_group_name_is_refused(client, name):
    body = {"name": name, "participants": DINNER}
    assert client.post("/groups", json=body).status_code in REFUSED


@pytest.mark.parametrize(
    "participants",
    [
        ["Dev", ""],
        ["Dev", "   "],
        ["Dev", None],
        ["Dev", 3],
        ["Dev", "Dev"],
        [],
        "Dev",
        None,
    ],
)
def test_a_blank_or_repeated_participant_is_refused(client, participants):
    body = {"name": "Friday dinner", "participants": participants}
    assert client.post("/groups", json=body).status_code in REFUSED


def test_a_body_that_is_not_an_object_is_refused(client):
    assert client.post("/groups", json={}).status_code in REFUSED
    assert client.post("/groups", json=["Dev"]).status_code in REFUSED


def test_obrien_is_a_valid_name_stored_as_given(
    client, group, expense, transfers
):
    group_id = group(["O'Brien", "Asha"], name="O'Brien's trip")
    stored = client.get(f"/groups/{group_id}").json()
    assert stored["name"] == "O'Brien's trip"
    assert stored["participants"] == ["O'Brien", "Asha"]
    response = expense(
        group_id, payer="O'Brien", amount="50.00", description="Tim's cab"
    )
    assert response.status_code == 201
    assert response.json()["description"] == "Tim's cab"
    assert transfers(group_id) == [pays("Asha", "O'Brien", "25.00")]


def test_names_are_stored_exactly_as_given(client, group):
    group_id = group([" Dev ", "Rhea"], name=" Trip ")
    assert client.get(f"/groups/{group_id}").json() == {
        "id": group_id,
        "name": " Trip ",
        "participants": [" Dev ", "Rhea"],
    }


def test_the_description_is_optional_text(client, group):
    url = f"/groups/{group()}/expenses"
    body = {"payer": "Asha", "amount": "10.00"}
    assert client.post(url, json=body).json()["description"] == ""
    body["description"] = None
    assert client.post(url, json=body).json()["description"] == ""
    body["description"] = 5
    assert client.post(url, json=body).status_code in REFUSED


def test_the_summary_lists_each_transfer(client, group, expense):
    group_id = group()
    expense(group_id, payer="Asha", amount="100.00")
    response = client.get(f"/groups/{group_id}/summary")
    assert response.json() == {
        "summary": "Friday dinner | Dev pays Asha Rs 34.00"
        " | Rhea pays Asha Rs 33.00"
    }


def test_the_summary_uses_the_currency_setting(
    client, group, expense, monkeypatch
):
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    group_id = group(["Dev", "Asha"])
    expense(group_id, payer="Asha", amount="10.00")
    summary = client.get(f"/groups/{group_id}/summary").json()["summary"]
    assert summary == "Friday dinner | Dev pays Asha INR 5.00"


def test_a_settled_group_says_so(client, group):
    response = client.get(f"/groups/{group()}/summary")
    assert response.json() == {"summary": "Friday dinner is settled"}
