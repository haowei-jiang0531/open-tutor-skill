# Designing a reusable learning workflow

## Work backward from the learner's goal

1. Define one observable end product or decision. If the goal is broad, choose an initial outcome and name the assumption. “Understand maps” might mean “Choose a walking route using scale and terrain and explain the tradeoff.”
2. Name evidence of success, including one important boundary or counterexample. Identify which decisions the learner needs to make without help. Decide whether informal practice is enough.
3. Separate indispensable prerequisites from helpful background. Keep a minimal ordered set of units with stable IDs. Add a dependency only if it would be hard to attempt the next action without the earlier skill.
4. Identify constraints such as available time, accessibility, tools or confidentiality. Pick an opening and sequence. Give one reason based on the learner's goal or prior work. If the learner wants only an explanation, skip the journal and answer directly.
5. Design the nearest session in detail and later sessions at a lower resolution. Give each activity a purpose and a time allowance. Keep an adaptable exit condition. A good plan says what new evidence would lead to a different plan.

## Select a route

| Goal | Try this starting activity | Look for | If progress stalls |
|---|---|---|---|
| Explain | Two contrasting cases, then ask for a prediction | A mechanism that predicts a new case | Change the representation or isolate one distinction |
| Perform | A brief demonstration with a visible outcome | The learner can execute and check the important step | Model a smaller related task and remove one support at a time |
| Decide | Compare two options under constraints | The learner can justify a tradeoff and revise it | Vary a single constraint and ask what would change |
| Create | Compare two ways to meet a brief, then make a draft | Deliberate choices serving the intended audience | Shrink the product and request one justified revision |

The agent creates the subject-specific activity and evaluates reasoning. The offline planner apportions time and checks the structure. It does not search the web, generate subject facts or judge the learner. Use reliable domain sources when needed. Distinguish established findings from instructional choices.

## Adapt without changing history

- A starting probe only picks an entry point. “I don't know” is enough to switch to an example. Never score it as failure.
- If the learner is making new observations, give them room. Repeating the same ineffective move suggests a simpler example, prerequisite check or different explanation.
- A success following a demonstration can lead to independent practice on a new variant. Repeating an exposed solution cannot demonstrate transfer.
- For a review, ask before reteaching. Change the context in a way that affects a real decision. If the person only wants exploration, avoid formal tests and mandatory delays.
- To redesign a route, retain the original evidence and stable units. State the reason, revise the next step, and explain what will be tested by the change. A change in learning objective calls for a new unit or course.
- At handoff, include the active unit, last observable action, help received, next action, and any pending answer. Do not prime a scheduled review with its solution.

## A compact design handoff

Give the learner the outcome, constraints, route, a first activity and observable success condition. Include one fallback if the activity is too difficult and one variation if it is too easy. If the learner wants to reuse or edit it, provide a JSON brief conforming to [journal.md](journal.md).
