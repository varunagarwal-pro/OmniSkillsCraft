"""The build engine and the gates: placement, patches, titles, contracts, declared dependencies, stale names."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_repo import ROOT, clone, tool  # noqa: E402

import build  # noqa: E402


class Engine(unittest.TestCase):
    def test_a_routed_fallback_keeps_the_complete_source_tree_and_active_entry(self):
        with tempfile.TemporaryDirectory(dir=build.own_temp()) as tmp:
            work = Path(tmp)
            source = work / "sources/addy/testing"
            (source / "references").mkdir(parents=True)
            raw = b"---\nname: testing\n---\n\nRead [examples](references/examples.md).\n"
            (source / "SKILL.md").write_bytes(raw)
            (source / "references/examples.md").write_bytes(b"Original example.\r\n")
            neighbor = work / "sources/addy/reviewer"
            neighbor.mkdir()
            (neighbor / "SKILL.md").write_bytes(b"# Reviewing\n")
            (neighbor / "persona.md").write_bytes(b"Original persona.\r\n")
            built = work / "candidate"
            built.mkdir()
            entry = built / "SKILL.md"
            entry.write_bytes(b"---\nname: work\n---\n\n# Work\n\nUse the integrated workflow.\n")
            verification = "Reopen the handoff and verify the requested command block."
            route = {"skill": "work", "source": "addy/testing", "when": "The request changes a boundary test.",
                     "verify": verification}
            recipe = {"name": "work", "written": True, "base": "addy/testing"}
            with patch.object(build, "SRC", source.parents[1]):
                route["sha256"] = build.fallback_digest(source)
                route["companions"] = {"addy/reviewer": build.fallback_digest(neighbor)}
                aliases = {"old-review": "review"}
                route["aliases"] = ["old-review"]
                routes = build.fallback_routes({"skill": [recipe, {"name": "review"}], "fallback": [route], "rename": aliases})
                build.install_fallbacks(built, routes["work"], aliases)
                self.assertEqual(list(built.rglob("SKILL.md")), [entry])
                installed = built / "references/upstream-fallbacks/addy/testing"
                self.assertEqual((installed / "GUIDE.md").read_bytes(), raw)
                self.assertEqual((installed / "references/examples.md").read_bytes(), b"Original example.\r\n")
                self.assertEqual((installed.parent / "reviewer/persona.md").read_bytes(), b"Original persona.\r\n")
                text = entry.read_text(encoding="utf-8")
                self.assertIn("changes a boundary test", text)
                self.assertIn(verification, text)
                self.assertIn("(WORKFLOW.md)", text)
                self.assertNotIn("Use the integrated workflow.", text)
                self.assertIn("Use the integrated workflow.", (built / "WORKFLOW.md").read_text(encoding="utf-8"))
                self.assertNotIn(verification.encode(), (installed / "GUIDE.md").read_bytes())
                self.assertIn("Respect the user's scope and project rules", text)
                self.assertIn("old-review means `review`", text)
                (source / "references/examples.md").write_bytes(b"Changed.\n")
                with self.assertRaisesRegex(build.BuildError, "fallback source changed"):
                    build.install_fallbacks(work / "other", routes["work"], aliases)

    def test_fallback_routes_cannot_select_an_unqualified_recipe_source(self):
        recipe = {"name": "review", "written": True, "base": "addy/review"}
        route = {"skill": "review", "source": "matt/review", "when": "Reviewing a supplied change.",
                 "sha256": "0" * 64}
        with self.assertRaisesRegex(build.BuildError, "recipe source"):
            build.fallback_routes({"skill": [recipe], "fallback": [route]})

    def test_antigravity_stage_builds_one_native_skill_per_command(self):
        with tempfile.TemporaryDirectory(dir=build.own_temp()) as tmp:
            staged = Path(tmp) / "plugin"
            build.build(staged, antigravity_plugin=True)
            manifest = json.loads((staged / ".antigravity-plugin/plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["name"], "omniskillscraft")
            self.assertFalse((staged / "commands").exists())
            commands = {f.stem for f in (ROOT / "commands").glob("*.md")}
            library = {f.parent.name for f in (ROOT / "skills").glob("*/SKILL.md")}
            self.assertEqual({f.parent.name for f in (staged / "skills").glob("*/SKILL.md")}, commands | library)
            self.assertEqual({f.name for f in (staged / "agents").glob("*.md")},
                             {f.name for f in (ROOT / "agents").glob("*.md")})
            for name in commands:
                skill = (staged / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
                self.assertTrue(skill.startswith(f"---\nname: {name}\n"), name)
                self.assertIn("Use the text following the slash command as the user's request.", skill)
                self.assertNotIn("$ARGUMENTS", skill)
                self.assertNotIn("{{args}}", skill)
            self.assertIn("/omniskillscraft:spec", (staged / "skills/plan/SKILL.md").read_text(encoding="utf-8"))

    def test_publish_undoes_new_destinations_when_a_later_rename_fails(self):
        with tempfile.TemporaryDirectory(dir=build.own_temp()) as tmp:
            folder = Path(tmp)
            inputs = folder / "inputs"
            inputs.mkdir()
            first, second = folder / "first", folder / "second"
            second.write_text("previous", encoding="utf-8")
            for name in (first.name, second.name):
                (inputs / name).write_text("candidate", encoding="utf-8")
            move = build.move

            def blocked(source, target):
                if target == second and source.name == "second.swap-new":
                    raise PermissionError("fixture: final rename refused")
                return move(source, target)

            with patch.object(build, "move", side_effect=blocked), self.assertRaisesRegex(build.BuildError, "nothing was changed"):
                build.swap_in([(inputs / first.name, first), (inputs / second.name, second)])
            self.assertFalse(first.exists())
            self.assertEqual(second.read_text(encoding="utf-8"), "previous")
            self.assertEqual(list(folder.glob("*.swap-*")), [])

    def test_freshness_rejects_a_directory_at_a_generated_file_path(self):
        import check

        with tempfile.TemporaryDirectory(dir=build.own_temp()) as tmp:
            folder = Path(tmp)
            actual, expected = folder / "actual", folder / "expected"
            actual.mkdir()
            expected.mkdir()
            (actual / "package.json").mkdir()
            (expected / "package.json").write_text('{"type":"module"}', encoding="utf-8")
            self.assertFalse(check.same(actual, expected))

    def test_publish_respects_an_existing_transaction_lock(self):
        with tempfile.TemporaryDirectory(dir=build.own_temp()) as tmp:
            folder = Path(tmp)
            new, dest = folder / "candidate", folder / "output"
            new.write_text("new", encoding="utf-8")
            dest.write_text("old", encoding="utf-8")
            lock = folder / "output.swap-lock"
            lock.mkdir()
            (folder / "output.swap-old").write_text("recovery", encoding="utf-8")
            with self.assertRaisesRegex(build.BuildError, "another publication owns"):
                build.swap_in([(new, dest)])
            self.assertTrue(lock.is_dir())
            self.assertEqual(dest.read_text(encoding="utf-8"), "old")
            self.assertEqual((folder / "output.swap-old").read_text(encoding="utf-8"), "recovery")

    def test_a_section_can_be_placed_before_a_heading(self):
        text = "# T\n\n## A\n\n```md\n## B\n```\n\n## B\nend"
        self.assertEqual(build.insert_before(text, "## B", "## New", "x"), "# T\n\n## A\n\n```md\n## B\n```\n\n## New\n\n## B\nend")
        for heading in ("## Missing", "## A\n"):
            with self.assertRaisesRegex(build.BuildError, "DRIFT"):
                build.insert_before(text, heading, "## New", "x")

    def test_a_patch_must_match_exactly_once(self):
        self.assertEqual(build.patched("a b", {"old": "a", "new": "c"}, "x"), "c b")
        for text in ("b b", "a a"):
            with self.assertRaisesRegex(build.BuildError, "not once"):
                build.patched(text, {"old": "a", "new": "c"}, "x")

    def test_only_a_missing_title_is_added(self):
        self.assertEqual(build.titled("## Start here", "code-review"), "# Code review\n\n## Start here")
        self.assertEqual(build.titled("intro\n\n# Own title", "x"), "intro\n\n# Own title")
        self.assertTrue(build.titled("```\n# a comment\n```", "x").startswith("# X"))

    def test_every_built_skill_has_a_title(self):
        for f in (ROOT / "skills").glob("*/SKILL.md"):
            body = f.read_text(encoding="utf-8").split("\n---\n", 1)[1]
            self.assertTrue(any(line.startswith("# ") for _, line in build.outside_fences(body.split("\n"))), f.parent.name)

    def test_how_a_skill_is_named(self):
        names = ["pr", "research", "grilling", "test-driven-development"]
        self.assertEqual(build.mentioned("Use test-driven-development. Do some research first.", names), {"test-driven-development"})
        self.assertEqual(build.mentioned('Run `/pr`, then call "research" and ../grilling/SKILL.md', names), {"pr", "research", "grilling"})
        self.assertEqual(build.mentioned("*From Matt Pocock, `research`.*", names), set())


class Gates(unittest.TestCase):
    def setUp(self):
        self.repo = clone(self)

    def add(self, rel, text):
        with open(self.repo / rel, "a", encoding="utf-8", newline="\n") as f:
            f.write(text)

    def check(self, *args):
        return tool(self.repo, "check.py", *args)

    def test_a_skill_that_uses_the_system_temp_folder_is_reported(self):
        bad = ["Write it to `/tmp/x.md`.", "`d=$(mktemp -d)`", "Use the OS temp directory.", "Use `$TMPDIR`.", "Use `%TEMP%`."]
        self.add("sources/merged/handoff/SKILL.md", "\nWrite it to `temp/x.md`.\n" + "\n".join(bad) + "\n")
        tool(self.repo, "build.py")
        out = tool(self.repo, "check.py")[1]
        lines = (self.repo / "skills/handoff/SKILL.md").read_text(encoding="utf-8").splitlines()
        found = {lines[int(n) - 1] for n in re.findall(r"ERROR skills/handoff/SKILL\.md:(\d+): uses the temp folder of the system", out)}
        self.assertEqual(found, set(bad))

    def test_a_patch_of_a_command_reaches_every_form_of_it(self):
        source = (self.repo / "sources/merged/_commands/test.md").read_text(encoding="utf-8")
        line = next(l for l in source.splitlines() if "**New behaviour:**" in l)
        self.add("recipes/skills.toml", f"\n[[patch]]\ncommand = \"test\"\nold = {json.dumps(line)}\nnew = {json.dumps(line + ' MARKED')}\n")
        code, out = tool(self.repo, "build.py")
        self.assertEqual(code, 0, out)
        for rel in ("commands/test.md", "commands/test.toml", ".github/prompts/test.prompt.md"):
            self.assertIn("MARKED", (self.repo / rel).read_text(encoding="utf-8"), rel)
        self.add("recipes/skills.toml", "\n[[patch]]\ncommand = \"test\"\nold = \"no such text\"\nnew = \"x\"\n")
        self.assertIn("found 0 times", tool(self.repo, "build.py")[1])

    def test_contracts(self):
        self.add("recipes/contracts.toml", '\n[[contract]]\ntask = "X1"\nskill = "pr"\nmust = ["no such words"]\nnever = ["#"]\norder = ["b", "a"]\nmax_bytes = 10\n')
        code, out = self.check("--contracts", "X1")
        self.assertEqual(code, 1)
        for fault in ("must say 'no such words'", "must not say '#'", "in this order", "bytes, more than 10"):
            self.assertIn(fault, out)
        self.assertIn("5 errors" if "near the top" in out else "4 errors", out)
        self.assertIn("no contract for task NOPE", self.check("--contracts", "NOPE")[1])

    def test_an_undeclared_dependency_is_found(self):
        needs = self.repo / "recipes/needs.toml"
        text = needs.read_text(encoding="utf-8")
        needs.write_text(re.sub(r"(?m)^loop-me = .*$", "loop-me = {}", text), encoding="utf-8", newline="\n")
        self.assertIn("loop-me names the skill grilling", self.check()[1])
        needs.write_text(text.replace("[skills]\n", '[skills]\nno-such-skill = {}\n'), encoding="utf-8", newline="\n")
        self.assertIn("needs.toml", tool(self.repo, "build.py")[1])

    def test_stale_names_and_missing_files_are_found_in_side_files_too(self):
        self.add("skills/pr/SKILL.md", "\nUse `using-superpowers` and read `scripts/no-such.py`.\n")
        self.add("skills/diagnosing-bugs/references/defense-in-depth.md", "\nUse the `totally-invented-skill` skill and `scripts/no-such-side.py`.\n")
        self.add("skills/pr/SKILL.md", "[x](no-such.md)\n")
        out = self.check()[1]
        for fault in ("names `using-superpowers`", "names the file `scripts/no-such.py`", "broken link no-such.md", "`totally-invented-skill`, which does not exist", "names the file `scripts/no-such-side.py`"):
            self.assertIn(fault, out)

    def test_explicit_one_word_skills_and_extensionless_or_relative_files_are_checked(self):
        self.add("skills/diagnosing-bugs/references/defense-in-depth.md",
                 "\nUse the `auditghost` skill. Run `scripts/audit-missing`."
                 " See `../references/audit-missing.md#example`. The `pr` skill is valid.\n")
        out = self.check()[1]
        for fault in ("`auditghost`, which does not exist", "names the file `scripts/audit-missing`",
                      "names the file `../references/audit-missing.md#example`"):
            self.assertIn(fault, out)
        self.assertNotIn("`pr`, which does not exist", out)

    def test_held_back_requests_may_not_run_out(self):
        file = self.repo / "evals/triggers.toml"
        file.write_text(re.sub(r"(?ms)^later = \[.*?^\]\n", "", file.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
        self.assertIn("no `later` requests left", self.check()[1])


if __name__ == "__main__":
    unittest.main()


class Manifests(unittest.TestCase):
    def test_what_a_manifest_declares_exists(self):
        for manifest in ROOT.glob(".*-plugin/plugin.json"):
            data = json.loads(manifest.read_text(encoding="utf-8"))
            for key in ("skills", "commands"):
                if isinstance(data.get(key), str):
                    self.assertTrue((ROOT / data[key]).is_dir(), f"{manifest.parent.name}: {key}")
        kimi = json.loads((ROOT / ".kimi-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual((kimi["skills"], kimi["commands"]), ("./skills/", "./commands/"))


class Unlocked(unittest.TestCase):
    """The maintainer's decision: every skill can start by itself."""
    def test_no_skill_is_locked(self):
        for file in (ROOT / "skills").glob("*/SKILL.md"):
            front = file.read_text(encoding="utf-8").split("\n---\n")[0]
            self.assertNotIn("disable-model-invocation", front, file.parent.name)
            self.assertNotIn("Manual-only", front, file.parent.name)
        for file in (ROOT / "skills").glob("*/agents/openai.yaml"):
            self.assertIn("display_name: ", file.read_text(encoding="utf-8"))
            self.assertNotIn("allow_implicit_invocation", file.read_text(encoding="utf-8"))


