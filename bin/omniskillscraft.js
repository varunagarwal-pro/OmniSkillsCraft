#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const INSTALLER = path.join(ROOT, 'scripts', 'install.py');

const USAGE = `OmniSkillsCraft CLI — install, update, and verify unified AI agent skills

Usage:
  omniskillscraft install   --tool <agent> [--project <dir>] [--pack <packs>] [options]
  omniskillscraft update    [--project <dir>] [--scope project|user] [--dry-run]
  omniskillscraft rollback  [--project <dir>] [--scope project|user] [--dry-run]
  omniskillscraft check     [--project <dir>] [--scope project|user] [--strict]
  omniskillscraft list
  omniskillscraft uninstall --tool <agent> [--project <dir>] [--purge]

Examples:
  npx github:varunagarwal-pro/OmniSkillsCraft install --tool claude --project .
  npx github:varunagarwal-pro/OmniSkillsCraft update --project .
  npx github:varunagarwal-pro/OmniSkillsCraft check --project . --strict
`;

function findPython() {
  const candidates = process.platform === 'win32'
    ? [['py', ['-3']], ['python', []], ['python3', []]]
    : [['python3', []], ['python', []]];
  for (const [cmd, prefix] of candidates) {
    const probe = spawnSync(cmd, [...prefix, '-c', 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'], {
      stdio: 'ignore',
    });
    if (probe.status === 0) return [cmd, prefix];
  }
  return null;
}

const rawArgs = process.argv.slice(2);
if (rawArgs.length === 0 || rawArgs[0] === '-h' || rawArgs[0] === '--help' || rawArgs[0] === 'help') {
  process.stdout.write(USAGE);
  process.exit(0);
}

const sub = rawArgs[0];
const rest = rawArgs.slice(1);
let pyArgs;
if (sub === 'install') {
  pyArgs = rest;
} else if (sub === 'update' || sub === 'upgrade') {
  pyArgs = ['--update', ...rest];
} else if (sub === 'rollback') {
  pyArgs = ['--rollback', ...rest];
} else if (sub === 'check') {
  pyArgs = ['--check', ...rest];
} else if (sub === 'list') {
  pyArgs = ['--list', ...rest];
} else if (sub === 'uninstall' || sub === 'remove') {
  pyArgs = ['--uninstall', ...rest];
} else if (sub.startsWith('-')) {
  pyArgs = rawArgs;
} else {
  process.stderr.write(`Unknown command: ${sub}\n\n${USAGE}`);
  process.exit(2);
}

const py = findPython();
if (!py) {
  process.stderr.write('OmniSkillsCraft requires Python 3.11 or newer on PATH (python3, python, or py -3).\n');
  process.exit(1);
}

const [cmd, prefix] = py;
const res = spawnSync(cmd, [...prefix, '-B', INSTALLER, ...pyArgs], { stdio: 'inherit' });
process.exit(res.status ?? 1);
