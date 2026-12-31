# Upstream Divergence Map (<UPSTREAM PROJECT> -> <LOCAL PROJECT>)

Purpose: tell any agent how an upstream concept looks in this repo, so a port is a translation and not a guess.

Confidence tags: **[VERIFIED]** = confirmed against both repos (cite a path). **[UNVERIFIED]** = inferred; the first agent to touch that area confirms or corrects it and removes the tag in the same commit.
Path convention: local paths are relative to the project root; the checker matches by path ending.

## 1. Ground rules
1. An upstream commit is a lesson plus a patch. If the patch does not fit, apply the lesson.
2. This repo's architecture wins every conflict.
3. Local-only features (section 4) and every local security control are never deleted or weakened by a merge (the Baseline ratchet in the `fork-maintenance` skill).

## 2. Translation table
| Upstream concept (upstream path) | Local equivalent (local path) | Notes and pitfalls | Tag |
|---|---|---|---|
| | | | |

## 3. Hard "never" list
- (project invariants: security, data, architecture, build, signing, line endings, anything an agent must not do)

## 4. Local-only features (no upstream equivalent; protect during merges)
- 

## 5. Open items to verify
- 

## 6. Ratchet needles (machine-checked by .agents/protocols/fork-maintenance/scripts/check_upstream_sync.py)
Each line is a fact the checker re-verifies on every run. Write `has:<local path>::<text that must stay in that file>` for a feature or security control that must exist, and `absent:<text>` for something that must never appear in local code. Needles are 6+ characters. A needle may be re-pointed after a move but never deleted by an agent.
- 
