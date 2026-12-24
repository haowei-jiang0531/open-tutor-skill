"""Open Tutor. Local workflow designer, teaching journal and optional checks."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

VERSION = 1
OPENINGS = ("conversation", "example", "prediction", "diagnostic", "challenge")
FORMATS = {
    "explain": (
        "Show a case and its contrast.",
        "Explain why the distinction matters.",
        "Predict an unfamiliar case.",
    ),
    "perform": (
        "Model a small task with a visible result.",
        "Perform the central action.",
        "Repeat with a changed input.",
    ),
    "decide": (
        "Compare options with competing constraints.",
        "Choose and defend an option.",
        "Reconsider after one constraint changes.",
    ),
    "create": (
        "Inspect two different ways to meet a brief.",
        "Make a small original draft.",
        "Adapt the draft to another audience.",
    ),
}
START = {
    "conversation": "Ask about one familiar situation. Use the answer to choose a starting point.",
    "example": "Offer a short worked example and invite the learner to notice a pattern.",
    "prediction": "Invite a prediction before showing the result. Explain the mismatch together.",
    "diagnostic": "Sample prior knowledge without a grade. 'I don't know' is useful information.",
    "challenge": "Invite a low-stakes first attempt before instruction. Do not score it.",
}
MOVES = ("simplify", "example", "practice", "transfer", "reflect", "ready")
OPS = {
    "observe": ("unit", "activity", "evidence", "next"),
    "begin": ("unit", "task", "criteria"),
    "hint": ("attempt", "help"),
    "answer": ("attempt", "answer"),
    "mark": ("attempt", "met", "assisted", "basis"),
    "cancel": ("attempt", "reason"),
    "void": ("attempt", "reason"),
    "pause": ("resume",),
}


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def text(value, limit=1600):
    require(
        type(value) is str and 0 < len(value.strip()) <= limit,
        f"Expected 1–{limit} characters.",
    )
    return value.strip()


def identifier(value):
    require(
        type(value) is str and re.fullmatch("[a-z][a-z0-9-]{0,47}", value),
        "Use a short lowercase slug.",
    )
    return value


def number(value, low, high):
    require(
        type(value) is int and low <= value <= high,
        f"Expected an integer in [{low}, {high}].",
    )
    return value


def choices(value, values):
    require(
        type(value) is str and value in values, "Choose one of " + ", ".join(values)
    )
    return value


def only(data, keys):
    require(
        type(data) is dict and not set(data).difference(keys),
        "Unknown or malformed fields. See the protocol.",
    )


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def decode(data):
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), "Duplicate JSON key.")
        return dict(pairs)

    return json.loads(data, object_pairs_hook=unique)


def design(brief):
    """Compile a goal into a structured workflow. The teaching agent supplies subject content."""
    only(
        brief,
        (
            "goal",
            "outcome",
            "kind",
            "experience",
            "minutes",
            "constraints",
            "opening",
            "verification",
            "review_days",
            "units",
            "steps",
            "rationale",
        ),
    )
    kind = choices(brief.get("kind", "explain"), FORMATS)
    prior = choices(
        brief.get("experience", "unknown"),
        ("unknown", "new", "familiar", "experienced"),
    )
    minutes = number(brief.get("minutes", 25), 5, 480)
    automatic = {
        "unknown": "conversation",
        "new": "example",
        "familiar": "prediction",
        "experienced": "challenge",
    }
    opening = choices(brief.get("opening", automatic[prior]), OPENINGS)
    policy = choices(
        brief.get("verification", "optional"), ("off", "optional", "required")
    )
    delay = number(brief.get("review_days", 0), 0, 3650)
    goal = text(brief.get("goal"))
    outcome = text(brief.get("outcome"))
    default = [{"id": "focus", "title": goal, "outcome": outcome}]
    units = brief.get("units", default)
    require(type(units) is list and 1 <= len(units) <= 100, "Provide one to 100 units.")
    resolved = {}
    for item in units:
        only(item, ("id", "title", "outcome", "needs"))
        uid = identifier(item.get("id"))
        require(uid not in resolved, "Duplicate unit.")
        needs = item.get("needs", [])
        require(
            type(needs) is list
            and all(identifier(k) in resolved for k in needs)
            and len(set(needs)) == len(needs),
            "Prerequisites must be unique earlier units.",
        )
        resolved[uid] = {
            "title": text(item.get("title")),
            "outcome": text(item.get("outcome")),
            "needs": needs,
        }
    model, practice, transfer = FORMATS[kind]
    actions = {
        "open": START[opening],
        "model": model,
        "practice": practice,
        "transfer": transfer,
        "feedback": "Discuss one observation that changes the next attempt.",
        "reflect": "Record what changed, what is uncertain and what to try next.",
    }
    default_steps = ["open", "practice", "feedback", "reflect"]
    if minutes >= 15 and opening != "example" and prior != "experienced":
        default_steps.insert(1, "model")
    if minutes >= 25 or prior == "experienced":
        default_steps.insert(-1, "transfer")
    steps = brief.get("steps", default_steps)
    require(
        type(steps) is list
        and len(steps) >= 2
        and all(type(k) is str and k in actions for k in steps)
        and steps[0] == "open"
        and "practice" in steps
        and len(set(steps)) == len(steps),
        "Steps must start with open, include practice, and use each move at most once.",
    )
    require(len(steps) <= minutes, "Choose fewer steps or more time.")
    weights = {
        "open": 2 if opening in ("example", "challenge") else 1,
        "model": 2,
        "practice": 4,
        "feedback": 1,
        "transfer": 2,
        "reflect": 1,
    }
    shares = {
        step: 1
        + (minutes - len(steps)) * weights[step] // sum(weights[x] for x in steps)
        for step in steps
    }
    shares["practice"] += minutes - sum(shares.values())
    return {
        "goal": goal,
        "outcome": outcome,
        "kind": kind,
        "experience": prior,
        "minutes": minutes,
        "constraints": text(brief.get("constraints", "No additional constraints.")),
        "rationale": text(
            brief.get(
                "rationale", f"{prior} experience, {kind} goal, {minutes} minutes."
            )
        ),
        "opening": opening,
        "verification": policy,
        "review_days": delay,
        "units": resolved,
        "session": [
            {"step": k, "minutes": shares[k], "purpose": actions[k]} for k in steps
        ],
    }


def clock():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def instant(value):
    parsed = datetime.fromisoformat(text(value))
    require(parsed.tzinfo is not None, "A timezone is required.")
    return parsed.astimezone(timezone.utc)


def evidence(events, plan):
    """An invalidated check cannot be turned into a pass by a summary."""
    units = {
        k: {
            "observations": 0,
            "verified": False,
            "practiced": False,
            "due": None,
            "next": None,
            "last": None,
            "independent_passes": 0,
            "independent_misses": 0,
            "assisted": 0,
        }
        for k in plan["units"]
    }
    checks = {}
    removed = {e["data"]["attempt"] for e in events if e["op"] == "void"}
    pending = None
    for e in events:
        data = e["data"]
        op = e["op"]
        seq = e["seq"]
        if op == "observe":
            u = units[data["unit"]]
            u["observations"] += 1
            u.update(last=seq, next=data["next"])
            if data["activity"] in ("practice", "transfer"):
                u["practiced"] = True
        elif op == "begin":
            pending = {"attempt": seq, **data, "hints": 0, "submitted": None}
            checks[seq] = pending
        elif op == "hint":
            pending["hints"] += 1
        elif op == "answer":
            pending["submitted"] = seq
        elif op in ("cancel", "mark"):
            assessment = pending
            pending = None
            if op == "cancel" or data["attempt"] in removed:
                continue
            u = units[assessment["unit"]]
            u.update(last=seq)
            if assessment["hints"] or data["assisted"]:
                u["assisted"] += 1
                u["next"] = "practice"
            elif all(data["met"]):
                u["independent_passes"] += 1
                days = plan["review_days"]
                u.update(
                    verified=True,
                    next="ready",
                    due=(instant(e["time"]) + timedelta(days=days)).isoformat()
                    if days
                    else None,
                )
            else:
                u["independent_misses"] += 1
                u.update(verified=False, next="simplify", due=None)
    for uid, unit in plan["units"].items():
        u = units[uid]
        u["blocked_by"] = [k for k in unit["needs"] if not units[k]["can_continue"]]
        complete = u["verified"] or (
            plan["verification"] != "required"
            and u["practiced"]
            and u["next"] == "ready"
        )
        u["can_continue"] = bool(complete and not u["blocked_by"])
    return units, pending, checks, removed


def current(events):
    return next(
        (e["data"]["brief"] for e in reversed(events) if e["op"] == "design"), None
    )


def describe(events, now):
    brief = current(events)
    if brief is None:
        return {
            "rev": 0,
            "action": "design",
            "why": "Define the learner's goal and a concrete outcome.",
        }
    plan = design(brief)
    units, pending, _, _ = evidence(events, plan)
    result = {
        "rev": len(events),
        "plan_version": sum(e["op"] == "design" for e in events),
    }
    if pending:
        result.update(
            action="mark" if pending["submitted"] else "resume", pending=pending
        )
        if pending["submitted"]:
            result["answer"] = events[pending["submitted"] - 1]["data"]["answer"]
        return result
    options = []
    for key, row in units.items():
        if row["blocked_by"]:
            continue
        if row["due"] and instant(now) >= instant(row["due"]):
            options.append((1, key, "review"))
        elif not row["can_continue"]:
            move = row["next"] or plan["opening"]
            if move == "ready":
                move = (
                    "offer_check" if plan["verification"] == "required" else "practice"
                )
            options.append((0 if move == "simplify" else 2, key, move))
    picked = min(options, key=lambda o: o[0]) if options else (3, None, "reflect")
    _, uid, action = picked
    result.update(
        action=action,
        unit=uid,
        goal=plan["goal"],
        outcome=plan["outcome"],
        verification=plan["verification"],
        constraints=plan["constraints"],
        session=plan["session"],
        progress=units,
    )
    if uid:
        result["focus"] = plan["units"][uid]
    if events[-1]["op"] == "pause" and action != "review":
        result["resume_note"] = events[-1]["data"]["resume"]
    if action == "review":
        result["session"] = []  # No hints before a delayed task.
    return result


def check(events, op, data):
    brief = current(events)
    plan = design(brief) if brief else None
    state = evidence(events, plan) if plan else None
    pending = state[1] if state else None
    if op == "design":
        only(data, ("brief", "reason"))
        new = design(data.get("brief"))
        require(
            not pending,
            "Finish or cancel the current check before changing the design.",
        )
        if plan:
            text(data.get("reason"))
            for k, u in plan["units"].items():
                require(
                    new["units"].get(k) == u,
                    "Preserve existing units. Append a new unit for changed requirements.",
                )
            require(
                plan["review_days"] == new["review_days"],
                "Keep the original review schedule for existing evidence.",
            )
        return
    require(plan, "Design this course first.")
    require(op in OPS, "Unknown operation.")
    only(data, OPS[op])
    units, _, checks, removed = state
    if op == "pause":
        text(data.get("resume"))
        return
    if op == "void":
        require(not pending, "Complete the active check before invalidating evidence.")
        a = number(data.get("attempt"), 1, len(events))
        require(
            a in checks
            and a not in removed
            and any(e["op"] == "mark" and e["data"]["attempt"] == a for e in events),
            "No valid mark to void.",
        )
        text(data.get("reason"))
        return
    if op in ("begin", "observe"):
        require(not pending, "Finish or cancel the pending check first.")
        key = identifier(data.get("unit"))
        require(
            key in units and not units[key]["blocked_by"],
            "Missing unit or unmet prerequisites.",
        )
        if op == "observe":
            activity = choices(
                data.get("activity"),
                (
                    "conversation",
                    "diagnostic",
                    "example",
                    "practice",
                    "transfer",
                    "feedback",
                    "reflection",
                ),
            )
            text(data.get("evidence"), 20000)
            move = choices(data.get("next"), MOVES)
            if move == "ready":
                require(
                    activity in ("practice", "transfer"),
                    "A diagnostic or explanation cannot complete a unit.",
                )
            return
        require(plan["verification"] != "off", "Checks are disabled in this workflow.")
        task = text(data.get("task"), 8000)
        criteria = data.get("criteria")
        require(
            type(criteria) is list
            and 1 <= len(criteria) <= 8
            and len({text(c, 400) for c in criteria}) == len(criteria),
            "Provide 1–8 distinct criteria before seeing the answer.",
        )

        def normalize(s):
            return " ".join(s.casefold().split())

        require(
            all(normalize(old["task"]) != normalize(task) for old in checks.values()),
            "Use a new task.",
        )
        return
    require(
        pending and number(data.get("attempt"), 1, len(events)) == pending["attempt"],
        "Wrong or missing active attempt.",
    )
    if op == "cancel":
        text(data.get("reason"))
    elif op == "mark":
        require(pending["submitted"], "Record the learner's answer first.")
        criteria = data.get("met")
        require(
            type(criteria) is list
            and len(criteria) == len(pending["criteria"])
            and all(type(v) is bool for v in criteria),
            "One boolean per criterion is required.",
        )
        require(type(data.get("assisted")) is bool, "Declare assistance.")
        require(
            not pending["hints"] or data["assisted"],
            "A recorded hint precludes independent success.",
        )
        text(data.get("basis"), 4000)
    else:
        require(not pending["submitted"], "The answer is already submitted.")
        text(data.get("help" if op == "hint" else "answer"), 30000)


def validate(entry, previous):
    only(entry, ("format", "op", "data", "seq", "time"))
    require(
        entry.get("format") == VERSION and entry.get("seq") == len(previous) + 1,
        "Unexpected schema or sequence number.",
    )
    t = instant(entry.get("time"))
    require(
        not previous or t >= instant(previous[-1]["time"]), "Clock moved backwards."
    )
    check(previous, text(entry.get("op")), entry.get("data"))


def dbpath(directory, course):
    return directory / (identifier(course) + ".sqlite3")


def run(directory, course, verb, payload=None, now=None):
    """Each write has an expected revision. Serializing writers prevents silent overwrites."""
    path = dbpath(directory, course)
    now = now or clock()
    create = verb in ("apply", "import")
    require(
        not path.is_symlink() and not directory.is_symlink(),
        "Use a local directory and regular files.",
    )
    if not path.is_file() and not create:
        if verb == "today":
            return describe([], now)
        raise Invalid("No journal for this course.")
    if create:
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        ignored = directory / ".gitignore"
        if not ignored.exists():
            with ignored.open("x", encoding="utf-8") as f:
                f.write("*\n")
    conn = sqlite3.connect(path, timeout=5)
    try:
        conn.execute("PRAGMA trusted_schema=OFF")
        # Keep the schema even when the first import is rejected. All learner
        # events, including the first batch, still commit in one transaction.
        if create:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, entry TEXT NOT NULL)"
            )
        with conn:
            conn.execute("BEGIN IMMEDIATE" if create else "BEGIN")
            events = [
                decode(v)
                for (v,) in conn.execute("SELECT entry FROM events ORDER BY seq")
            ]
            for i, e in enumerate(events, 1):
                require(
                    e["format"] == VERSION and e["seq"] == i,
                    "Invalid journal sequence or schema.",
                )
            if verb == "today":
                return describe(events, now)
            if verb == "export":
                return {"format": VERSION, "events": events}
            if verb == "import":
                only(payload, ("format", "events"))
                require(
                    not events and payload.get("format") == VERSION,
                    "Import into an empty course with matching format.",
                )
                entries = payload.get("events")
                require(
                    type(entries) is list and entries, "Expected a nonempty event list."
                )
            else:
                require(verb == "apply", "Unknown command.")
                only(payload, ("rev", "op", "data"))
                require(
                    type(payload.get("rev")) is int and payload["rev"] == len(events),
                    "Stale revision. Read today and reconcile before retrying.",
                )
                entries = [
                    {
                        "format": VERSION,
                        "seq": len(events) + 1,
                        "time": now,
                        "op": payload.get("op"),
                        "data": payload.get("data"),
                    }
                ]
            for e in entries:
                validate(e, events)
                conn.execute("INSERT INTO events VALUES (?,?)", (e["seq"], encode(e)))
                events.append(e)
            return describe(events, now)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Design, adapt and resume a local learning workflow."
    )
    parser.add_argument(
        "--store", type=Path, default=Path(".tutor"), help="Private state directory"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("preview", "today", "apply", "export", "import"):
        p = sub.add_parser(cmd)
        if cmd != "preview":
            p.add_argument("course")
        if cmd in ("preview", "apply", "import"):
            p.add_argument(
                "--file", default="-", help="Read UTF-8 JSON from this file or stdin"
            )
        if cmd == "export":
            p.add_argument("--to", required=True, type=Path)
    args = parser.parse_args()
    try:
        payload = None
        if hasattr(args, "file"):
            raw = (
                sys.stdin.buffer.read()
                if args.file == "-"
                else Path(args.file).read_bytes()
            )
            payload = decode(raw.decode("utf-8-sig"))
        if args.command == "preview":
            result = design(payload)
        else:
            result = run(args.store, args.course, args.command, payload)
        if args.command == "export":
            with args.to.open("x", encoding="utf-8") as f:
                f.write(encode(result) + "\n")
            result = {
                "events": len(result["events"]),
                "exported": str(args.to),
                "private": True,
            }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (
        ValueError,
        TypeError,
        AttributeError,
        OSError,
        sqlite3.Error,
        KeyError,
        OverflowError,
    ) as exc:
        print(encode({"error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
