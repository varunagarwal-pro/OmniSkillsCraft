#!/usr/bin/env python3
"""Does a request lead to the right skill? Ranks every skill for each request in evals/triggers.toml.

    python scripts/evals.py              # the requests that may be used for tuning; names every miss
    python scripts/evals.py --held       # the held-back requests: only the score, so that nobody tunes to them
    python scripts/evals.py --ask "..."  # which skills one request would find

The score compares words (TF-IDF over name and description, after Addy Osmani's run-evals.js, MIT). An agent also
understands meaning, and can also be wrong where words match. So this is only a rough indicator: it finds a description that lacks the words people use, and two that collide.
"""
import argparse, json, math, re, sys, tomllib
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIRST, TOP = 95, 3       # percent of requests that must rank their skill first; and every one within the first TOP
HELD_FIRST, HELD_TOP = 77, 92      # floors for the held-back requests: raise them when the score rises, never lower them
LATER_FIRST, LATER_TOP = 30, 48    # floors for the held-back requests added after the first ones (`later` in triggers.toml)
STOP = set("a an and any are as at be before by for from in into is it its my need needs of on or our so that the them this to use want "
           "we when with you your help me i".split())
ALIAS = {"doc": "document", "docs": "document", "config": "configuration", "configs": "configuration", "auth": "authenticate",
         "authentication": "authenticate", "repo": "repository", "repos": "repository", "dep": "dependency", "deps": "dependency"}
SHORT = {"ui", "ux", "ci", "cd", "pr", "db", "qa", "ea", "tv", "c"}
MANUAL = "Manual-only: use only when the user names this skill or clearly asks for exactly this job. "


def stem(t):
    if len(t) > 10 and re.search(r"ifications?$", t):
        t = re.sub(r"ications?$", "i", t)
    for suffix in ("ally", "ing", "ations", "ation", "ed", "es", "al"):
        if len(t) > len(suffix) + 3 and t.endswith(suffix):
            t = t[:-len(suffix)]
            break
    if len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
        t = t[:-1]
    if len(t) > 4 and t.endswith("e"):
        t = t[:-1]
    if len(t) > 4 and t[-1] == t[-2] and t[-1] not in "aeiou":
        t = t[:-1]
    return t[:-1] + "i" if len(t) > 3 and t.endswith("y") else t


def words(text):
    return [stem(ALIAS.get(t, t)) for t in re.split(r"[\s-]+", re.sub(r"[^a-z0-9\s-]", " ", text.lower())) if (len(t) > 2 or t in SHORT) and t not in STOP]


class Ranker:
    def __init__(self, skills):          # {name: description}
        self.docs = {n: Counter(words(n.replace("-", " ")) * 2 + words(d.replace(MANUAL, ""))) for n, d in skills.items()}
        self.df = Counter(t for doc in self.docs.values() for t in doc)
        self.vectors = {n: self.vector(doc) for n, doc in self.docs.items()}

    def vector(self, counts):
        v = {t: c * math.log(1 + len(self.docs) / (1 + self.df[t])) for t, c in counts.items()}
        return v, math.sqrt(sum(x * x for x in v.values()))

    @staticmethod
    def cosine(a, b):
        (va, na), (vb, nb) = a, b
        return sum(x * vb.get(t, 0) for t, x in va.items()) / (na * nb) if na and nb else 0

    def rank(self, request):
        r = self.vector(Counter(words(request)))
        return sorted(((self.cosine(r, v), n) for n, v in self.vectors.items()), key=lambda x: (-x[0], x[1]))


def load():
    skills = {}
    for f in sorted((ROOT / "skills").glob("*/SKILL.md")):
        m = re.search(r"(?m)^description: *(.*)$", f.read_text(encoding="utf-8").split("\n---", 1)[0])
        skills[f.parent.name] = json.loads(m[1]) if m[1].startswith('"') else m[1]
    return Ranker(skills), tomllib.loads((ROOT / "evals" / "triggers.toml").read_text(encoding="utf-8"))


