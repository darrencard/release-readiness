"""landing-engine: the one place the Landing Loop computes a brief, a loop record and a bet's status.

Modules:
  brief   parse the landing brief, draft the project update it implies
  record  read and write the loop record (landing/<bet>.json): one key per skill, the read order enforced
  checks  the deterministic checks behind a post-launch read
  status  landed, watch or stalled (did-it-land's rule), and time to land

Command line: python3 -m landing_engine --help. Standard library only, no install step. Python 3.11 or later.
"""

import sys

if sys.version_info < (3, 11):  # noqa: UP036  (the guard exists for older interpreters)
    raise SystemExit(f"landing_engine: needs Python 3.11 or later; try python3.12 (this is {sys.version.split()[0]}).")

__version__ = "0.1.0"
