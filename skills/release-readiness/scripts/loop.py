"""The Landing Loop record: one JSON file per bet, landing/<bet-slug>.json, shared by the loop's skills and the Leader Report.

release-readiness is step 03 Build. It reads `spec` (02 Spec) and writes only its own key, `release`. It reads no key
later in the record order, and keeps every other key exactly as it found it, so a key it read stays byte-identical.
Every figure written carries value, unit, source, window (from, to) and as_of.

Standard library only. Python 3.11 or later.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from landing_engine import record as loop_record  # noqa: E402  (landing-engine, vendored unchanged; see VENDORED.json)
from landing_engine.record import MAX_RECORD_BYTES, ORDER, SCHEMA, RecordError, figure, load, path_for, sha256  # noqa: E402, F401  (the shared record rules)

KEY = "release"
READS = ("spec",)


def upstream(record: dict[str, Any] | None) -> dict[str, Any]:
    """Only the keys this skill may read: those before `release` in the record order, and of those only READS."""
    allowed = loop_record.upstream(record, KEY)
    return {k: allowed[k] for k in READS if k in allowed}


def write(folder: Path, bet: str, brief_path: Path | None, release: dict[str, Any]) -> Path:
    """Write the `release` key in its place in the record order. Every other key is kept as it was found."""
    return loop_record.write(folder, bet, KEY, release, brief_path, in_order=True)
