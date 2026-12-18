#!/bin/bash
# Regenerate PDFs for Admin/*.md reports with a shared style, and the
# Lean proof companion (Lean/haskell-proof-companion.md -> .pdf beside it).
# Usage: Admin/pdf/make-pdfs.sh            (reports and companion)
#        Admin/pdf/make-pdfs.sh companion  (companion only)
#        Admin/pdf/make-pdfs.sh NAME-REPORT.md  (that report only)
set -euo pipefail

cd "$(dirname "$0")/.."   # -> Admin/
DATE="$(date '+%-d %B %Y')"
PANDOC=/usr/local/bin/pandoc   # the .cabal/bin/pandoc on this machine is a stale i386 binary

files=(*.md)
case "${1:-}" in *.md) files=("$1") ;; esac
if [ "${1:-}" != "companion" ]; then
for f in "${files[@]}"; do
  [ "$f" = "README.md" ] && continue
  title="$(sed -n '1s/^# //p' "$f")"
  out="pdf/${f%.md}.pdf"
  echo "==> $f -> $out"
  # Drop the leading H1 (pandoc renders it via the title block instead)
  # Palatino has no -> glyph; swap it for a LaTeX math arrow xelatex can render.
  tail -n +2 "$f" | sed 's/→/$\\rightarrow$/g' | "$PANDOC" \
    --from=markdown \
    --pdf-engine=xelatex \
    --include-in-header=pdf/header.tex \
    --toc --toc-depth=2 \
    --metadata title="$title" \
    --metadata date="$DATE" \
    -V mainfont="Palatino" \
    -V monofont="Menlo" \
    -V fontsize=11pt \
    -V geometry:margin=1in \
    -V linkcolor=NavyBlue \
    -o "$out"
done
fi

case "${1:-}" in *.md) exit 0 ;; esac

# The Lean proof companion. Differences from the reports:
# - DejaVu Sans Mono (from TeX Live, loaded by file name) for code, since
#   Menlo lacks symbols the Lean code uses, such as ⊢ ⟨ ⟩ ✝;
# - headings get GitHub-style ids, which the companion's internal links use;
# - links to .lean files and the README are made absolute (GitHub), since
#   relative links don't work in a PDF; images stay local (--resource-path);
# - long code lines wrap (pdf/companion-header.tex).
GH=https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean
f=../Lean/haskell-proof-companion.md
out=../Lean/haskell-proof-companion.pdf
title="$(sed -n '1s/^# //p' "$f")"
echo "==> $f -> $out"
tail -n +2 "$f" \
  | sed -E "s#\]\(HaskellCraft/([A-Za-z0-9]+\.lean)\)#](${GH}/HaskellCraft/\1)#g; s#\]\(README\.md\)#](${GH}/README.md)#g" \
  | "$PANDOC" \
    --from=markdown+gfm_auto_identifiers-implicit_figures \
    --pdf-engine=xelatex \
    --resource-path=../Lean \
    --include-in-header=pdf/companion-header.tex \
    --toc --toc-depth=2 \
    --metadata title="$title" \
    --metadata date="$DATE" \
    -V mainfont="Palatino" \
    -V monofont="DejaVuSansMono.ttf" \
    -V monofontoptions="Scale=0.85, BoldFont=DejaVuSansMono-Bold.ttf, ItalicFont=DejaVuSansMono-Oblique.ttf, BoldItalicFont=DejaVuSansMono-BoldOblique.ttf" \
    -V fontsize=11pt \
    -V geometry:margin=1in \
    -o "$out"

# Keep the website's copy (Website/chapters/lean/, served at .../haskellcraft/lean/)
# in step with the companion and its PDF; then `cd Website && mdbook build`.
python3 ../Website/convert/lean2md.py
# ... and the book's final part (Book/leancompanion.tex); then `cd Book && make check`.
python3 ../Book/lean2tex.py