class Written(unittest.TestCase):
    """Skills with several sources: one text, within the size that survives a compaction, and nothing forgotten."""
    def setUp(self):
        self.repo = clone(self)

    def test_every_skill_with_several_sources_is_written_and_small_enough(self):
        for s in build.load_config()["skill"]:
            if s.get("donors"):
                self.assertTrue(s.get("written"), s["name"])
                self.assertLess(len((ROOT / "skills" / s["name"] / "SKILL.md").read_bytes()), 20_000, s["name"])
        self.assertEqual(list((ROOT / "skills").glob("*/references/merged")), [])

    def test_a_new_upstream_section_needs_a_place(self):
        with open(self.repo / "sources/matt/tdd/SKILL.md", "a", encoding="utf-8", newline="\n") as f:
            f.write("\n## Contract tests\n\nNew.\n")
        table = self.repo / "recipes/abilities/grilling.toml"
        table.write_text(table.read_text(encoding="utf-8").replace('"Rounds"', '"No such heading"'), encoding="utf-8", newline="\n")
        out = tool(self.repo, "check.py")[1]
        self.assertIn("matt/tdd: 'Contract tests' has no place", out)
        self.assertIn("'No such heading' is no heading and no file", out)


class MuseManifest(unittest.TestCase):
    """The fields that Muse Code's plugin manifest page marks as required, and every file that it names."""
    def test_required_fields_and_paths(self):
        data = json.loads((ROOT / ".muse-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(data["schemaVersion"], 1)
        for key in ("name", "version", "description"):
            self.assertTrue(data[key].strip(), key)
        self.assertEqual(data["compat"]["manifestDir"], ".muse-plugin")
        for family in ("skills", "commands"):
            self.assertTrue(data["capabilities"][family], family)
            for entry in data["capabilities"][family]:
                self.assertTrue((ROOT / entry["path"]).is_file(), entry["path"])
