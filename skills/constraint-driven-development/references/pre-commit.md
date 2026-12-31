# Setup Pre-Commit Hooks

## What This Sets Up

- **Husky** pre-commit hook
- **lint-staged** running Prettier on all staged files
- **Prettier** config (if missing)
- **typecheck** script in the pre-commit hook, if it is fast

## Steps

### 1. Detect package manager

Check for `package-lock.json` (npm), `pnpm-lock.yaml` (pnpm), `yarn.lock` (yarn), `bun.lock` or `bun.lockb` (bun). Use whichever is present. Default to npm if unclear.

### 2. Identify the active hook manager, then install dependencies

Before any installation or package preparation, resolve the active hook with `git rev-parse --git-path hooks/pre-commit`. Inspect that path even when `git config --get core.hooksPath` returns nothing. An existing non-Husky manager or project hook keeps ownership. Wire the fast checks through that manager's supported entry point. Install only the check dependencies it needs. Avoid Husky initialization or activation on this path, and get approval before changing ownership. An unfamiliar manager needs inspection rather than a replacement.

Install as devDependencies:

```
husky lint-staged prettier
```

### 3. Initialize Husky only where it owns the hook

- **Existing Husky hook:** preserve it and add only the checks it lacks in step 4. Verify that package preparation activates Husky and that Git points to its hook directory.
- **Custom `prepare` script, with or without a hook:** preserve the existing command and its behavior. Add Husky to the preparation sequence if it is missing. For a simple npm code generator, use `"prepare": "npm run generate && husky"`. Adapt to the project's package manager and shell. Run that package's prepare script to activate Husky, then continue to step 4 even when `.husky/pre-commit` did not previously exist.
- **No preparation and no Husky setup:** run the locally installed Husky initializer with the project's package manager. For npm it is `npm exec -- husky init`. It creates the hook and adds a prepare script. Inspect the generated hook before adapting it in step 4.

### 4. Wire the effective pre-commit hook

For the Husky route, update or create `.husky/pre-commit` (no shebang needed for Husky v9+). For other managers use the existing manager's hook registration or configuration without changing `core.hooksPath`:

```
set -e
npx lint-staged
npm run typecheck
```

**Adapt**: Replace `npm` with the detected package manager. If the repo has no `typecheck` script in package.json, or it takes more than a few seconds, omit that line and tell the user. Follow the repository’s test policy for when to run related and full suites. If the full suite is CI-only, keep it there. The pre-commit hook should stay fast.

### 5. Create `.lintstagedrc`

```json
{
  "*": "prettier --ignore-unknown --write"
}
```

### 6. Create `.prettierrc` (if missing)

Only create if no Prettier config exists. Use these defaults:

```json
{
  "useTabs": false,
  "tabWidth": 2,
  "printWidth": 80,
  "singleQuote": false,
  "trailingComma": "es5",
  "semi": true,
  "arrowParens": "always"
}
```

### 7. Verify

- [ ] The effective pre-commit hook exists and is runnable by Git
- [ ] `.lintstagedrc` exists
- [ ] On the Husky route, package preparation calls Husky and retains the original steps. On the existing-manager route, the effective `core.hooksPath` and the manager's existing pre-commit behavior are preserved.
- [ ] `prettier` config exists
- [ ] Check the effective `git config --get core.hooksPath` resolves to the configured hook directory. In a disposable fixture with staged files, run `git hook run pre-commit` without making a commit. Show that a passing change passes and a deliberately failing check blocks the hook. A direct lint-staged run alone does not prove Git is wired.

### 8. Commit

Show the changes. When the user agrees, stage the files you created or changed and commit them with the message: `Add pre-commit hooks (husky + lint-staged + prettier)`

This will run through the new pre-commit hooks: a good smoke test that everything works.

## Notes

- Husky v9+ doesn't need shebangs in hook files
- `prettier --ignore-unknown` skips files Prettier can't parse (images, etc.)
- The pre-commit runs lint-staged first (fast, staged-only), then the type check
