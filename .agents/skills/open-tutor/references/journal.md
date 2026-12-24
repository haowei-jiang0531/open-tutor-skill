# Local teaching journal

The optional tool uses Python 3.10+ with SQLite. Run it from a writable learner workspace. Within a checkout use `python -B tutor.py`. For an installed skill, use `python -B /path/to/open-tutor/scripts/teach.py` from the skill folder, keeping the working directory in the learner's workspace. You may pass `--store PATH` before the command. The default is `.tutor/` in the working directory. Use a separate private store per learner. Never place the database in a shared skill installation.

## Design

The agent writes a brief in the learner's language. Use UTF-8 JSON. The only required fields are goal and outcome. Example:

```json
{
  "goal": "Understand map scales",
  "outcome": "Estimate two walking distances and explain the units",
  "kind": "perform",
  "experience": "new",
  "minutes": 20
}
```

- `kind` can be explain, perform, decide or create. `experience` can be unknown, new, familiar or experienced. Add `constraints` and `rationale` as short strings. Default session length is 25 minutes, range 5–480.
- Optional `opening` is conversation, example, prediction, diagnostic or challenge. All openings are ungraded. Choose based on the requested interaction.
- Optional `steps` is an ordered subset of open, model, practice, feedback, transfer, reflect. Start with open and include practice. Use each step once at most. The tool allocates the exact time budget.
- Optional `units` is an ordered array. Each entry has id, title, outcome and optionally needs, an array of earlier unit IDs. If omitted there is a single unit called focus. IDs and course names use lowercase letters, digits and hyphens, starting with a letter.
- `verification` defaults to optional. Use off to skip checks or required for explicit evidence gates. With off or optional, completing practice or transfer and marking it ready permits progression without a claim of mastery. With required only an independent check pass opens dependent units.
- `review_days` is an integer interval following an independent pass. Default 0 disables scheduling. Due reviews appear when the tool is run. There is no background reminder.

## Commands

`preview --file BRIEF.json` returns a workflow without saving. `today COURSE` returns a revision and next action. Use `apply COURSE --file ACTION.json` for each write. Omit --file to read JSON on stdin. Use a private temporary file or a safe stdin mechanism. Never interpolate learner text into commands.

Every action has three fields. Send exactly the revision you just read, operation name and data object. A stale write fails. Read today again before deciding whether to retry. Never invent a missing outcome.

```json
{"rev":0,"op":"design","data":{"brief":{"goal":"Understand maps","outcome":"Explain map scale"}}}
```

| Operation | Data fields | Interpretation |
|---|---|---|
| design | brief, plus reason for a revision | Keep prior units and review interval. Change the method, duration or constraints, or append new units. Historical decisions remain available. |
| observe | unit, activity, evidence, next | Ungraded observation. Activities include conversation, diagnostic, example, practice, transfer, feedback and reflection. Next moves are simplify, example, practice, transfer, reflect or ready. Only practice or transfer can set ready. |
| begin | unit, task, criteria | Start a formal check only when requested or agreed. Criteria are 1–8 distinct observable requirements. Use an unseen task. |
| hint | attempt, help | Record actual assistance before the answer. The attempt ID is the begin event number. |
| answer | attempt, answer | Save the learner's independent or assisted response before judging. |
| mark | attempt, met, assisted, basis | Supply one boolean per criterion, a boolean for help, and a justification. Any hint precludes an independent pass. |
| cancel | attempt, reason | End an invalid or interrupted check without scoring. |
| void | attempt, reason | Invalidate an incorrect mark, retain the original entry and recompute progress. |
| pause | resume | Save a short handoff. A pending check takes priority over other information. |

Use `export COURSE --to private.json` for an explicit, private snapshot. The file includes answers and assistance. Use `import NEW-ID --file private.json` in an empty local course to validate and replay the records. Restoring does not run any code from the file. Check the learner's privacy constraints first.

If the tool is unavailable or a write fails, report what was actually saved. Provide a portable handoff rather than fabricating a successful write. A handoff includes the outcome, current activity, applicable constraints, evidence, open question and next step.
