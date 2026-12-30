#!/usr/bin/env python3
"""Added to a session when it starts, and again after a compaction. Installed only with --start-note."""
NOTE = """Before you act on a request, check the names and descriptions of the skills you have. If one fits, load that one and say which.
The user's own instructions outrank it. A skill marked Manual-only runs only when the user asks for it. Do not open skill files that you do not need."""

if __name__ == "__main__":
    print(NOTE)
