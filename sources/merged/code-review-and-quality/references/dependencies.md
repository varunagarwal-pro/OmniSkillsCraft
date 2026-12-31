# Reviewing dependencies

## A new one

Every dependency is something to maintain. Ask, in this order:

1. Does the standard library or something already installed do this?
2. How large is it, and what does it bring along?
3. Is it maintained: last release, open issues, more than one person?
4. Known vulnerabilities? Use the ecosystem's audit tool.
5. Does its licence fit the project?

## An upgrade

An upgrade is a change in behaviour that you did not write.

1. **Read the changelog,** not only the version number. A "patch" can change behaviour. For a major version, read the migration notes and find what breaks here.
2. **One dependency per change,** or one small related group. After a bulk upgrade nobody knows which package broke the build, and nothing can be reverted alone.
3. **The tests decide,** green before and after. If nothing tests the behaviour you use, that gap is the finding: add a test first.
4. **Read the lockfile diff.** One direct upgrade can pull in dozens of indirect ones.
5. **The lockfile is committed and never edited by hand.** It decides what is really shipped.

Judging an audit report, a suspicious package name or a taken-over maintainer: `security-and-hardening`.
