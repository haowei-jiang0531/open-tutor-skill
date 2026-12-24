# Open Tutor

[中文说明](README.zh-CN.md) · [Agent Skill](.agents/skills/open-tutor/SKILL.md) · [Workflow design guide](.agents/skills/open-tutor/references/design.md) · [Journal protocol](.agents/skills/open-tutor/references/journal.md)

Turn a learning goal into a teaching workflow that can change as the learner progresses. Use the skill alone, or add the local Python journal to keep decisions and evidence across sessions.

> “I'm learning to read walking maps. I can spend 20 minutes today. Help me choose between two trails without giving me a test.”

The tutor can start with a simple comparison, let the learner choose, discuss one observation, and end with a short reflection. A different learner might request a challenge first, a self-designed sequence, or an independent check. The method can change without rewriting old evidence.

## Get started

1. Open a checkout with an agent that can read files. The project entry is [AGENTS.md](AGENTS.md). For another workspace, copy the complete [.agents/skills/open-tutor](.agents/skills/open-tutor) directory into the client's supported skill folder. Keep the references and scripts together.
2. Tell the agent your goal and available time. For example, “Use Open Tutor to help me distinguish observation from inference. Start with a conversation, avoid exams and save my progress locally.”
3. To change the approach, say what to keep and what to change. For example, “Keep the outcome. Give me a worked example next time, then let me try a variation.” Resume using the same private workspace and course name.

A client without automatic discovery can read the skill file explicitly. Without file or command access the agent can still teach and return a handoff, but cannot persist a journal.

## Design your own workflow

The agent translates the learning goal into observable outcomes and small units. It picks the opening, learning moves, evidence and fallback strategy. The CLI validates the design and divides the available time across the selected steps. It does not generate subject expertise or grade explanations on its own.

| Decision | Available choices |
|---|---|
| Outcome | Explain a concept, perform a procedure, make a decision or create a product |
| First activity | Conversation, example, prediction, ungraded diagnostic or challenge |
| Session | Use a generated sequence or give an ordered list of steps containing an opening and practice |
| Progress | Skip checks, offer them when appropriate or require independent evidence |
| Follow-up | Change emphasis, append units, schedule reviews, pause, resume or export the journal |

A diagnostic can change where teaching begins. It never creates a failed grade. Guided attempts cannot count as independent passes. If a judgment is invalid, a void event withdraws it while preserving the original entry.

## Try the optional CLI

Python 3.10+ with SQLite. No package installation, network service or API key is required by the CLI. Run from the checkout. Replace `python` with `python3` where needed.

```sh
python tutor.py preview --file examples/maps.json
python tutor.py preview --file examples/editing.json
```

Preview is read-only. To try saving a fictional example, use a fresh course name.

```sh
python tutor.py apply demo --file examples/start-maps.json
python tutor.py today demo
```

Use `python tutor.py --store PATH today demo` to select another private store. Each write uses the current revision. If two sessions collide, read the new state before retrying. The [protocol](.agents/skills/open-tutor/references/journal.md) explains every command, event and setting.

## Privacy and portability

- The journal is local, plain SQLite. Each course has its own file in `.tutor/` by default. The directory has a Git ignore rule. Keep real data in a private location outside any shared checkout. Do not commit exports, answers or credentials.
- The CLI makes no network requests. Your agent or model provider may process what you send it. Avoid including sensitive material in prompts, command output or examples.
- `python tutor.py export demo --to private.json` writes a new file containing all recorded evidence. Move it through a trusted channel. Use `python tutor.py import copy --file private.json` in an empty course, then check `python tutor.py today copy`. An import cannot replace an existing course.
- The tool trusts the instructor's judgments and recorded assistance. It cannot prove what happened outside the session, enforce an exam environment or validate that two tasks are conceptually distinct.

## Development

Run `python -m unittest discover -s tests -v` to test generated and custom sequences, ungraded openings, independent verification, recovery, revisions and isolation. Use fictional material in issues and contributions. See [behavioral checks](tests/behavior.md) for agent-level evaluation.

[MIT License](LICENSE)
