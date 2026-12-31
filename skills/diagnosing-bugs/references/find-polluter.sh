#!/usr/bin/env bash
# Usage: find-polluter.sh MARKER TEST_GLOB [-- RUNNER [ARG ...]]
# The runner receives one test path as its last argument. The default is npm test --.
# Exit: 0 all matched tests ran cleanly, 1 marker found, 2 inconclusive.
set -euo pipefail

inconclusive() { printf 'find-polluter: %s\n' "$*" >&2; exit 2; }
usage() { inconclusive "Usage: $0 MARKER TEST_GLOB [-- RUNNER [ARG ...]]"; }
has_marker() { [ -e "$marker" ] || [ -L "$marker" ]; }

[ "$#" -ge 2 ] || usage
marker=$1
pattern=${2#./}
shift 2
[ -n "$marker" ] && [ -n "$pattern" ] || usage
if [ "$#" -eq 0 ]; then
  set -- npm test --
else
  [ "$1" = "--" ] && [ "$#" -gt 1 ] || usage
  shift
fi

if has_marker; then inconclusive "$marker already exists before running any test"; fi
command -v "$1" >/dev/null || inconclusive "runner unavailable: $1"

# A glob with **/ also matches paths at its base. The null delimiter preserves spaces and newlines.
# Finish discovery and check its status before running any candidate.
project=$(pwd -P)
mkdir -p -- "$project/temp" || inconclusive "could not create project temp/"
scratch=$(cd -- "$project/temp" && pwd -P) || inconclusive "could not locate project temp/"
[[ "$scratch" == "$project"/temp ]] || inconclusive "project temp/ resolves outside its expected location"
list=$(mktemp "$scratch/find-polluter.XXXXXX") || inconclusive "could not create a test list"
trap 'rm -f -- "$list"' EXIT
find . -type f ! -path "./temp/${list##*/}" \( -path "./$pattern" -o -path "./${pattern//\*\*\//}" \) -print0 > "$list" ||
  inconclusive "could not list test files"
files=()
total=0
while IFS= read -r -d '' file; do
  files+=("$file")
  total=$((total + 1))
done < "$list"
printf 'Found %s test files\n' "$total"
[ "$total" -gt 0 ] || inconclusive "No polluter found: no tests matched."

for file in "${files[@]}"; do
  if has_marker; then inconclusive "$marker appeared before running $file"; fi
  printf 'Testing: %s\n' "$file"
  if "$@" "$file" > /dev/null 2>&1; then
    if has_marker; then
      printf 'FOUND POLLUTER\nTest: %s\nCreated: %s\n' "$file" "$marker"
      exit 1
    fi
  else
    status=$?
    if has_marker; then
      printf 'Marker appeared during the failed run: %s\n' "$marker" >&2
    fi
    inconclusive "runner failed for $file (exit $status). Re-run that file with the same runner and inspect its output."
  fi
done
printf 'No polluter found: all matched tests ran cleanly.\n'
