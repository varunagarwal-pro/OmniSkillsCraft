# Floor guard: reference implementation

Every numbered dimension in `CONSTRAINTS.md` maps to a de facto tool (Step 4). The **floor** does not: it is a diff-scoped check for the five moves in Step 6, and without a shipped reference every agent invents its own, so two runs (or a Python repo and a Go one) produce two different guards. That is the exact non-determinism this skill exists to remove.

This is the reference. Adapt the patterns to your stack; keep the contract identical.

## Contract

- **Input:** compare the merge base with both the index and the working tree, including untracked files. An unstaged reversal must not hide a staged regression.
- **Detects the five Step 6 moves:** a weakened threshold or changed enforcement command or schedule in `CONSTRAINTS.md`, a test made easier (`.skip`, a deleted test file, an assertion removed from a test that stayed), a silenced checker, unfinished code, and a new or changed Exceptions row. Code patterns apply to source files. Policy content uses the policy's table format.
- **Exit codes:** `0` clean, `1` at least one floor violation (block the change), `2` the guard could not run (no merge base, not a git repo). Never let a `2` read as a `0`.
- **Reports the rule and the location, never the matched secret value.** Redaction is not optional (Step 4).
- **Tightened thresholds and removed exceptions are silent.** Changes to commands, cadence or exceptions require review because the guard cannot establish whether the replacement enforces the same rule.

## Reference (Node, ~stack-agnostic patterns)

