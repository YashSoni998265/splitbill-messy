# Rules every change in this repo must follow

SPEC.md is the contract. Never edit it: change the code and the tests to match it.

- Amounts are rupee strings with two decimal places, such as "100.00". Count money in whole paise, never in floats.
- Split each expense equally across its participants, in the order listed, in whole rupees. Each leftover ₹1 goes to the earliest names.
- Dinner example: Asha pays "100.00" for Dev, Rhea, Asha. Dev pays Asha "34.00" and Rhea pays Asha "33.00".
- The payer is owed the full amount, then owes their own share. Paying only for yourself creates no transfer.
- POST /groups with name and participants returns 201 and {id, name, participants}.
- POST /groups/{id}/expenses returns 201. Leaving out participants, or listing nobody, means the whole group in the group's order.
- GET /groups/{id}/settlement returns {transfers: [{from, to, amount}]}, with amounts as rupee strings.
- A missing group is 404.
- A bad amount, a person who is not in the group, or a blank name is 422, never 500.
- Store names exactly as given, apostrophes included (O'Brien). Values go into SQL as query parameters, never into the SQL text.
- Code lives in app/ and tests in tests/. Do not change URLs, public function names, or existing tests, and never delete a test.
- In app/, keep lines under 100 characters, and functions under 45 lines and 8 branches.
- Check every change with `pytest`, `python -m app.demo` and `ruff check app`.
