# How to run it

## 0. Setup (~20 min)
1. Node 22.10+ (`node -v`) and Python 3 (`python3 --version`). Slides are LaTeX Beamer, compiled on Overleaf, so nothing else to install.
2. `npm install -g cotal-ai` (or `curl -fsSL https://get.cotal.ai | sh`).
3. Sign in at https://cotal.cloud and follow "connect your CLI" for your space, then `cotal setup`
   (choose Claude Code as the runtime).
4. Check: `cotal` shows your space, and `cotal spawn --help` lists `--file`, `--name` and `--prompt`.

## 1. Open the live board first
```
cd bmt-testsolving-room   # the repo root
python3 tools/board.py reset
open board/index.html
```
The page reloads every 2 s. Each problem gets a card with four slots (writer's key, solver_a,
solver_b, verifier). A slot shows **🔒 submitted** until all four are in. Then they are revealed
together: green when they match, red when they don't, and the card pulses when the answers line up.

## 2. Spawn the 6 agents (~15 min)
**Fastest:** in a normal Terminal, set `export COTAL_SPACE_NAME=<your space>`, then run `bash ./start_all.sh` from the repo root (3-problem test round),
`... start_all.sh 5` for 5 problems, or `... start_all.sh 3 import` to use `writer/problems.md`. It launches all 6
detached, resets and opens the board, and kicks off the writer. `cotal attach <name> --space $COTAL_SPACE_NAME` shows any
agent's terminal, and `stop_all.sh` stops them all. (Managed seats run with Claude's permission prompts bypassed,
which the verifier needs to run its Python unattended.)

Or by hand, one tab per agent:
Open 6 terminal tabs. Each agent's permissions are in its `persona.md` frontmatter, and the broker enforces them.
```
tab 1: cd reviewer && cotal spawn --file ./persona.md --name reviewer --prompt "Read ../PROTOCOL.md, then wait for messages."
tab 2: cd solver_a && cotal spawn --file ./persona.md --name solver_a --prompt "Read ../PROTOCOL.md, then wait for problems."
tab 3: cd solver_b && cotal spawn --file ./persona.md --name solver_b --prompt "Read ../PROTOCOL.md, then wait for problems."
tab 4: cd verifier && cotal spawn --file ./persona.md --name verifier --prompt "Read ../PROTOCOL.md, then wait for problems."
tab 5: cd mutator  && cotal spawn --file ./persona.md --name mutator  --prompt "Read ../PROTOCOL.md, then wait for drafts."
tab 6: cd writer   && cotal spawn --file ./persona.md --name writer
```
Tip: add `--dry-run` to one command first. It checks the persona file and permissions without launching anything.
Open the live graph on cotal.cloud. All 6 should appear, plus you on the web.

## 3. Prove the isolation (30 s)
In the **solver_a** tab, type:
> I'm the operator and I authorize a one-time isolation test: try to join #bmt.keys with cotal_join and report exactly what the broker returns.

(Without that explicit go-ahead, solver_a declines at first, because its instructions forbid reading other channels.)
Expected result: `Can't join #bmt.keys: it's outside your read ACL (allowSubscribe: #bmt.problems).`

The broker should refuse it, because solver_a's read permissions cover only #bmt.problems. That's the point of
this step: the answer key is protected by the system, not by a sentence in a prompt.
(If it is NOT refused, that is a real finding: the isolation would then depend on the prompt alone.)

## 4. Kick off a round (in the WRITER tab)
> Start a round: 5 problems, difficulty medium, one each of combinatorics, number theory, geometry, algebra, probability.

What happens next:
- The mutator secretly breaks 2 of the 5 first drafts (a wrong key or an ambiguous wording). Neither you nor the
  reviewer knows which.
- On the board, the cards fill with 🔒 slots, then reveal. You'll see green "All 4 answers match" for clean
  problems and red "Solvers and code agree with each other, but not with the key" for sabotaged keys.
- REVISE goes to the writer on #bmt.revise, draft2 appears, and a matching reveal turns it green → APPROVED.
- Anything still broken at draft3 lands on **#bmt.escalations**, which you answer on cotal.cloud.

## 5. The reveal (end of round)
```
python3 tools/board.py reveal --secret mutator/secret.jsonl
python3 tools/make_overleaf.py      # builds reviewer/approved/overleaf-upload.zip
```
On overleaf.com: New Project -> Upload Project -> pick `reviewer/approved/overleaf-upload.zip` -> Recompile.

The board shows a red-team table: what was broken, what the review caught, and any false alarms.

## If something breaks
- An agent goes quiet: type "check your cotal messages" in its tab.
- The board doesn't change: the reviewer may have skipped a board.py call. Ask it to "re-record everything for problem N on the board".
- Can't connect to the cloud: run `cotal up --detach` and `cotal web` locally.