```js
#!/usr/bin/env node
// floor-guard.mjs — diff-scoped enforcement of the CONSTRAINTS.md floor.
// Usage: node floor-guard.mjs [--base <ref>]   (default base: origin/main)
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';

const base = (() => {
  const i = process.argv.indexOf('--base');
  return i > -1 ? process.argv[i + 1] : 'origin/main';
})();

// `git diff --no-index` exits 1 whenever the two sides differ, which is the normal case for a
// new file, so that output is kept. Any other failure is null, and null never reads as clean.
const git = (args, { diffExit = false } = {}) => {
  try { return execFileSync('git', ['-c', 'core.quotePath=false', ...args], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }); }
  catch (e) { return diffExit && e.status === 1 && typeof e.stdout === 'string' ? e.stdout : null; }
};
const bail = (msg) => { console.error('floor-guard: ' + msg); process.exit(2); };

// Run from the top of the work tree. `git ls-files` lists only the current directory's subtree,
// relative to it, so a guard started in a subfolder would miss untracked files elsewhere and name
// the rest differently from `git diff`, which always covers the whole tree.
const top = git(['rev-parse', '--show-toplevel'])?.trim();
if (!top) bail('not inside a git work tree');
process.chdir(top);

// Merge base; bail to exit 2 rather than pretending a shallow/rootless clone is clean.
const mergeBase = git(['merge-base', base, 'HEAD'])?.trim();
if (!mergeBase) bail('no merge base against ' + base);

// Unified diff plus untracked files (git diff alone cannot see new files).
const diffOptions = ['--no-ext-diff', '--no-renames', '--unified=0'];
const tracked = git(['diff', ...diffOptions, mergeBase, '--']);
const staged = git(['diff', '--cached', ...diffOptions, mergeBase, '--']);
if (tracked === null || staged === null) bail('could not diff against ' + mergeBase);
const untrackedFiles = git(['ls-files', '--others', '--exclude-standard', '-z']);
if (untrackedFiles === null) bail('could not list untracked files');
const untrackedPaths = untrackedFiles.split('\0').filter(Boolean);
const untracked = untrackedPaths.map((f) => {
  const d = git(['diff', '--no-index', ...diffOptions, '--', '/dev/null', f], { diffExit: true });
  if (d === null) bail('could not diff untracked file ' + f);
  return d;
}).join('\n');
const diff = tracked + '\n' + staged + '\n' + untracked;

// Walk the diff. `---` and `+++` are file headers only between a file's `diff` line and its first
// `@@` hunk; inside a hunk every line is content, so an added `++i` (shown as `+++i`) or a removed
// `-- comment` is a change, not a header. Both headers name the file, so a deletion
// (`+++ /dev/null`) keeps its name. Each `@@ -old +new @@` header sets the line numbers, so a
// finding can name its location without repeating the line's text.
const added = [], removed = [], deleted = [];
const pathOf = (s) => s.replace(/^[ab]\//, '').replace(/\t$/, ''); // git ends a path with a space in a tab
let file = '', oldFile = '', inHeader = false, oldLine = 0, newLine = 0;
for (const line of diff.split('\n')) {
  if (line.startsWith('diff ')) inHeader = true;
  else if (line.startsWith('@@')) {
    inHeader = false;
    const m = /^@@ -(\d+)(?:,\d+)? \+(\d+)/.exec(line);
    if (m) { oldLine = Number(m[1]); newLine = Number(m[2]); }
  }
  else if (inHeader) {
    if (line.startsWith('--- ')) oldFile = pathOf(line.slice(4));
    else if (line.startsWith('+++ ')) {
      const newFile = pathOf(line.slice(4));
      file = newFile === '/dev/null' ? oldFile : newFile;
      if (newFile === '/dev/null') deleted.push(file);
    }
  }
  else if (line.startsWith('+')) added.push({ file, line: newLine++, text: line.slice(1) });
  else if (line.startsWith('-')) removed.push({ file, oldPath: oldFile, line: oldLine++, text: line.slice(1) });
  else if (line.startsWith(' ')) { oldLine++; newLine++; } // context, e.g. from diff.interHunkContext
}

// A finding carries the file and line, never the line's text: a suppressed or TODO line is often
// the one holding a secret-like value, and the report ends up in terminals and agent logs.
const findings = new Map();
const flag = (rule, where) => findings.set(`${rule}:${where}`, { rule, where });
const at = (l) => `${l.file}:${l.line}`; // added line, numbered in the new file
const atBase = (l) => `${l.oldPath}:${l.line} (removed)`; // removed line, named and numbered as in the base
const isTest = (f) => /\.(test|spec)\.|_test\.|(?:^|\/)test_|(?:^|\/)(?:tests|__tests__)\//.test(f);
const isConstraints = (f) => /(^|\/)CONSTRAINTS\.md$/.test(f);
const isSource = (f) => /\.(?:[cm]?[jt]sx?|pyw?|go|rs|java|kt|kts|cs|c|cc|cpp|h|hpp|rb|php|sh|bash|fish|ps1|swift|lua|scala|sql|vue|svelte)$/i.test(f)
  || /(^|\/)(?:Makefile|Dockerfile)$/.test(f);

// 1. Silenced checker — extend this list for your ecosystem.
const SUPPRESSIONS = /@ts-ignore|@ts-nocheck|eslint-disable|biome-ignore|# *noqa|# *type: *ignore|istanbul ignore|nosemgrep|gitleaks:allow|Stryker disable/;
// 4. Unfinished work.
const STUBS = /throw new (Error|NotImplemented).*[Nn]ot implemented|catch\s*\(\w*\)\s*\{\s*\}|catch\s*\{\s*\}|\bTODO\b|\bpass\s*# *stub/;
// 2. A test made easier (added skips).
const SKIPS = /\b(?:test|it|describe|suite|context|specify)(?:\.(?:concurrent|describe))?\.(?:skip|todo)\b|\b(?:xit|xdescribe|xtest)\s*\(|\b(?:pytest\.(?:mark\.)?skip\w*|unittest\.skip\w*|self\.skipTest|t\.Skip\w*)\s*\(/;

for (const l of added) {
  const { file, text } = l;
  if (!isSource(file)) continue;
  if (SUPPRESSIONS.test(text)) flag('silenced-checker', at(l));
  if (STUBS.test(text)) flag('unfinished-work', at(l));
  if (isTest(file) && SKIPS.test(text)) flag('test-made-easier', at(l));
}

// 2b. A test file deleted, or an assertion removed from a test file that still exists.
for (const f of deleted) if (isTest(f)) flag('test-deleted', `${f} (file deleted)`);
for (const l of removed) {
  if (isTest(l.file) && !deleted.includes(l.file) && /\b(expect|assert|should)\b/.test(l.text)) {
    flag('assertion-removed', atBase(l));
  }
}

// 1b/2c. A rule in CONSTRAINTS.md weakened or removed. A rule is a floor bullet or a table row,
// identified by the bullet's text before its first colon or by the row's first cell. Each number
// carries a direction read from the words around it: a minimum (>=, at least, must not fall) is
// loosened by going down, a maximum (<=, at most, under, must not grow) by going up. A number whose
// direction cannot be read is reported whenever it changes, because the guard cannot tell
// tightening from loosening and staying quiet is the wrong default. Numbers are paired within
// their direction (the first minimum with the first minimum, and so on), so a number added
// elsewhere in the text does not shift the pairing; a threshold with no counterpart after the
// edit was removed, and an added one tightens.
const MIN_BEFORE = /(>=|>|≥|at least|minimum|\bmin\b|no less than|not fall|not drop)\s*$/;
const MAX_BEFORE = /(<=|<|≤|at most|maximum|\bmax\b|no more than|under|below|not grow|not exceed)\s*$/;
const MIN_AFTER = /^\s*\S*\s*(?:\|\s*)?(or more|or higher|must not fall|must not drop)/;
const MAX_AFTER = /^\s*\S*\s*(?:\|\s*)?(or less|or lower|must not grow|must not exceed)/;
const thresholds = (t) => {
  const out = [], re = /\d+(?:\.\d+)?/g;
  let m;
  while ((m = re.exec(t))) {
    const before = t.slice(Math.max(0, m.index - 24), m.index).toLowerCase();
    const after = t.slice(m.index + m[0].length, m.index + m[0].length + 40).toLowerCase();
    const dir = MIN_BEFORE.test(before) || MIN_AFTER.test(after) ? 'min'
      : MAX_BEFORE.test(before) || MAX_AFTER.test(after) ? 'max' : null;
    out.push({ n: Number(m[0]), dir });
  }
  return out;
};
function compareThresholds(before, after) {
  let verdict = null;
  for (const dir of ['min', 'max', null]) {
    const was = before.filter((x) => x.dir === dir), now = after.filter((x) => x.dir === dir);
    was.forEach((b, i) => {
      const n = now[i];
      if (verdict) return;
      if (!n) verdict = 'threshold-removed';
      else if (n.n === b.n) return;
      else if (dir === 'min' ? n.n < b.n : dir === 'max' ? n.n > b.n : true) {
        verdict = dir ? 'threshold-loosened' : 'threshold-changed';
      }
    });
  }
  return verdict;
}

// Use complete documents for policy. A zero-context diff cannot identify the table for a
// new row. Ignore fenced illustrations and distinguish the policy tables by their headings.
function policy(text, file) {
  const rules = new Map();
  const exceptions = [];
  let section = '', columns = [], fence = '';
  for (const [i, raw] of text.split('\n').entries()) {
    const line = raw.trim();
    const at = `${file}:${i + 1}`;
    const marker = /^[`~]{3,}/.exec(line)?.[0];
    if (marker) {
      if (!fence) fence = marker;
      else if (line.startsWith(fence) && line.replace(new RegExp('^' + fence[0] + '+'), '') === '') fence = '';
      continue;
    }
    if (fence) continue;
    if (/^#{1,6}\s/.test(line)) {
      if (/^#{1,2}\s/.test(line)) {
        section = line.replace(/^#+\s+/, '').toLowerCase();
        columns = [];
      }
      continue;
    }
    if (/^[-*] /.test(line) && section.startsWith('floor')) {
      const label = line.slice(2).split(':')[0];
      rules.set(`${section}:${label}`, { text: line, enforcement: [], at });
      continue;
    }
    if (!line.startsWith('|')) continue;
    const cells = line.slice(1).replace(/\|$/, '').split(/(?<!\\)\|/).map((value) => value.trim());
    if (cells.every((value) => /^:?-{2,}:?$/.test(value))) continue;
    const label = cells[0].toLowerCase();
    if ((section.startsWith('exceptions') && (label === 'id' || label === 'rule'))
        || /^(what|dimension|metric)$/.test(label)) {
      columns = cells.map((value) => value.toLowerCase());
      continue;
    }
    if (!columns.length || !label) continue;
    if (section.startsWith('exceptions')) {
      exceptions.push({ label, fields: JSON.stringify(cells), at });
      continue;
    }
    if (!/^(floor|enforced|measured)\b/.test(section)) continue;
    const cell = (name) => cells[columns.indexOf(name)] ?? '';
    const rule = cell('rule') || [cell('today'), cell('direction')].join(' | ');
    const enforcement = [cell('checked by'), cell('runs')];
    rules.set(`${section}:${label}`, { text: rule, enforcement, at });
  }
  return { rules, exceptions };
}

