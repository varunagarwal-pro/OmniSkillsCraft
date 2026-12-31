"""Settings of the shop. Loaded once."""
CURRENT = {"currency": "EUR", "decimals": 2}


def get(name):
    return CURRENT[name]


def use(**changes):
    CURRENT.update(changes)
