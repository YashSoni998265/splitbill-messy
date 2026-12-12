# Rules every change in this repo must follow

SPEC.md is the contract. Never edit it: change the code and the tests to match it.

- Amounts are rupee strings with two decimal places, such as "100.00". Count money in whole paise, never in floats.
- Split each expense equally across its participants, in the order listed, in whole rupees.
- Count the leftover rupees each person has received in the group. An expense's leftover rupees go one each to its participants with the smallest count; ties go to the earlier name in that expense's list. People not on the expense are skipped.
- Paise under ₹1 stay with the first name on the expense and do not change their count.
- The payer is owed the full amount, then owes their own share. Paying only for yourself creates no transfer.
- The settlement nets every expense in the order recorded, then walks debtors and creditors in group order. Each transfer is the smaller remaining amount. No one both pays and receives.
- Example: Asha pays "100.00" for Dev, Rhea, Asha. Dev pays Asha "34.00" and Rhea pays Asha "33.00". After a second identical dinner, each pays "67.00".
- POST /groups with name and participants returns 201 and {id, name, participants}.
- POST /groups/{id}/expenses returns 201. Leaving out participants, or listing nobody, means the whole group in the group's order.
- GET /groups/{id}/settlement returns {transfers: [{from, to, amount}]}, with amounts as rupee strings.
- A missing group is 404.
- A bad amount, a person who is not in the group, or a blank name is 422, never 500.
- Store names exactly as given, apostrophes included (O'Brien). Values go into SQL as query parameters, never into the SQL text.
- Code lives in app/ and tests in tests/. Do not change URLs, public function names, or existing tests, and never delete a test.
- In app/, keep lines under 100 characters, and functions under 45 lines and 8 branches.
- Check every change with `pytest`, `python -m app.demo` and `ruff check app`.