function checkPolicy(file, beforeText, afterText) {
  const before = policy(beforeText, file), after = policy(afterText, file);
  for (const [key, former] of before.rules) {
    const current = after.rules.get(key);
    if (!current) { flag('rule-removed', `${former.at} (removed)`); continue; }
    if (former.enforcement.some((value, i) => value !== current.enforcement[i])) {
      flag('enforcement-changed', current.at);
    }
    const priorThresholds = thresholds(former.text), currentThresholds = thresholds(current.text);
    const verdict = compareThresholds(priorThresholds, currentThresholds);
    if (verdict) flag(verdict, `${former.at} (base) -> ${current.at}`);
    else if (priorThresholds.length === 0 && currentThresholds.length === 0 && former.text !== current.text) {
      flag('rule-changed', current.at);
    }
  }
  // Compare row occurrences, so appending a duplicate waiver still needs review.
  const oldRows = before.exceptions.map((row) => row.fields);
  for (const row of after.exceptions) {
    const i = oldRows.indexOf(row.fields);
    if (i !== -1) { oldRows.splice(i, 1); continue; }
    if (before.exceptions.some((old) => old.label === row.label)) {
      flag('exception-changed', row.at);
      flag('threshold-changed', row.at); // preserve the finding label used for older expiry changes
    } else flag('new-exception', row.at);
  }
}

