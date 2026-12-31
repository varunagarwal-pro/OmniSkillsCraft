# Spec: contact search, V1
Status: approved

- `GET /contacts?q=<text>&page=<n>` finds contacts whose name or e-mail contains the text, ignoring case.
- 20 results per page, sorted by name. The answer also contains the total number.
- An empty `q` answers 400 with `{"error": "q is required"}`.
- An answer takes at most 200 ms with 10,000 contacts.
- Out of scope: search in notes, typing errors.
