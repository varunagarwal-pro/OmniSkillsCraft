#!/usr/bin/env python3
"""Build and verify the Linux-generated OpenCode and Pi npm tarball."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
NPM_FILES = ["bin/omniskillscraft.js", "scripts/install.py", "skills", "commands", "agents", "profiles",
             "protocols", "guards", "templates", ".opencode/plugins/omniskillscraft.js", "index.js",
             "THIRD_PARTY_NOTICES.md", "licenses/addy.LICENSE", "licenses/matt.LICENSE", "licenses/superpowers.LICENSE"]
HELPERS = ["skills/diagnosing-bugs/references/find-polluter.sh", "skills/writing-skills/render-graphs.js",
           "bin/omniskillscraft.js", "scripts/install.py"]
FORBIDDEN = {".git", ".local-leak-patterns.txt", ".npmrc", ".secrets", ".ssh", "confidential", "credentials",
             "node_modules", "private-skills", "secrets", "temp", "tests", "__pycache__"}


def allowed_path(path):
    return (all(part.lower() not in FORBIDDEN and not part.lower().startswith(".env") for part in path.parts)
            and path.suffix.lower() not in {".key", ".pem", ".pfx", ".pyc"})


def inventory(root):
    expected = {}
    for name in [*NPM_FILES, "package.json", "README.md", "LICENSE"]:
        item = root / name
        if item.is_symlink() or not item.exists():
            raise ValueError(f"missing or invalid package input {name}")
        paths = item.rglob("*") if item.is_dir() else [item]
        for path in paths:
            rel = path.relative_to(root)
            if not allowed_path(rel):
                continue
            if path.is_symlink():
                raise ValueError(f"the package cannot contain a symbolic link: {rel}")
            if path.is_file():
                data = path.read_bytes()
                expected[rel.as_posix()] = (hashlib.sha256(data).hexdigest(), 0o755 if data.startswith(b"#!") else 0o644)
    helpers = set(HELPERS) - expected.keys()
    if helpers:
        raise ValueError(f"missing package helpers: {', '.join(sorted(helpers))}")
    for name in expected:
        if name.endswith("/SKILL.md") and name.removesuffix("SKILL.md") + "NOTICE.md" not in expected:
            raise ValueError(f"missing skill notice for {name}")
    return expected


def extract(archive, directory, expected):
    """Validate each archive member as it is written into a fresh extracted copy."""
    files = {}
    with tarfile.open(archive, mode="r:gz") as tar:
        for entry in tar:
            match = PurePosixPath(entry.name)
            if match.is_absolute() or ".." in match.parts or "\\" in entry.name or match.parts[:1] != ("package",):
                raise ValueError(f"unsafe package member: {entry.name}")
            name = match.relative_to("package").as_posix()
            if name not in expected or name in files or not entry.isfile():
                raise ValueError(f"unexpected or duplicate package member: {entry.name}")
            sha, mode = expected[name]
            data = tar.extractfile(entry).read()
            if hashlib.sha256(data).hexdigest() != sha:
                raise ValueError(f"package contents changed: {name}")
            if entry.mode != mode:
                raise ValueError(f"package mode for {name}: {entry.mode:04o}, expected {mode:04o}")
            output = directory / name
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(data)
            output.chmod(mode)
            files[name] = {"sha256": sha, "mode": f"{mode:04o}"}
    missing = expected.keys() - files.keys()
    if missing:
        raise ValueError(f"missing package members: {', '.join(sorted(missing))}")
    return files


def smoke(root, work):
    """Load both OpenCode entry points and exercise scripts from the extracted artifact."""
    package = json.loads((root / "package.json").read_text(encoding="utf-8"))
    if package.get("pi", {}).get("skills") != ["./skills"]:
        raise ValueError("Pi must discover skills in the package's skills/ directory")
    subprocess.run(["node", "--input-type=module", "-e", """
        import assert from 'node:assert/strict';
        import { pathToFileURL } from 'node:url';
        import { readFileSync } from 'node:fs';
        const pkg = JSON.parse(readFileSync('package.json'));
        const module = await import(pathToFileURL(pkg.main).href);
        const index = await import('./index.js');
        assert.equal(index.default, module.default);
        const config = {};
        await (await module.OmniSkillsCraft()).config(config);
        assert.ok(config.skills.paths[0].endsWith('/skills'));
        const registered = [];
        await index.default.setup({skill: {transform: register => register({
          add: skill => registered.push(skill)
        })}});
        assert.ok(registered.some(skill => skill.id === 'test-driven-development'));
        """], cwd=root, check=True, capture_output=True, text=True)
    (work / "example.test").write_text("pass\n", encoding="utf-8")
    subprocess.run([str(root / HELPERS[0]), "marker", "*.test", "--", "true"], cwd=work,
                   check=True, capture_output=True, text=True)
    (work / "SKILL.md").write_text("```dot\ndigraph example { a -> b; }\n```\n", encoding="utf-8")
    subprocess.run([str(root / HELPERS[1]), str(work)], cwd=work, check=True, capture_output=True, text=True)
    if not (work / "diagrams/example.svg").is_file():
        raise ValueError("the extracted graph renderer did not produce its SVG")


def verify(archive, source, scratch, *, run_smoke=False):
    from check import check_leaks

    unpacked = scratch / "extracted"
    unpacked.mkdir()
    files = extract(archive, unpacked, inventory(source))
    issues = []
    check_leaks(unpacked, issues, source / ".local-leak-patterns.txt")
    if issues:
        raise ValueError("package leak scan failed:\n" + "\n".join(issues))
    if run_smoke:
        project = scratch / "smoke"
        project.mkdir()
        smoke(unpacked, project)
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"archive": archive.name, "sha256": digest, "files": files, "linux_smoke": run_smoke}


def pack(source, output):
    if sys.platform != "linux":
        raise ValueError("build this release tarball on Linux and verify its POSIX helpers there")
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="package-", dir=output) as folder:
        scratch = Path(folder)
        root = scratch / "staged"
        files = inventory(source)
        for name, (_, mode) in files.items():
            to = root / name
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / name, to)
            to.chmod(mode)
        package = json.loads((root / "package.json").read_text(encoding="utf-8"))
        if package.get("files") != NPM_FILES:
            raise ValueError("the npm manifest is stale; regenerate package.json")
        process = subprocess.run(["npm", "pack", "--offline", "--ignore-scripts", "--json",
                                  "--cache", str((scratch / "npm-cache").resolve()),
                                  "--pack-destination", str(scratch.resolve())],
                                 cwd=root, check=True, capture_output=True, text=True)
        archive = scratch / json.loads(process.stdout)[0]["filename"]
        receipt = verify(archive, source, scratch, run_smoke=True)
        os.link(archive, output / archive.name)
        return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="directory for the verified tarball")
    args = parser.parse_args()
    try:
        print(json.dumps(pack(ROOT, args.output), indent=2, sort_keys=True))
    except (ValueError, OSError, tarfile.TarError, subprocess.CalledProcessError) as error:
        details = f"\n{error.stderr.strip()}" if getattr(error, "stderr", None) else ""
        parser.exit(1, f"{error}{details}\n")


if __name__ == "__main__":
    main()
