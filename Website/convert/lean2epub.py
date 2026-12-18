#!/usr/bin/env python3
"""Build an EPUB 3 of the Lean companion on its own.

Source:  Lean/haskell-proof-companion.md (and its images)
Assets:  Website/epub/cover-lean.png, Website/epub/epub.css
Output:  the path given, default Website/book/lean/haskell-proof-companion.epub
         (served beside the companion's PDF at .../haskellcraft/lean/)

    python3 Website/convert/lean2epub.py [OUTPUT.epub]

The companion is a single Markdown file, so pandoc can take it directly.
As for the companion's PDF, links to .lean files and the README go to
GitHub; links to the online book stay as they are.
"""
import datetime
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Lean" / "haskell-proof-companion.md"
ASSETS = ROOT / "Website" / "epub"
GH_LEAN = "https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean"
SITE = "https://simonjohnthompson.github.io/haskellcraft/"
PANDOC = "/opt/homebrew/bin/pandoc" if Path("/opt/homebrew/bin/pandoc").exists() else "pandoc"


def main():
    out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "Website" / "book" / "lean" / "haskell-proof-companion.epub"
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = SRC.read_text().splitlines(keepends=True)
    title = lines[0].removeprefix("# ").strip()
    text = "".join(lines[1:])  # the title comes from the metadata
    text = re.sub(r"\]\(HaskellCraft/([A-Za-z0-9]+\.lean)\)", rf"]({GH_LEAN}/HaskellCraft/\1)", text)
    text = re.sub(r"\]\(README\.md\)", f"]({GH_LEAN}/README.md)", text)
    today = datetime.date.today()
    r = subprocess.run(
        [PANDOC, "--from=markdown+gfm_auto_identifiers-implicit_figures", "--to=epub3",
         "--toc", "--toc-depth=2", "--split-level=2",
         f"--resource-path={SRC.parent}",
         f"--css={ASSETS / 'epub.css'}",
         f"--epub-cover-image={ASSETS / 'cover-lean.png'}",
         "--metadata", f"title={title}",
         "--metadata", "author=Simon Thompson",
         "--metadata", "lang=en-GB",
         "--metadata", "rights=© Simon Thompson. Licensed under CC BY-NC-SA 4.0.",
         "--metadata", f"date={today.isoformat()}",
         "--metadata", f"identifier={SITE}lean/",
         "--metadata", "description=How to check the proofs of Haskell: The Craft of "
                       "Functional Programming by machine, in the Lean proof assistant.",
         "-o", str(out)],
        input=text, capture_output=True, text=True)
    if r.returncode or r.stderr.strip():
        print(r.stderr, file=sys.stderr)
        sys.exit(r.returncode or 1)
    print(f"wrote {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out} ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
