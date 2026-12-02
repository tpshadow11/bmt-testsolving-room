#!/usr/bin/env python3
"""Build an Overleaf-ready Beamer deck from reviewer/approved/problem<n>.tex frames.

Writes reviewer/approved/main.tex (with \\input for each frame in problem-number order) and
reviewer/approved/overleaf-upload.zip. In Overleaf, choose New Project -> Upload Project,
pick the zip, and compile main.tex (pdfLaTeX).
"""
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APPROVED = ROOT / "reviewer" / "approved"

PREAMBLE = r"""\documentclass[aspectratio=169,12pt]{beamer}
\usetheme{default}
\setbeamertemplate{navigation symbols}{}
\usepackage{amsmath,amssymb}
\usepackage{xcolor}
\title{BMT Testsolving Room}
\subtitle{Approved problems: written, red-teamed, solved by 2 models, checked by code}
\date{\today}
\begin{document}
\frame{\titlepage}
"""


def main() -> None:
    APPROVED.mkdir(parents=True, exist_ok=True)
    frames = sorted(
        (p for p in APPROVED.glob("problem*.tex") if re.fullmatch(r"problem\d+\.tex", p.name)),
        key=lambda p: int(re.search(r"\d+", p.name).group()),
    )
    body = "".join(f"\\input{{{p.stem}}}\n" for p in frames)
    if not frames:
        body = "\\begin{frame}{No approved problems yet}\\end{frame}\n"
    main_tex = APPROVED / "main.tex"
    main_tex.write_text(PREAMBLE + body + "\\end{document}\n", encoding="utf-8")

    zip_path = APPROVED / "overleaf-upload.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(main_tex, "main.tex")
        for p in frames:
            z.write(p, p.name)
        log = APPROVED / "log.md"
        if log.exists():
            z.write(log, "log.md")
    print(f"{len(frames)} slide(s) -> {main_tex}\nupload to Overleaf: {zip_path}")


if __name__ == "__main__":
    main()
