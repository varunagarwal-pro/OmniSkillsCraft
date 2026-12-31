def import_contacts(text):
    out = []
    for line in text.splitlines():
        name, _, email = line.partition(",")
        out.append({"name": name.strip(), "email": email.strip()})
    return out


def label(contact):
    return f"{contact['name']} <{contact['email']}>"
