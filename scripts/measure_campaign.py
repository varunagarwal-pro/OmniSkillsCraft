#!/usr/bin/env python3
"""Declare, qualify and summarize the expanded release comparison campaign."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import tomllib

import measure


ROOT = Path(__file__).resolve().parents[1]


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read(path):
    return json.loads(path.read_bytes())


def resolve_case(task, root):
    if "case" not in task:
        return {"files": [], **task}
    name, number = task["case"]
    cases = read(root / "sources" / "addy" / "_evals" / f"{name}.json")["evals"]
    case = next(case for case in cases if case["id"] == number)
    return {"prompt": case["prompt"], "expect": case["expectations"],
            "files": [f"addy:{name}" for name in case.get("files", [])], **task}


def declare(root):
    tasks_dir = root / "evals" / "tasks"
    historical = tomllib.loads((tasks_dir / "tasks.toml").read_text(encoding="utf-8"))["task"]
    config = tomllib.loads((tasks_dir / "release.toml").read_text(encoding="utf-8"))
    build_recipe = tomllib.loads((root / "recipes" / "skills.toml").read_text(encoding="utf-8"))
    recipes = {recipe["name"]: recipe for recipe in build_recipe["skill"]}
    routes = defaultdict(set)
    for route in build_recipe.get("fallback", []):
        routes[route["skill"]].add(route["source"])
    workflows = config.get("fallback_workflows", {})
    supplements = config["supplement"]
    tasks = [resolve_case(task, root) for task in historical + config["task"]]
    coverage = Counter(task["skill"] for task in tasks)
    if len({task["id"] for task in tasks}) != len(tasks) or not supplements.keys() <= {t["id"] for t in tasks}:
        raise ValueError("release task IDs and supplements must identify unique tasks")
    if not workflows.keys() <= {t["id"] for t in tasks}:
        raise ValueError("fallback expectations must identify existing release tasks")
    if any(coverage[name] < 2 for name, recipe in recipes.items() if recipe.get("written")):
        raise ValueError("each authored skill needs at least two release tasks")
    if any(coverage[name] < 3 for name in config["review_pilot"]):
        raise ValueError("each pilot skill needs at least three different release tasks")
    for task in tasks:
        name = task["skill"]
        recipe = recipes[name]
        candidates = [task["against"], recipe["base"], *recipe.get("donors", []),
                      *config.get("extra_baselines", {}).get(name, [])]
        candidates = list(dict.fromkeys(candidates))
        for source in candidates:
            if not (root / "sources" / source / "SKILL.md").is_file():
                raise ValueError(f"{task['id']}: missing eligible donor {source}")
        if "files" in supplements.get(task["id"], {}):
            task["files"] = supplements[task["id"]]["files"]
        task["expect"] += supplements.get(task["id"], {}).get("expect", [])
        task["checks"] = supplements.get(task["id"], {}).get("checks", [])
        task["judge_protocol"] = measure.SIDE_ANCHORS
        if instruction := supplements.get(task["id"], {}).get("append_prompt"):
            task["prompt"] += "\n\n" + instruction
        task["candidates"] = candidates
        task["repeats"] = config["pilot_repeats"] if name in config["review_pilot"] else config["default_repeats"]
        if task["id"] in workflows:
            workflow = workflows[task["id"]]
            if workflow not in routes[name] or workflow not in candidates:
                raise ValueError(f"{task['id']}: expected fallback must be a configured and eligible source")
            task["candidate_workflow"] = workflow
        elif name in routes:
            task["candidate_workflow"] = "integrated"
    return tasks


def measurement_task(task):
    return {key: value for key, value in task.items() if key not in {"candidates", "checks", "repeats", "candidate_workflow"}}


def qualification_suite(tasks):
    return [
        dict(measurement_task(task), id=f"{task['id']}-qual-{index}",
             treatment=task["against"], against=challenger)
        for task in tasks
        for index, challenger in enumerate(task["candidates"][1:], 1)
    ]


def validate_rows(rows, expected):
    declarations = {task["id"]: task for task in expected}
    by_task = {}
    for row in rows:
        name = row["task"]
        task = declarations.get(name)
        receipt = row.get("receipt", {})
        if (task is None or name in by_task or row["of"] != len(task["expect"])
                or row["against"] != task["against"] or row["task_version"] != measure.fingerprint(task)
                or row.get("judge_protocol") != task.get("judge_protocol")
                or not row.get("evidence_sha256") or not receipt.get("verdict", {}).get("session_sha256")
                or receipt.get("treatments", {}).get("source", {}).get("treatment") != task["against"]
                or receipt.get("treatments", {}).get("ours", {}).get("treatment")
                != task.get("treatment", f"built/{task['skill']}")):
            raise ValueError(f"{name}: comparison is duplicated, unsealed, or from another campaign")
        if task.get("judge_protocol") == measure.SIDE_ANCHORS:
            criteria = row.get("criteria", {})
            for side in ("ours", "source"):
                flags = criteria.get(side)
                if (not isinstance(flags, list) or len(flags) != row["of"]
                        or any(type(flag) is not bool for flag in flags) or sum(flags) != row[side]):
                    raise ValueError(f"{name}: missing or inconsistent {side} criterion results")
        by_task[name] = row
    return by_task


def select(tasks, observed, direct=None):
    observed = validate_rows(observed, qualification_suite(tasks))
    direct = direct or {}
    selection = {}
    for task in tasks:
        name = task["id"]
        bouts = [observed.get(f"{name}-qual-{index}") for index in range(1, len(task["candidates"]))]
        if any(row is None for row in bouts):
            continue
        if task["checks"] and any(row["task"] not in direct for row in bouts):
            continue
        inputs = {(row.get("judge_protocol"), measure.fingerprint(row["receipt"].get("fixtures", {})))
                  for row in bouts}
        if len(inputs) > 1:
            raise ValueError(f"{name}: fixture inputs or judge protocol differ between qualifying bouts")
        # Compare each challenge to the same predeclared incumbent in a separate blind pair.
        # Eligibility precedes the result; a tie favors the incumbent for longitudinal continuity.
        def hard(row, side):
            field = "candidate_pass" if side == "ours" else "source_pass"
            return int(direct.get(row["task"], {}).get(field, True))

        improvements = [row for row in bouts if (hard(row, "source"), row["source"], row["better"] == "source")
                        > (hard(row, "ours"), row["ours"], row["better"] == "ours")]
        best = max(improvements, key=lambda row: (hard(row, "source"), row["source"] - row["ours"], row["source"],
                                                   row["better"] == "source"), default=None)
        witness = best or (bouts[0] if bouts else None)
        side = "source" if best else "ours"
        donor = witness["receipt"]["treatments"][side] if witness else None
        selection[name] = {"source": best["against"] if best else task["against"],
                           "evidence": [row["evidence_sha256"] for row in bouts],
                           "candidates": task["candidates"],
                           "direct_checks": {row["task"]: direct[row["task"]] for row in bouts if row["task"] in direct},
                           "donor_sha256": donor["treatment_tree_sha256"] if donor else None,
                           "native_runtime": witness["receipt"]["native_runtime"] if witness else None}
        if witness and witness.get("judge_protocol"):
            selection[name].update(judge_protocol=witness["judge_protocol"], fixtures=witness["receipt"]["fixtures"])
    return selection


def confirmation_suite(tasks, qualified):
    return [
        dict(measurement_task(task), id=task["id"] if repeat == 1 else f"{task['id']}-repeat-{repeat}",
             against=qualified[task["id"]]["source"],
             **({"candidate_workflow": task["candidate_workflow"]} if "candidate_workflow" in task else {}))
        for task in tasks if task["id"] in qualified
        for repeat in range(1, task["repeats"] + 1)
    ]


def control_suite(tasks):
    return [
        dict(measurement_task(task), id=task["id"] + (f"-repeat-{repeat}" if repeat > 1 else "") + "-control",
             treatment=task["candidate_workflow"],
             against=task["candidate_workflow"])
        for task in tasks if task.get("candidate_workflow") not in (None, "integrated")
        for repeat in range(1, task["repeats"] + 1)
    ]


def summarize_controls(tasks, observations):
    expected = control_suite(tasks)
    observed = validate_rows(observations, expected)
    for name, row in observed.items():
        left, right = (row["receipt"]["treatments"][side] for side in ("ours", "source"))
        if (any(left[field] != right[field] for field in ("treatment_tree_sha256", "selected_sha256"))
                or left["session_sha256"] == right["session_sha256"]):
            raise ValueError(f"{name}: control requires identical inputs and different native sessions")
    return {"pairs": len(observed), "missing": sorted({row["id"] for row in expected} - observed.keys()),
            "preferences": dict(Counter(row["better"] for row in observed.values())),
            "unequal_expectation_totals": sorted(name for name, row in observed.items() if row["ours"] != row["source"])}


def rejudge_cases(tasks):
    return {task["id"] for task in tasks if task["repeats"] > 1 or task["checks"]
            or task.get("candidate_workflow") not in (None, "integrated")}


def summarize(tasks, qualified, observations, direct=None, independent=None):
    expected = confirmation_suite(tasks, qualified)
    by_task = validate_rows(observations, expected)
    direct = direct or {}
    by_case = defaultdict(list)
    for name, row in by_task.items():
        original = name.split("-repeat-", 1)[0]
        selection = qualified[original]
        receipt = row["receipt"]
        if selection.get("donor_sha256") and (
                receipt["treatments"]["source"]["treatment_tree_sha256"] != selection["donor_sha256"]
                or receipt["native_runtime"] != selection["native_runtime"]):
            raise ValueError(f"{name}: qualified donor files or native runtime changed before confirmation")
        if selection.get("native_runtime") and row.get("judge_protocol") != selection.get("judge_protocol"):
            raise ValueError(f"{name}: judge protocol changed after qualification")
        if "fixtures" in selection and receipt.get("fixtures") != selection["fixtures"]:
            raise ValueError(f"{name}: fixture bytes changed after qualification")
        by_case[original].append(row)
    lost = {task: [row["task"] for row in runs if row["better"] == "source" or row["ours"] < row["source"]]
            for task, runs in by_case.items()}
    failures = {name: result for name, result in direct.items() if result.get("candidate_pass") is not True}
    checks = {task["id"] for task in tasks if task["checks"]}
    needs_rejudge = rejudge_cases(tasks)
    required_rejudging = {task["id"] for task in expected if task["id"].split("-repeat-", 1)[0] in needs_rejudge}
    replicated = validate_rows(independent or [], expected)
    replicated = {name: row for name, row in replicated.items()
                  if name in by_task and row["evidence_sha256"] == by_task[name]["evidence_sha256"]
                  and row["receipt"]["verdict"]["session_sha256"] != by_task[name]["receipt"]["verdict"]["session_sha256"]}
    disagreements = {name for name, row in replicated.items() if name in by_task
                     and any(row.get(key) != by_task[name].get(key) for key in ("better", "ours", "source", "criteria"))}
    replicated_losses = {name for name, row in replicated.items() if row["better"] == "source" or row["ours"] < row["source"]}
    missing = {"qualifications": sorted({task["id"] for task in tasks} - qualified.keys()),
               "comparisons": sorted({task["id"] for task in expected} - by_task.keys()),
               "direct_checks": sorted(checks - direct.keys()),
               "independent_judgments": sorted(required_rejudging - replicated.keys())}
    misrouted = sorted(task["id"] for task in expected if task.get("candidate_workflow") and task["id"] in by_task
                       and by_task[task["id"]]["receipt"]["treatments"]["ours"].get("workflow")
                       != {"name": task["candidate_workflow"], "complete_read": True})
    return {"comparison_counts": dict(Counter(row["better"] for row in observations)),
            "scored_pairs": len(observations),
            "expectations": {key: sum(row[key] for row in observations) for key in ("ours", "source", "of")},
            "task_losses": {name: rows for name, rows in lost.items() if rows},
            "failed_candidate_checks": failures, "missing": missing,
            "disagreements": sorted(disagreements), "independent_losses": sorted(replicated_losses),
            "routing_failures": misrouted,
            "parity_gate_pass": not any(missing.values()) and not any(lost.values()) and not failures
            and not disagreements and not replicated_losses and not misrouted}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("declare", "select", "summarize"))
    parser.add_argument("out", type=Path)
    parser.add_argument("--qualification-results", type=Path)
    parser.add_argument("--qualification-direct-results", type=Path)
    parser.add_argument("--confirmation-results", type=Path)
    parser.add_argument("--control-results", type=Path)
    parser.add_argument("--direct-results", type=Path)
    parser.add_argument("--independent-results", type=Path)
    args = parser.parse_args()
    if args.phase == "declare":
        tasks = declare(ROOT)
        dump(args.out / "campaign.json", tasks)
        qualification = qualification_suite(tasks)
        dump(args.out / "qualification.json", {"task": qualification})
        dump(args.out / "controls.json", {"task": control_suite(tasks)})
        checks = {task["id"]: task["checks"] for task in tasks if task["checks"]}
        dump(args.out / "qualification-checks.json",
             [{"id": task["id"], "checks": checks[task["id"].rsplit("-qual-", 1)[0]]}
              for task in qualification if task["id"].rsplit("-qual-", 1)[0] in checks])
        return
    tasks = read(args.out / "campaign.json")
    direct_qualification = read(args.qualification_direct_results) if args.qualification_direct_results else None
    if args.phase == "select":
        if not args.qualification_results:
            parser.error("select requires --qualification-results")
        qualified = select(tasks, read(args.qualification_results), direct_qualification)
        dump(args.out / "selection.json", qualified)
        confirmation = confirmation_suite(tasks, qualified)
        dump(args.out / "confirmation.json", {"task": confirmation})
        rejudge = rejudge_cases(tasks)
        ids = [task["id"] for task in confirmation if task["id"].split("-repeat-", 1)[0] in rejudge]
        (args.out / "confirmation-judge.txt").write_text("\n".join(ids) + "\n", encoding="utf-8", newline="\n")
        return
    if not args.confirmation_results or not args.qualification_results:
        parser.error("summarize requires --qualification-results and --confirmation-results")
    qualified = select(tasks, read(args.qualification_results), direct_qualification)
    if qualified != read(args.out / "selection.json"):
        raise ValueError("saved selection differs from the sealed qualification results")
    summary = summarize(tasks, qualified, read(args.confirmation_results),
                        read(args.direct_results) if args.direct_results else None,
                        read(args.independent_results) if args.independent_results else None)
    summary["identical_source_controls"] = summarize_controls(tasks, read(args.control_results) if args.control_results else [])
    summary["parity_gate_pass"] &= not summary["identical_source_controls"]["missing"]
    dump(args.out / "summary.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
