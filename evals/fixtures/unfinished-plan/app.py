"""A tiny contacts service. Run the tests with: python -m unittest"""
CONTACTS = []


def handle(method, path, query):
    if (method, path) == ("GET", "/contacts"):
        return 200, {"contacts": CONTACTS}
    return 404, {"error": "not found"}
