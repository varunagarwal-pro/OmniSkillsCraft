#!/usr/bin/env bash
# Copy this file, adapt the steps and observation below, and run it with the user.
# Exit: 0 symptom absent, 1 reproduced, 2 cancelled or invalid observation.
set -euo pipefail

inconclusive() {
  printf 'STATUS=inconclusive\n%s\n' "$1" >&2
  exit 2
}

step() {
  printf '\n>>> %s\n' "$1"
  read -r -p "    [Enter when done] " _ || inconclusive "No step confirmation."
}

capture() {
  local var="$1" question="$2" answer
  printf '\n>>> %s\n' "$question"
  read -r -p "    > " answer || inconclusive "No observation entered."
  printf -v "$var" '%s' "${answer%$'\r'}"
}

# Adapt this sequence to the exact failing action. Never capture sign-in values or other secrets.
step "Open the local fixture app and sign in."
capture ERRORED "Click the Export button. Did it throw the reported error? (y/n)"
case "$ERRORED" in
  n|N)
    printf 'STATUS=absent\nERRORED=n\n'
    exit 0
    ;;
  y|Y)
    capture ERROR_MSG "Describe the observed error briefly, with all sensitive values removed:"
    [[ "$ERROR_MSG" =~ [^[:space:]] ]] || inconclusive "A reproduction needs the observed symptom."
    printf 'STATUS=reproduced\nERRORED=y\nERROR_MSG=%s\n' "$ERROR_MSG"
    exit 1
    ;;
  *) inconclusive "Expected y or n." ;;
esac
