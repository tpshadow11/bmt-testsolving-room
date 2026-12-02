#!/usr/bin/env python3
"""Live testsolving board for the BMT demo.

The reviewer calls this after every message it receives. Each call appends one
event to board/events.jsonl and regenerates board/index.html. The page reloads
itself every 2 seconds, so keep it open in a browser while the agents work.

Answers stay hidden ("submitted") until the writer's key and all three
independent answers (solver_a, solver_b, verifier) are in. Then the card
reveals them together and shows whether they match.

Usage (paths relative to the bmt-testsolve-v2 folder):
  python3 tools/board.py statement --problem 2 --draft 1 --text "How many ..."
  python3 tools/board.py submit    --problem 2 --draft 1 --who solver_a --answer 24 \
                                   --confidence high --notes none
  python3 tools/board.py verdict   --problem 2 --draft 1 --outcome REVISE --reason "key wrong"
  python3 tools/board.py reveal    --secret mutator/secret.jsonl     # end of round, human only
  python3 tools/board.py render                                       # just redraw
  python3 tools/board.py reset                                        # clear the board

--who is one of: key, solver_a, solver_b, verifier
--outcome is one of: APPROVED, REVISE, REJECTED, ESCALATED
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOARD = ROOT / "board"
EVENTS = BOARD / "events.jsonl"
PAGE = BOARD / "index.html"

SLOTS = ["key", "solver_a", "solver_b", "verifier"]
SLOT_LABEL = {
    "key": "Writer's key",
    "solver_a": "solver_a (Opus)",
    "solver_b": "solver_b (Sonnet)",
    "verifier": "verifier (code)",
}
OUTCOMES = {"APPROVED", "REVISE", "REJECTED", "ESCALATED"}


# ---------------------------------------------------------------- events ---
def append(event: dict) -> None:
    BOARD.mkdir(parents=True, exist_ok=True)
    event["t"] = time.time()
    with EVENTS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")


def load() -> list[dict]:
    if not EVENTS.exists():
        return []
    out = []
    for line in EVENTS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


# ------------------------------------------------------------- answers -----
def norm(ans: str | None):
    """Normalize an answer so '24', ' 24 ', '24.0' and '48/2' compare equal."""
    if ans is None:
        return None
    s = str(ans).strip().lower().replace(" ", "").replace(",", "")
    s = s.strip("$")
    try:
        return ("num", Fraction(s))
    except (ValueError, ZeroDivisionError):
        pass
    m = re.fullmatch(r"(-?\d+)/(-?\d+)", s)
    if m and int(m.group(2)) != 0:
        return ("num", Fraction(int(m.group(1)), int(m.group(2))))
    return ("str", s)


# --------------------------------------------------------------- state -----
def build_state(events: list[dict]):
    drafts: dict[tuple[int, int], dict] = {}
    secret = None
    for e in events:
        kind = e.get("kind")
        if kind == "reveal":
            secret = e.get("entries", [])
            continue
        if kind == "reset":
            drafts.clear()
            secret = None
            continue
        p, d = int(e.get("problem", 0)), int(e.get("draft", 0))
        cur = drafts.setdefault((p, d), {
            "problem": p, "draft": d, "statement": "", "subs": {},
            "verdict": None, "first": e["t"], "last": e["t"], "reveal_t": None,
        })
        cur["last"] = e["t"]
        if kind == "statement":
            cur["statement"] = e.get("text", "")
        elif kind == "submit":
            cur["subs"][e["who"]] = e
            if cur["reveal_t"] is None and all(s in cur["subs"] for s in SLOTS):
                cur["reveal_t"] = e["t"]
        elif kind == "verdict":
            cur["verdict"] = e
    return drafts, secret


def analyse(card: dict) -> dict:
    subs = card["subs"]
    revealed = card["reveal_t"] is not None
    vals = {s: norm(subs[s]["answer"]) for s in subs}
    def is_flag(note) -> bool:
        n = str(note or "").strip().lower()
        # "none (method: ...)" is working shown by the solver, not an ambiguity flag.
        return not (n in ("", "n/a", "-", "single") or n.startswith("none"))
    flags = [s for s in subs if s != "key" and is_flag(subs[s].get("notes"))]
    res = {"revealed": revealed, "flags": flags, "match": {}, "headline": "", "tone": "wait"}
    if not revealed:
        n = len(subs)
        res["headline"] = f"Waiting for answers: {n}/4 in"
        return res
    key = vals["key"]
    a, b, v = vals["solver_a"], vals["solver_b"], vals["verifier"]
    for s in SLOTS:
        res["match"][s] = vals[s] == key
    if a == b == v == key and not flags:
        res["headline"], res["tone"] = "All 4 answers match", "good"
    elif a == b == v == key:
        res["headline"], res["tone"] = "Answers match, but a reader flagged ambiguity", "warn"
    elif a == b == v:
        res["headline"], res["tone"] = "Solvers and code agree with each other, but not with the key", "bad"
        for s in ("solver_a", "solver_b", "verifier"):
            res["match"][s] = True
        res["match"]["key"] = False
    elif flags:
        res["headline"], res["tone"] = "Answers split and a reader flagged ambiguity: the wording is probably ambiguous", "bad"
    elif a == b:
        res["headline"], res["tone"] = "Both solvers agree; the code differs", "bad"
    elif key == v and (a == key or b == key):
        res["headline"], res["tone"] = "Key and code agree; one solver missed", "warn"
    else:
        res["headline"], res["tone"] = "Answers split: the wording is probably ambiguous", "bad"
    return res


# -------------------------------------------------------------- render -----
CSS = """
:root{--bg:#f6f5f1;--card:#fff;--ink:#1d1d1b;--mute:#6b6a65;--line:#e2e0d8;
--good:#1f7a4d;--goodbg:#e3f3ea;--bad:#b3261e;--badbg:#fbe7e5;--warn:#8a5a00;--warnbg:#fdf1d8;
--lock:#8b8a85;--lockbg:#efeee9;--accent:#3557d4}
@media (prefers-color-scheme:dark){:root{--bg:#141413;--card:#1e1e1c;--ink:#ecebe6;--mute:#9b9a94;
--line:#33322f;--good:#5fd39a;--goodbg:#173326;--bad:#ff8a80;--badbg:#3a1c1a;--warn:#f3c26b;
--warnbg:#3a2e14;--lock:#8b8a85;--lockbg:#262624;--accent:#8ea4ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,sans-serif}
header{padding:22px 28px 10px;display:flex;flex-wrap:wrap;gap:18px;align-items:end;justify-content:space-between}
h1{font-size:22px;margin:0}.sub{color:var(--mute);font-size:13px}
.stats{display:flex;gap:10px;flex-wrap:wrap}
.stat{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px 14px;min-width:92px}
.stat b{display:block;font-size:22px;font-variant-numeric:tabular-nums}.stat span{font-size:12px;color:var(--mute)}
main{padding:8px 28px 40px;display:grid;grid-template-columns:repeat(auto-fill,minmax(460px,1fr));gap:18px}
.problem{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px}
.problem h2{font-size:16px;margin:0 0 4px;display:flex;justify-content:space-between;gap:8px;align-items:center}
.draft{border-top:1px solid var(--line);padding-top:12px;margin-top:12px}
.draft.old{opacity:.62}.draft{border-radius:10px}
.dhead{display:flex;justify-content:space-between;align-items:center;font-size:13px;color:var(--mute);margin-bottom:6px}
.stmt{font-size:14px;margin:0 0 10px}
.slots{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.slot{border-radius:10px;padding:8px 9px;background:var(--lockbg);border:1px solid var(--line);min-height:74px}
.slot .who{font-size:11px;color:var(--mute);text-transform:uppercase;letter-spacing:.03em}
.slot .ans{font-size:22px;font-weight:650;font-variant-numeric:tabular-nums;margin-top:2px;word-break:break-word}
.slot .meta{font-size:11px;color:var(--mute)}
.slot.empty .ans{color:var(--lock);font-size:14px;font-weight:500;margin-top:8px}
.slot.locked .ans{color:var(--lock);font-size:14px;font-weight:500;margin-top:8px}
.slot.ok{background:var(--goodbg);border-color:var(--good)}.slot.ok .ans{color:var(--good)}
.slot.no{background:var(--badbg);border-color:var(--bad)}.slot.no .ans{color:var(--bad)}
.headline{margin-top:10px;padding:8px 11px;border-radius:9px;font-weight:600;font-size:14px}
.headline.good{background:var(--goodbg);color:var(--good)}.headline.bad{background:var(--badbg);color:var(--bad)}
.headline.warn{background:var(--warnbg);color:var(--warn)}.headline.wait{background:var(--lockbg);color:var(--mute);font-weight:500}
.notes{font-size:12px;color:var(--warn);margin-top:6px}
.chip{font-size:11px;font-weight:700;padding:3px 8px;border-radius:99px;letter-spacing:.04em}
.chip.APPROVED{background:var(--goodbg);color:var(--good)}.chip.REVISE{background:var(--warnbg);color:var(--warn)}
.chip.REJECTED,.chip.ESCALATED{background:var(--badbg);color:var(--bad)}
.reason{font-size:12px;color:var(--mute);margin-top:6px}
.fresh{animation:pop 1.6s ease-out}
@keyframes pop{0%{box-shadow:0 0 0 0 var(--good)}40%{box-shadow:0 0 0 8px transparent}100%{box-shadow:none}}
.fresh .slot.ok{animation:glow 1.6s ease-out}
@keyframes glow{0%{transform:scale(1.06)}100%{transform:scale(1)}}
section.reveal{grid-column:1/-1;background:var(--card);border:2px solid var(--accent);border-radius:14px;padding:16px 18px}
table{border-collapse:collapse;width:100%;font-size:13px;margin-top:8px}
td,th{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left}
.empty-state{grid-column:1/-1;color:var(--mute);padding:40px;text-align:center;border:1px dashed var(--line);border-radius:14px}
"""


def esc(x) -> str:
    return html.escape(str(x if x is not None else ""))


def fmt_secs(s: float) -> str:
    s = int(round(s))
    return f"{s // 60}m {s % 60:02d}s" if s >= 60 else f"{s}s"


def render() -> None:
    events = load()
    drafts, secret = build_state(events)
    now = time.time()
    by_problem: dict[int, list[dict]] = {}
    for (p, _d), card in sorted(drafts.items()):
        by_problem.setdefault(p, []).append(card)

    final = {}
    for p, cards in by_problem.items():
        latest = cards[-1]
        final[p] = latest["verdict"]["outcome"] if latest["verdict"] else "IN PROGRESS"
    n_approved = sum(1 for o in final.values() if o == "APPROVED")
    n_revise = sum(1 for c in drafts.values() if c["verdict"] and c["verdict"]["outcome"] == "REVISE")
    n_bad = sum(1 for o in final.values() if o in ("REJECTED", "ESCALATED"))
    full_match = sum(1 for c in drafts.values() if c["reveal_t"] and analyse(c)["tone"] == "good")
    times = []
    for p, cards in by_problem.items():
        if final[p] == "APPROVED":
            times.append(cards[-1]["verdict"]["t"] - cards[0]["first"])
    avg_t = fmt_secs(sum(times) / len(times)) if times else "–"

    parts = [f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="2"><title>BMT testsolving board</title><style>{CSS}</style></head><body>
<header><div><h1>BMT testsolving board</h1>
<div class="sub">Answers stay hidden until the key and all three independent answers arrive, then they're revealed together.
Updated {time.strftime('%H:%M:%S')}.</div></div>
<div class="stats">
<div class="stat"><b>{len(by_problem)}</b><span>problems</span></div>
<div class="stat"><b>{n_approved}</b><span>approved</span></div>
<div class="stat"><b>{n_revise}</b><span>revisions sent</span></div>
<div class="stat"><b>{n_bad}</b><span>rejected / escalated</span></div>
<div class="stat"><b>{full_match}</b><span>drafts with all 4 matching</span></div>
<div class="stat"><b>{avg_t}</b><span>avg time to approval</span></div>
</div></header><main>"""]

    if secret is not None:
        parts.append(render_reveal(secret, drafts))

    if not by_problem:
        parts.append('<div class="empty-state">No problems yet. The board fills in as soon as the reviewer records the first statement.</div>')

    for p, cards in sorted(by_problem.items()):
        latest = cards[-1]
        chip = final[p]
        chip_html = f'<span class="chip {esc(chip)}">{esc(chip)}</span>' if chip != "IN PROGRESS" else '<span class="chip">IN PROGRESS</span>'
        parts.append(f'<article class="problem"><h2>Problem {p} {chip_html}</h2>')
        for card in reversed(cards):
            parts.append(render_draft(card, old=card is not latest, now=now))
        parts.append("</article>")

    parts.append("</main></body></html>")
    BOARD.mkdir(parents=True, exist_ok=True)
    tmp = PAGE.with_suffix(".tmp")
    tmp.write_text("".join(parts), encoding="utf-8")
    tmp.replace(PAGE)


def render_draft(card: dict, old: bool, now: float) -> str:
    a = analyse(card)
    fresh = a["revealed"] and card["reveal_t"] and now - card["reveal_t"] < 6
    cls = "draft" + (" old" if old else "") + (" fresh" if fresh else "")
    v = card["verdict"]
    vchip = f'<span class="chip {esc(v["outcome"])}">{esc(v["outcome"])}</span>' if v else ""
    out = [f'<div class="{cls}"><div class="dhead"><span>draft {card["draft"]}</span>{vchip}</div>']
    out.append(f'<p class="stmt">{esc(card["statement"]) or "<i>statement not recorded yet</i>"}</p><div class="slots">')
    for s in SLOTS:
        sub = card["subs"].get(s)
        if sub is None:
            out.append(f'<div class="slot empty"><div class="who">{esc(SLOT_LABEL[s])}</div><div class="ans">waiting…</div></div>')
        elif not a["revealed"]:
            out.append(f'<div class="slot locked"><div class="who">{esc(SLOT_LABEL[s])}</div><div class="ans">🔒 submitted</div></div>')
        else:
            ok = a["match"].get(s)
            conf = sub.get("confidence")
            meta = f'confidence {esc(conf)}' if conf and s != "key" else ""
            out.append(f'<div class="slot {"ok" if ok else "no"}"><div class="who">{esc(SLOT_LABEL[s])}</div>'
                       f'<div class="ans">{esc(sub["answer"])}</div><div class="meta">{meta}</div></div>')
    out.append("</div>")
    out.append(f'<div class="headline {a["tone"]}">{esc(a["headline"])}</div>')
    if a["revealed"]:
        for s in a["flags"]:
            out.append(f'<div class="notes">⚑ {esc(s)}: {esc(card["subs"][s].get("notes"))}</div>')
    if v and v.get("reason"):
        out.append(f'<div class="reason">Reviewer: {esc(v["reason"])}</div>')
    out.append("</div>")
    return "".join(out)


def render_reveal(secret: list[dict], drafts: dict) -> str:
    rows, caught, broken, false_alarm, clean = [], 0, 0, 0, 0
    for s in secret:
        p, d = int(s.get("problem", 0)), int(s.get("draft", 1))
        mut = s.get("mutation", "none")
        card = drafts.get((p, d))
        outcome = card["verdict"]["outcome"] if card and card["verdict"] else "no verdict"
        flagged = outcome in ("REVISE", "REJECTED", "ESCALATED")
        if mut != "none":
            broken += 1
            caught += flagged
            result = "✅ caught" if flagged else "❌ missed"
        else:
            clean += 1
            false_alarm += flagged
            result = "⚠ revised anyway" if flagged else "✅ passed clean"
        rows.append(f"<tr><td>Problem {p} draft {d}</td><td>{esc(mut)}</td><td>{esc(s.get('detail',''))}</td>"
                    f"<td>{esc(outcome)}</td><td>{result}</td></tr>")
    rate = f"{caught}/{broken}" if broken else "–"
    return (f'<section class="reveal"><h2>Red-team reveal: the mutator secretly broke {broken} problem(s), and the review caught {rate}</h2>'
            f'<div class="sub">{false_alarm} of {clean} untouched problems were still sent back for revision '
            f'(either a false alarm or a real mistake by the writer).</div>'
            "<table><tr><th>Problem</th><th>What the mutator did</th><th>Detail</th><th>Reviewer verdict</th><th>Result</th></tr>"
            + "".join(rows) + "</table></section>")


# ----------------------------------------------------------------- cli -----
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    st = sp.add_parser("statement")
    st.add_argument("--problem", type=int, required=True)
    st.add_argument("--draft", type=int, required=True)
    st.add_argument("--text", required=True)

    su = sp.add_parser("submit")
    su.add_argument("--problem", type=int, required=True)
    su.add_argument("--draft", type=int, required=True)
    su.add_argument("--who", choices=SLOTS, required=True)
    su.add_argument("--answer", required=True)
    su.add_argument("--confidence", default="")
    su.add_argument("--notes", default="none")

    ve = sp.add_parser("verdict")
    ve.add_argument("--problem", type=int, required=True)
    ve.add_argument("--draft", type=int, required=True)
    ve.add_argument("--outcome", choices=sorted(OUTCOMES), required=True)
    ve.add_argument("--reason", default="")

    rv = sp.add_parser("reveal")
    rv.add_argument("--secret", required=True)

    sp.add_parser("render")
    sp.add_parser("reset")

    a = ap.parse_args(argv)
    if a.cmd == "statement":
        text = sys.stdin.read().strip() if a.text == "-" else a.text
        append({"kind": "statement", "problem": a.problem, "draft": a.draft, "text": text})
    elif a.cmd == "submit":
        append({"kind": "submit", "problem": a.problem, "draft": a.draft, "who": a.who,
                "answer": a.answer, "confidence": a.confidence, "notes": a.notes})
    elif a.cmd == "verdict":
        append({"kind": "verdict", "problem": a.problem, "draft": a.draft,
                "outcome": a.outcome, "reason": a.reason})
    elif a.cmd == "reveal":
        path = Path(a.secret)
        if not path.is_absolute():
            path = ROOT / path
        entries = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        append({"kind": "reveal", "entries": entries})
    elif a.cmd == "reset":
        if EVENTS.exists():
            EVENTS.unlink()
    render()
    print(f"board updated: {PAGE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
