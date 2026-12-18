#!/usr/bin/env python3
"""Split the Lean proof companion into pages of the online book.

Source:  Lean/haskell-proof-companion.md (and .pdf, and HaskellCraft/Images)
Output:  Website/chapters/lean/  ->  served at .../haskellcraft/lean/

The opening sections (up to "Overview") form lean/index.md; every later
level-2 section becomes a page of its own, with its headings raised one
level. Links are rewritten for the website:

- #anchor           -> page.md#anchor, when the anchor is on another page
- book chapter URLs -> ../N.md#anchor (relative, so they work locally too)
- .lean files, README.md -> GitHub
- HaskellCraft/Images/X.png -> images/X.png (copied)

The PDF is copied beside the pages. Run from anywhere:
    python3 Website/convert/lean2md.py
After changing the companion, rebuild the PDF first
(Admin/pdf/make-pdfs.sh companion), then run this and `mdbook build`.
"""
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Lean" / "haskell-proof-companion.md"
PDF = ROOT / "Lean" / "haskell-proof-companion.pdf"
IMAGES = ROOT / "Lean" / "HaskellCraft" / "Images"
OUT = ROOT / "Website" / "chapters" / "lean"
GH = "https://github.com/simonjohnthompson/haskellcraft"
GH_LEAN = f"{GH}/blob/main/Lean"
SITE = "https://simonjohnthompson.github.io/haskellcraft/"

# Level-2 heading -> page file. Sections before the first entry go in index.md.
PAGES = {
    "A first example": "first-example.md",
    "Developing proofs step by step": "step-by-step.md",
    "Proofs about lists: Chapter 9": "chapter9.md",
    "Proofs about higher-order functions: Chapter 11": "chapter11.md",
    "Proofs about algebraic types: Chapter 14": "chapter14.md",
    "Why Lean works this way": "why-lean.md",
    "Laziness and proof: Chapter 17": "chapter17.md",
    "Working with an AI assistant": "ai-assistant.md",
    "Getting started with Lean": "getting-started.md",
    "Writing proofs in Lean": "writing-proofs.md",
    "Appendix A: From Haskell to Lean": "appendix-a.md",
    "Appendix B: Tactics and commands": "appendix-b.md",
    "Appendix C: Further examples": "appendix-c.md",
}

INDEX_NOTE = (
    "> This companion to *Haskell: the Craft of Functional Programming* is also "
    "available [as a PDF](haskell-proof-companion.pdf) and [as an EPUB](haskell-proof-companion.epub). The Lean files it uses "
    f"are in the [`Lean` folder]({GH}/tree/main/Lean) of the book's repository.\n"
)


def summary_lines():
    """The companion's part of SUMMARY.md, used by tex2md.build_summary_page."""
    lines = ["# Lean proof companion", "", "- [Mechanical proof for Haskell programs](lean/index.md)"]
    lines += [f"  - [{title}](lean/{page})" for title, page in PAGES.items()]
    return lines


def slug(text):
    """GitHub-style heading id, as pandoc's gfm_auto_identifiers and mdBook make it."""
    text = text.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def main():
    lines = SRC.read_text().splitlines(keepends=True)

    # Split into pages, tracking which page each heading id lands on.
    pages = {"index.md": []}
    current = "index.md"
    anchors = {}
    in_code = False
    for line in lines:
        if line.startswith("```"):
            in_code = not in_code
        m = None if in_code else re.match(r"(#+) (.*)", line)
        if m and len(m.group(1)) == 2 and m.group(2).strip() in PAGES:
            current = PAGES[m.group(2).strip()]
            pages[current] = []
        if m:
            sid = slug(m.group(2))
            assert sid not in anchors, f"duplicate heading id {sid}"
            # A page's own title links to the page itself.
            anchors[sid] = current if not pages[current] else f"{current}#{sid}"
        pages[current].append(line)

    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "images").mkdir(parents=True)

    def fix_links(text, page):
        def local(m):
            target = anchors.get(m.group(1))
            if target is None:
                raise SystemExit(f"{page}: no heading for #{m.group(1)}")
            if target.split("#")[0] == page and "#" in target:
                return f"](#{m.group(1)})"
            return f"]({target})"

        text = re.sub(r"\]\(#([^)]+)\)", local, text)
        text = re.sub(re.escape(SITE) + r"([A-Za-z0-9-]+)\.html", r"../\1.md", text)
        text = re.sub(r"\]\(HaskellCraft/([A-Za-z0-9]+\.lean)\)", rf"]({GH_LEAN}/HaskellCraft/\1)", text)
        text = re.sub(r"\]\(README\.md\)", f"]({GH_LEAN}/README.md)", text)
        text = re.sub(r"\]\(HaskellCraft/Images/", "](images/", text)
        return text

    for page, body in pages.items():
        out = []
        in_code = False
        for line in body:
            if line.startswith("```"):
                in_code = not in_code
            if page != "index.md" and not in_code and re.match(r"##+ ", line):
                line = line[1:]  # raise the heading one level
            out.append(line)
        text = "".join(out)
        if page == "index.md":
            title, rest = text.split("\n", 1)
            text = f"{title}\n\n{INDEX_NOTE}{rest}"
        (OUT / page).write_text(fix_links(text, page))

    for png in IMAGES.glob("*.png"):
        shutil.copy2(png, OUT / "images" / png.name)
    shutil.copy2(PDF, OUT / PDF.name)
    print(f"wrote {len(pages)} pages to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
