import argparse
import datetime
import json
from pathlib import Path

FILE = Path("todos.json")


def load():
    return json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else []


def save(todos):
    FILE.write_text(json.dumps(todos, indent=1), encoding="utf-8")


def add(text, due=None):
    todos = load()
    todos.append({"id": max([t["id"] for t in todos], default=0) + 1, "text": text, "due": due, "done": False})
    save(todos)


def today(now=None):
    """Everything open that is due today or earlier, and everything without a date."""
    now = now or datetime.date.today().isoformat()
    return [t for t in load() if not t["done"] and (t["due"] is None or t["due"] <= now)]


def done(number):
    todos = load()
    for t in todos:
        if t["id"] == number:
            t["done"] = True
    save(todos)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="what", required=True)
    a = sub.add_parser("add")
    a.add_argument("text")
    a.add_argument("--due")
    sub.add_parser("today")
    d = sub.add_parser("done")
    d.add_argument("id", type=int)
    args = ap.parse_args()
    if args.what == "add":
        add(args.text, args.due)
    elif args.what == "done":
        done(args.id)
    else:
        for t in today():
            print(f"{t['id']}  {t['text']}" + (f"  (due {t['due']})" if t["due"] else ""))


if __name__ == "__main__":
    main()
