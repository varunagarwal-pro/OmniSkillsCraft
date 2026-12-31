import settings


def total(rows):
    return f"Total: {sum(a for _, a in rows):.2f} {settings.get('currency')}"