for (const cached of [false, true]) {
  const options = cached ? ['--cached'] : [];
  const paths = git(['diff', ...options, '--no-renames', '--name-status', '-z', mergeBase, '--']);
  if (paths === null) bail('could not list policy changes');
  const tokens = paths.split('\0').filter(Boolean);
  for (let i = 0; i < tokens.length; i += 2) {
    const [status, file] = tokens.slice(i, i + 2);
    if (!isConstraints(file)) continue;
    const before = status === 'A' ? '' : git(['show', `${mergeBase}:${file}`]);
    let after = '';
    if (status !== 'D') {
      try { after = cached ? git(['show', `:${file}`]) : readFileSync(file, 'utf8'); }
      catch { bail('could not read changed policy ' + file); }
    }
    if (before === null || after === null) bail('could not read changed policy ' + file);
    checkPolicy(file, before, after);
  }
}
for (const file of untrackedPaths.filter(isConstraints)) {
  try { checkPolicy(file, '', readFileSync(file, 'utf8')); }
  catch { bail('could not read untracked policy ' + file); }
}

if (findings.size === 0) { console.log('floor-guard: clean'); process.exit(0); }
const violations = [...findings.values()];
console.error('floor-guard: ' + violations.length + ' floor violation(s):');
for (const f of violations) console.error(`  [${f.rule}] ${f.where}`);
if (violations.some((f) => f.rule === 'rule-removed')) {
  console.error('\nA rule-removed finding can also mean the rule\'s label changed: rename a rule in one commit and change its thresholds in another.');
}
if (violations.some((f) => f.rule === 'threshold-removed')) {
  console.error('\nA threshold-removed finding can also mean a number gained or lost its direction words (">= 80%" becoming "80%", or the reverse): compare the two lines before assuming a threshold was deleted.');
}
console.error('\nReview changes to policy explicitly. Fix source-code violations or route them through an approved exception.');
process.exit(1);
```

## Adapting it

- **Patterns are stack-specific.** Add your language's extensions and suppression, skip and stub forms. Keep the policy parser and exit codes. In a table command, escape a literal pipe as `\|`.
- **A `.constraintsignore`** (one glob per line) lets you exempt a path the guard would otherwise flag; check each added line's file against it before flagging, so a genuine exception is a tracked file rather than a loosened rule.
- **This is a starting point, not a finished tool.** It is deliberately regex-shallow: it catches the cheap-road-to-green moves agents actually make, not a determined human hiding a change. That is the right trade for a check that runs on every diff. Move deeper enforcement to the CI stage in [Step 5](../WORKFLOW.md#step-5-put-each-check-where-it-belongs) when this guard is no longer enough.
