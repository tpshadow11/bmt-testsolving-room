# BMT Testsolving Room v2: shared protocol (every agent follows this)

## Naming
Each problem has a number and a draft: **`problem2-draft1`** means Problem 2, first draft.
After a revision it becomes `problem2-draft2`. (In v1 this was written `P2v1`. P2 was the
problem number, not a role.)

Agent names use underscores: `writer`, `mutator`, `solver_a`, `solver_b`, `verifier`, `reviewer`.

## Who does what
| Agent    | Model  | Job |
|----------|--------|-----|
| writer   | opus   | Writes problems and their answer keys, and fixes them when asked. |
| mutator  | sonnet | Red team. Passes each draft on, but secretly breaks some first drafts so we can measure the review. |
| solver_a | opus   | Solves each problem by careful reasoning. |
| solver_b | sonnet | Solves each problem two different ways, and reports a disagreement between them as a note. |
| verifier | sonnet | Writes and runs a Python brute-force or simulation for each problem. Checks answers with code, not reasoning. |
| reviewer | opus   | Compares the key with the three answers, decides, updates the live board, and writes the slides. |
| human    | –      | Watches cotal.cloud and the board, and decides problems escalated to them on #bmt.escalations. |

## Channels, and who may read and post (enforced by the broker)
The persona file of each agent sets these permissions, and the Cotal broker enforces them.
A solver that tries to join `#bmt.keys` is refused. The rule doesn't depend on the agent
following its instructions.

| Channel                  | Posts              | Reads |
|--------------------------|--------------------|-------|
| #bmt.drafts              | writer             | mutator |
| #bmt.problems            | mutator            | solver_a, solver_b, verifier, reviewer |
| #bmt.keys                | mutator            | reviewer |
| #bmt.answers.solver_a    | solver_a           | reviewer |
| #bmt.answers.solver_b    | solver_b           | reviewer |
| #bmt.answers.verifier    | verifier           | reviewer |
| #bmt.revise              | reviewer           | writer |
| #bmt.approved            | reviewer           | writer |
| #bmt.escalations         | reviewer           | human (on cotal.cloud) |

Direct messages are not covered by these permissions in Cotal, so **no agent sends
answers by DM**. Every answer goes on the agent's own permission-locked channel.

## Message formats (keep these exact so everyone can parse them)
- writer → #bmt.drafts: `ROUND START: count=<n> difficulty=<d>` (once, before the first draft)
- writer → #bmt.drafts: `DRAFT problem<n>-draft<k>: <statement> || KEY=<answer> || SKETCH=<1-3 lines>`
- mutator → #bmt.problems: `PROBLEM problem<n>-draft<k>: <statement>`
- mutator → #bmt.keys: `KEY problem<n>-draft<k>: answer=<x> | sketch=<1-3 lines>`
- solver → own answers channel: `SOLVE problem<n>-draft<k> by <name>: answer=<x> | confidence=<low/med/high> | notes=<ambiguities, or "none">`
- verifier → #bmt.answers.verifier: `VERIFY problem<n>-draft<k>: answer=<x> | method=<one line> | readings=<"single", or "reading A -> x; reading B -> y">`
- reviewer → #bmt.revise: `REVISE problem<n>-draft<k>: published statement=<...> | published key=<...> | problem=<what disagreed and the likely cause>`
- reviewer → #bmt.approved: `APPROVED problem<n> (draft <k>): answer=<x> | solvers 2/2 + verifier`
- reviewer → #bmt.approved: `REJECTED problem<n>: <reason>`
- reviewer → #bmt.escalations: `ESCALATE problem<n>-draft<k>: <the question for the human>`

## Rules
- Solvers and the verifier work independently. They never read, request or mention another agent's answer.
- Only the writer, mutator and reviewer ever see an answer key.
- The mutator never says, anywhere, which problems it changed. Only its private file `mutator/secret.jsonl` records this.
- A problem gets at most 2 revisions (draft1, draft2, draft3). If draft3 still fails, the reviewer escalates to the human.
- Answers are single numbers or simple expressions (fractions allowed).
