"""The command line, so code in another language calls the engine and gets JSON back.

  python3 -m landing_engine status bundle.json [--loop DIR] [--write] [--bet SLUG]
  python3 -m landing_engine brief check project.md
  python3 -m landing_engine brief update project.md --current 46 [--prior 41] [--as-of 2026-11-23] [--json]
  python3 -m landing_engine time-to-land history.json --type instrument

JSON goes to stdout; messages go to stderr. A bad input exits non-zero with every problem named, never a traceback.
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
from dataclasses import asdict
from pathlib import Path

from . import __version__, status
from . import brief as landing_brief
from . import record as loop

MAX_HISTORY_BYTES = 5_000_000


def _print(obj: object) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def _status(args: argparse.Namespace) -> int:
    loop_dir = Path(args.loop) if args.loop else None
    if (args.write or args.bet) and loop_dir is None:
        raise SystemExit("landing_engine: --write and --bet need --loop, the folder holding landing/<bet>.json.")
    try:
        result = status.read(Path(args.bundle), loop_dir)
        if args.write:
            assert loop_dir is not None  # noqa: S101  (checked above)
            for p in status.write_loop(result, loop_dir, args.bet):
                print(f"landing_engine: wrote the landed key in {p}", file=sys.stderr)
    except (status.BundleError, loop.RecordError) as e:
        raise SystemExit(f"landing_engine: {e}") from None
    _print(result)
    return 0


def _brief(args: argparse.Namespace) -> int:
    try:
        brief = landing_brief.parse(landing_brief.description_of(Path(args.path)))
        if args.as_of:
            datetime.date.fromisoformat(args.as_of)
    except landing_brief.BriefError as e:
        raise SystemExit(f"landing_engine: {e}") from None
    except ValueError:
        raise SystemExit(f"landing_engine: --as-of is {args.as_of!r}. Write it as YYYY-MM-DD.") from None
    if args.action == "check":
        _print(asdict(brief))
        print("landing_engine: the brief is complete.", file=sys.stderr)
        return 0
    if args.current is None:
        raise SystemExit("landing_engine: update needs --current, the metric's value now. Never estimate it.")
    update = landing_brief.draft_update(brief, args.current, args.prior, args.as_of)
    if args.json:
        _print(update)
    else:
        print(update["body"])
    print("landing_engine: this is a draft. Show it to the person; post it only after they confirm.", file=sys.stderr)
    return 0


def _time_to_land(args: argparse.Namespace) -> int:
    path = Path(args.history)
    try:
        if path.stat().st_size > MAX_HISTORY_BYTES:
            raise SystemExit(f"landing_engine: {path} is over {MAX_HISTORY_BYTES:,} bytes, so it is not a move history.")
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise SystemExit(f"landing_engine: cannot read {path} as JSON ({e}).") from None
    history = data.get("moveHistory", data) if isinstance(data, dict) else data
    if not isinstance(history, list) or not all(isinstance(h, dict) for h in history):
        raise SystemExit('landing_engine: the history must be a list of {"type", "landed", "cyclesToLand"}, or an object with moveHistory.')
    found = status.time_to_land(history, args.type)
    _print(asdict(found) if found else None)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m landing_engine", description="The Landing Loop engine. Prints JSON.")
    ap.add_argument("--version", action="version", version=f"landing-engine {__version__}")
    sub = ap.add_subparsers(dest="command", required=True)

    st = sub.add_parser("status", help="landed, watch or stalled for each bet in a bundle")
    st.add_argument("bundle", help="the bundle JSON")
    st.add_argument("--loop", help="the working folder holding landing/<bet>.json; each record is read for context")
    st.add_argument("--write", action="store_true", help="with --loop: write each read bet's landed key")
    st.add_argument("--bet", help="with --loop --write: write only this bet's record (its slug)")
    st.set_defaults(run=_status)

    br = sub.add_parser("brief", help="parse a landing brief, or draft the project update it implies")
    br.add_argument("action", choices=["check", "update"])
    br.add_argument("path", help="a Markdown file with the project description, or Linear's JSON for the project")
    br.add_argument("--current", type=float, help="update: the metric's value now, from the team's own data")
    br.add_argument("--prior", type=float, help="update: the value at the last reading; leave it out when there is none")
    br.add_argument("--as-of", help="update: today's date, YYYY-MM-DD, to say when the date has passed")
    br.add_argument("--json", action="store_true", help="update: print status, Linear health and body as JSON")
    br.set_defaults(run=_brief)

    tl = sub.add_parser("time-to-land", help="median cycles to land for one move type, from a graded history")
    tl.add_argument("history", help='JSON: a list of {"type", "landed", "cyclesToLand"}, or an object with moveHistory')
    tl.add_argument("--type", required=True, help="the move type")
    tl.set_defaults(run=_time_to_land)

    args = ap.parse_args(argv)
    return args.run(args)
