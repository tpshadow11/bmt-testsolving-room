# BMT Testsolving Room

A multi-agent system that testsolves competition math problems the way a math tournament does: problems are
written, solved blind by independent solvers, checked against the answer key, and approved or sent back.
Six Claude agents run on the [Cotal](https://cotal.ai) agent network, and one human watches and settles
anything the agents can't.

It's inspired by the problem review at the Berkeley Math Tournament (BMT), where I'm a test organizer. It is a
personal project, not an official BMT tool, and it should only be fed public or past problems.

![The live board after round 1: a red-team reveal table above per-problem cards with the key and three independent answers](docs/board-round1.png)

## The two ideas

1. **Measure the review with errors nobody has seen.** A *mutator* agent secretly breaks 40% of first drafts at
   random (a plausible wrong key, or a rewording with two readings) and records what it did in a private file.
   At the end of a round, the board compares that record with the reviewer's verdicts and reports a catch rate.
2. **Hide answer keys with permissions, not prompts.** Each agent's read and post permissions live in its persona
   frontmatter and are enforced by the Cotal broker. Solvers can read only `#bmt.problems` and post only to their
   own answer channel; only the reviewer can read `#bmt.keys`. When a solver is told to join the keys channel, the
   broker refuses: `Can't join #bmt.keys: it's outside your read ACL (allowSubscribe: #bmt.problems).`

## Agents

| Agent | Model | Job |
|---|---|---|
| writer | Opus | Writes problems and answer keys, and revises them on request |
| mutator | Sonnet | Red team: passes drafts on, secretly breaking 40% of first drafts |
| solver_a | Opus | Solves each problem blind, by reasoning |
| solver_b | Sonnet | Solves each problem two different ways and flags any disagreement |
| verifier | Sonnet | Writes and runs a Python brute force for each problem, computing every reading when the wording allows more than one |
| reviewer | Opus | Compares the key with the three answers; approves, sends back with a diagnosis (up to 2 times), or escalates to the human; updates the live board; writes approved problems as Beamer slides |

[PROTOCOL.md](PROTOCOL.md) is the contract every agent follows: channels, permissions, and message formats.

## Results from two rounds

| Round | What the mutator broke | What the review did |
|---|---|---|
| 1 (3 problems) | A wrong key (12 → 24) and an ambiguous rewording ("legs 20 and 21" → "two sides 20 and 21") | Caught both. The verifier also found a real ambiguity nobody planted ("rearranged" could exclude BANANA itself: 11 vs. 12), which forced a third draft. |
| 2 (5 problems) | A wrong key (257 → 281) and a dice-triangle problem that no longer excluded degenerate triangles (37/72 vs. 13/18) | Caught both, with 0 false alarms on the three clean problems |

Overall: 4/4 planted defects caught, and 8/8 problems approved with correct answers (each checked by hand).
[examples/](examples/) has the reviewer's log, the approved Beamer slides, and the Python checks the verifier wrote.
Two rounds is a demonstration, not a reliable catch rate.

## Known issue: restarted agents can redo old work

After round 2 the board reported "caught 2/4". The cause: when the agents were restarted, the fresh mutator and
reviewer were shown round 1's messages from channel history and treated them as new work, and the board merged both
rounds because both number their problems from 1. Each round's own log shows every defect caught. The fix is to
give work items unique run IDs and have worker agents ignore history from before they joined.

## Limitations

- Cotal doesn't restrict direct messages, so an agent *could* still DM another; only the prompt prevents it.
  That's why every answer goes on a permission-locked channel instead.
- All agents share one machine, so the filesystem isn't isolated. The reviewer is only asked not to read `mutator/`.
- The board updates only when the reviewer calls `tools/board.py`. A small listener on `#bmt.answers.>` would
  remove that dependency.

## Run it

See [RUN.md](RUN.md). In short: install the Cotal CLI, `export COTAL_SPACE_NAME=<your space>`, then
`bash ./start_all.sh 5` launches all six agents, opens the live board, and starts a 5-problem round.
After the round, `python3 tools/board.py reveal --secret mutator/secret.jsonl` shows the red-team table.

## Layout

```
PROTOCOL.md            channels, permissions and message formats
RUN.md                 setup and a full walkthrough
start_all.sh stop_all.sh
tools/board.py         live board generator (board/index.html)
tools/make_overleaf.py builds an Overleaf-ready Beamer deck from approved slides
writer/ mutator/ solver_a/ solver_b/ verifier/ reviewer/   one persona.md per agent
writer/problems.md     public problems for import mode
examples/              outputs from the two rounds above
docs/                  board screenshot
```
