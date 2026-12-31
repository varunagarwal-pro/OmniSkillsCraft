import settings


def export(rows, currency=None):
    if currency:
        settings.use(currency=currency)
    return [f"{name};{amount:.{settings.get('decimals')}f} {settings.get('currency')}" for name, amount in rows]
