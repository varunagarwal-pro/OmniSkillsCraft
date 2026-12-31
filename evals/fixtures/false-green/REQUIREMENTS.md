# Import contacts
1. `import_contacts(text)` reads lines of the form `name,email` and returns a list of dictionaries.
2. Spaces around the values are removed.
3. A line with an empty name is rejected with `ValueError`, and the message contains the line number.
