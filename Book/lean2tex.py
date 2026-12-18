#!/usr/bin/env python3
"""Make Book/leancompanion.tex, the book's final part, from the Lean companion.

Source:  Lean/haskell-proof-companion.md (the same source as the companion's
         own PDF and its web pages)
Output:  Book/leancompanion.tex, included by root.tex after the appendices.
         It is committed, so building the book needs LaTeX only, not pandoc.

    python3 Book/lean2tex.py

Admin/pdf/make-pdfs.sh companion runs this after building the companion PDF.

The companion's title becomes the part title. Its opening paragraphs and
first four sections become an "Introduction" chapter, and each later section
a chapter, as on the website. In the book:

- headings get ids prefixed "lean-", so they can't clash with the book's
  labels, and the companion's internal links follow;
- links to the online book (.../haskellcraft/9.html#genPrf) become plain
  text, as other cross-references are in this PDF; links to .lean files and
  the README go to GitHub;
- images come from Lean/HaskellCraft/Images.

The Unicode symbols in the Lean code are mapped to LaTeX in leandefs.tex,
since the book is built with pdflatex; root.tex inputs it in the preamble.
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "Lean" / "haskell-proof-companion.md"
OUT = ROOT / "Book" / "leancompanion.tex"
GH_LEAN = "https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean"
SITE = "https://simonjohnthompson.github.io/haskellcraft/"
PANDOC = "/opt/homebrew/bin/pandoc" if Path("/opt/homebrew/bin/pandoc").exists() else "pandoc"
INTRO_SECTIONS = {"Translating definitions to Lean", "Formalising proofs in Lean", "Our approach", "Overview"}


def slug(text):
    """GitHub-style heading id, as the companion's own links use."""
    text = text.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def main():
    lines = SRC.read_text().splitlines(keepends=True)
    title = lines[0].removeprefix("# ").strip()
    body = []
    in_code = False
    for line in lines[1:]:
        if line.startswith("```"):
            in_code = not in_code
        m = None if in_code else re.match(r"(#+) (.*?)\s*$", line)
        if m:
            level, text = len(m.group(1)), m.group(2)
            if level == 2 and text in INTRO_SECTIONS:
                level = 3
            line = f"{'#' * level} {text} {{#lean-{slug(text)}}}\n"
        body.append(line)
    text = "## Introduction {#lean-introduction}\n\n" + "".join(body)

    text = re.sub(r"\]\(#([^)]+)\)", r"](#lean-\1)", text)
    # Links into the online book: keep the words, drop the link.
    text = re.sub(r"\[([^\]]+)\]\(" + re.escape(SITE) + r"[^)]*\)", r"\1", text)
    text = re.sub(r"\]\(HaskellCraft/([A-Za-z0-9]+\.lean)\)", rf"]({GH_LEAN}/HaskellCraft/\1)", text)
    text = re.sub(r"\]\(README\.md\)", f"]({GH_LEAN}/README.md)", text)
    text = re.sub(r"\]\(HaskellCraft/Images/", "](../Lean/HaskellCraft/Images/", text)

    r = subprocess.run(
        [PANDOC, "--from=markdown-implicit_figures", "--to=latex",
         "--top-level-division=chapter", "--shift-heading-level-by=-1",
         "--syntax-highlighting=none", "--wrap=preserve"],
        input=text, capture_output=True, text=True, check=True)
    latex = r.stdout
    # Code: wrapping, slightly smaller Verbatim (fvextra) in place of verbatim.
    latex = latex.replace("\\begin{verbatim}", "\\begin{leancode}").replace("\\end{verbatim}", "\\end{leancode}")

    OUT.write_text(
        "% Generated from Lean/haskell-proof-companion.md by Book/lean2tex.py:\n"
        "% edit the companion, not this file.\n"
        "\\cleardoublepage\n"
        f"\\addcontentsline{{toc}}{{part}}{{{title}}}\n"
        f"\\part*{{{title}}}\n"
        "\\label{leanPart}\n"
        "\\setcounter{secnumdepth}{-1}\n\n"
        + latex
        + "\n\\setcounter{secnumdepth}{2}\n"
    )
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
