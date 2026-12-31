# Tools for each constraint

Use what the project already has. These are the usual ones, so that existing configuration keeps working.

| What | Tool | Install | Run | Fails on |
|---|---|---|---|---|
| Types, TypeScript | tsc | there already | `tsc --noEmit` | any error |
| Types, Python | mypy | `pip install mypy` | `mypy .` | any error |
| Linter | the project's | there already | `eslint .`, `biome check`, `ruff check` | any error |
| Coverage, JavaScript | the test runner | Vitest: `npm i -D @vitest/coverage-v8`; Jest: there already | `vitest run --coverage`, `jest --coverage` | coverage of changed lines |
| Coverage, Python | pytest-cov | `pip install pytest-cov` | `pytest --cov --cov-report=lcov` | the same |
| Security of the code | Semgrep | `pipx install semgrep` | `npm run check:security`, below | high or critical, also the older `ERROR` |
| Secrets | gitleaks | `brew install gitleaks` | `gitleaks dir . --redact --no-banner` | any finding |
| Dependencies | osv-scanner | `brew install osv-scanner` | `osv-scanner scan source -r .` | high or above |
| Speed of a page | Lighthouse | `npm i -D lighthouse` | `lighthouse $URL --output=json --quiet` | LCP, CLS, score |
| Size of the bundle | size-limit | `npm i -D size-limit @size-limit/preset-app`; a library: `@size-limit/preset-small-lib` | `size-limit --json` | bytes for each entry |
| Accessibility | axe-core | `npm i -D @axe-core/cli` | `npm run check:a11y`, below | critical or serious |
| Architecture | dependency-cruiser | `npm i -D dependency-cruiser`, then `npx depcruise --init oneshot` | `depcruise src` | any rule at `error`. Set `no-circular` to `error`: the generated file only warns |
| Strength of the tests | Stryker | `npm i -D @stryker-mutator/core` | `stryker run --mutate <changed files>` | mutation score |

## Traps

1. **gitleaks always with `--redact`.** Without it the secret itself lands in the output and in your context. Report the rule and the place, never the value.
2. **Lighthouse and axe need a running address.** Scan a preview or a local server you start first. Check that the address opens the intended page and state, including any required sign-in.
3. **Expensive tools look at changed files only.** Mutation tests over a whole repository take hours; over the files of one change, about a minute.
4. **Coverage needs no second run.** Read the lcov file that the tests wrote and compare it with `git diff`.
5. **Semgrep's rules** are free to run. Check their licence before you pass them on. `opengrep` reads the same format.
6. **`semgrep scan` and `axe` can end with exit 0 although they found something.** Copy [../scripts/quality-gate.mjs](../scripts/quality-gate.mjs) into the project's `scripts/` folder: it applies the limits. Create the ignored `temp/` folder before scanning. A failed scanner stops the command before the gate reads its report. For Semgrep, compare the reported scanned paths with the agreed scope, including exclusions. Missing coverage is inconclusive even when the paths that did run have zero findings.

## Scripts in the project

So that every check also runs without an agent:

```json
{
  "scripts": {
    "check:fast": "tsc --noEmit && eslint . && gitleaks dir . --redact --no-banner",
    "check:task": "npm run check:fast && vitest run --coverage",
    "check:security": "node -e \"require('node:fs').mkdirSync('temp', { recursive: true })\" && semgrep scan --config p/default --strict --json > temp/semgrep-results.json && node scripts/quality-gate.mjs semgrep temp/semgrep-results.json",
    "check:a11y": "node -e \"require('node:fs').mkdirSync('temp', { recursive: true })\" && axe \"$PREVIEW_URL\" --tags wcag2a,wcag2aa,wcag21aa,wcag22aa --stdout > temp/axe-results.json && node scripts/quality-gate.mjs axe temp/axe-results.json",
    "check:full": "npm run check:task && npm run check:security && osv-scanner scan source -r ."
  }
}
```

`check:fast` after an edit, `check:task` when the work seems done, `check:full` in CI, `check:a11y` when the preview is up (`PREVIEW_URL` is set; the example uses POSIX shell syntax).

`CONSTRAINTS.md` decides. The scripts only repeat its commands; if they differ, correct the scripts. Tools that are installed for the whole machine (gitleaks, osv-scanner) may run in CI only: say so in the column "Runs".