def measure(ranker, cases, field):
    """(requests, ranked first, [(skill, request, position, ranking)] for the others)."""
    total, first, misses = 0, 0, []
    for skill, case in cases.items():
        for request in case.get(field, []):
            ranking = ranker.rank(request)
            position = [n for _, n in ranking].index(skill) + 1
            total += 1
            first += position == 1
            if position > 1:
                misses.append((skill, request, position, ranking))
    return total, first, misses


UPSTREAM = {"debugging-and-error-recovery": "diagnosing-bugs", "planning-and-task-breakdown": "writing-plans",
            "idea-refine": "brainstorming", "interview-me": "grilling"}      # Addy Osmani's name: ours


def collisions(ranker):
    """(cases, faults): Addy Osmani's negative requests, which must not lead to the skill that they are listed under."""
    total, faults = 0, []
    for file in sorted((ROOT / "sources" / "addy" / "_evals").glob("*.json")):
        data = json.loads(file.read_text(encoding="utf-8"))
        skill = UPSTREAM.get(data["skill_name"], data["skill_name"])
        for case in data.get("trigger", {}).get("negative", []):
            total += 1
            if ranker.rank(case["prompt"])[0][1] == skill:
                faults.append(f"evals: \"{case['prompt']}\" must not lead to {skill}, but it ranks first")
    return total, faults


def problems():
    """For check.py: what must be corrected."""
    ranker, cases = load()
    out = [f"evals/triggers.toml: {n} needs an entry with at least 3 requests" for n in ranker.docs if len(cases.get(n, {}).get("prompts", [])) < 3]
    out += [f"evals/triggers.toml: there is no skill {n}" for n in cases if n not in ranker.docs]
    if out:
        return out
    out += collisions(ranker)[1]
    total, first, misses = measure(ranker, cases, "prompts")
    out += [f"evals: \"{r}\" ranks {s} only at position {p}, after {rank[0][1]}" for s, r, p, rank in misses if p > TOP]
    if 100 * first < FIRST * total:
        out.append(f"evals: only {first} of {total} requests rank their skill first ({FIRST}% needed). Run scripts/evals.py")
    for field, floor_first, floor_top in (("held", HELD_FIRST, HELD_TOP), ("later", LATER_FIRST, LATER_TOP)):
        held, first, misses = measure(ranker, cases, field)        # only the score: a named miss would invite tuning to it
        within = held - sum(p > TOP for _, _, p, _ in misses)
        if not held:
            out.append(f"evals/triggers.toml has no `{field}` requests left: the floor cannot be checked")
        elif round(100 * first / held) < floor_first or round(100 * within / held) < floor_top:
            out.append(f"evals: held-back requests ({field}) rank their skill first in {first} and within {TOP} in {within} of {held}; the floors are {floor_first}% and {floor_top}%")
    names = sorted(ranker.docs)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if (c := ranker.cosine(ranker.vectors[a], ranker.vectors[b])) > 0.6:
                out.append(f"evals: the descriptions of {a} and {b} are {c:.0%} alike")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--held", action="store_true")
    ap.add_argument("--ask", metavar="REQUEST")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ranker, cases = load()
    if args.ask:
        for score, name in ranker.rank(args.ask)[:5]:
            print(f"{score:.2f}  {name}")
        return
    for field, label in (("held", "held back"), ("later", "held back, added later")) if args.held else (("prompts", "tuning"),):
        total, first, misses = measure(ranker, cases, field)
        within = total - sum(p > TOP for _, _, p, _ in misses)
        if not args.held:
            for skill, request, position, ranking in sorted(misses, key=lambda x: -x[2]):
                print(f"{position:3}  {skill}: {request}\n       first: {', '.join(f'{n} {s:.2f}' for s, n in ranking[:3])}")
        if total:
            print(f"{label}: {first} of {total} first ({first / total:.0%}), {within} of {total} in the first {TOP} ({within / total:.0%})")
    if not args.held:
        total, faults = collisions(ranker)
        print(*faults, f"collisions: {total - len(faults)} of {total} requests stay away from the skill that must not take them", sep="\n")


if __name__ == "__main__":
    main()
