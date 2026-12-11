# Redaction note

`stdout.txt`: 4 lines contained the local home-directory path (Modal's mount listing at
lines 30, 32, 34, and run.py's own "wrote ..." line 94). The home-directory prefix was
replaced with `~` on 2026-12-09, before the first commit of this run. No other byte changed.
Cause: run.py's stdout tee did not redact; fixed in the same commit (Tee now redacts).
