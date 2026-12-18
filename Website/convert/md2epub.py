#!/usr/bin/env python3
"""Build an EPUB 3 of the book from the website's Markdown.

Source:  Website/chapters/*.md, in SUMMARY.md order: the book's chapters and
         appendices, the Lean companion's pages (lean/*.md, made by
         lean2md.py; nested under the companion's title), the index and
         the references
Assets:  Website/epub/cover.png, Website/epub/epub.css
Output:  the path given, default Website/book/haskellcraft.epub (served at
         .../haskellcraft/haskellcraft.epub once mdbook has built the site)

    python3 Website/convert/md2epub.py [OUTPUT.epub]

The Markdown is written for the website, so before pandoc sees it:

- the AI feedback widget on each exercise is removed;
- embedded YouTube videos become a list of links;
- click-to-zoom figures become plain figures, with widths as a percentage
  of the screen rather than in inches;
- ids used in more than one chapter, and footnote labels, are made unique
  per chapter, and links between chapter files (9.md#genPrf) become links to
  ids, which pandoc resolves across the EPUB's own files.
"""
import datetime
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CH = ROOT / "Website" / "chapters"
ASSETS = ROOT / "Website" / "epub"
SITE = "https://simonjohnthompson.github.io/haskellcraft/"
PANDOC = "/opt/homebrew/bin/pandoc" if Path("/opt/homebrew/bin/pandoc").exists() else "pandoc"
TEXT_WIDTH_IN = 5.0  # widths in the book are relative to roughly this text width
UNITS_IN = {"in": 1.0, "cm": 1 / 2.54}


# ---- Web-only constructs -------------------------------------------------

def videos(m):
    items = re.findall(r'<iframe src="https://www\.youtube-nocookie\.com/embed/([\w-]+)" title="([^"]*)"', m.group(1))
    links = "".join(f"- [{t}](https://www.youtube.com/watch?v={v})\n" for v, t in items)
    return f"::: {{.videos}}\n**Related videos online**\n\n{links}:::\n"


def md_img(tag, caption=""):
    a = dict(re.findall(r'(\w+)="([^"]*)"', tag))
    style = a.get("style", "")
    width = None
    if m := re.search(r"width:\s*([\d.]+)(in|cm)", style):
        pct = float(m.group(1)) * UNITS_IN[m.group(2)] / TEXT_WIDTH_IN * 100
        width = f"{min(100, round(pct))}%"
    elif "textwidth" in style:
        width = "100%"
    alt = caption or a.get("alt", "")
    return f"![{alt}]({a['src']})" + (f"{{width={width}}}" if width else "")


def html_to_md(c):
    c = re.sub(r"</?code>", "`", c)
    c = re.sub(r"</?(em|i)>", "*", c)
    return re.sub(r"<[^>]+>", "", c).strip()


def figure(m):
    ident, tag, cap = m.group(1), m.group(2), m.group(3) or ""
    body = md_img(tag, html_to_md(cap))
    # The id goes on a div: pandoc's EPUB writer resolves links between its
    # files to div and heading ids, but not to figure ids.
    return f"\n\n::: {{#{ident}}}\n{body}\n:::\n\n" if ident else f"\n\n{body}\n\n"


def clean(s):
    s = re.sub(r'<div class="exercise-feedback"[^>]*></div>', "", s)
    s = re.sub(r'<label class="checkbox-label[^"]*"><input[^>]*>(<img [^>]*>)<span class="img-wrapper">.*?</span></label>',
               r"\1", s, flags=re.S)
    s = re.sub(r'<div class="webvideos">\n<p><strong>Related videos online</strong></p>\n(<div class="webvideo-grid">.*?)\n</div>\n',
               videos, s, flags=re.S)
    s = re.sub(r'<figure(?: id="([^"]+)")?>\s*(<img [^>]*>)\s*(?:<figcaption>(.*?)</figcaption>)?\s*</figure>',
               figure, s, flags=re.S)
    s = re.sub(r"<img [^>]*>", lambda m: md_img(m.group(0)), s)
    # Markdown images with attributes: the same treatment as figures.
    s = re.sub(r'^!\[(.*)\]\((\S+)\)\{([^}\n]*)\}$', md_figure, s, flags=re.M)
    # Captions of code listings come as a bare <figcaption>, outside any
    # <figure>, which EPUB doesn't allow: make them caption paragraphs.
    s = re.sub(r"<figcaption>(.*?)</figcaption>",
               lambda m: f"\n::: {{.caption}}\n{html_to_md(m.group(1))}\n:::\n", s, flags=re.S)
    # An <a id="X"></a> repeating an id defined elsewhere on the page.
    defined = Counter(ids_of(s.replace('<a id="', '<a xid="')))
    s = re.sub(r'<a id="([^"]+)"></a>', lambda m: "" if m.group(1) in defined else m.group(0), s)
    return s


def md_figure(m):
    alt, src, attrs = m.groups()
    ident = re.search(r"#([\w:-]+)", attrs)
    width = re.search(r'width="?([\d.]+)(in|cm)"?', attrs)
    w = f"{{width={min(100, round(float(width.group(1)) * UNITS_IN[width.group(2)] / TEXT_WIDTH_IN * 100))}%}}" if width else ""
    body = f"![{alt}]({src}){w}"
    return f"::: {{#{ident.group(1)}}}\n{body}\n:::" if ident else body


def page_id(f, t):
    """Give a page's first heading an id, if it has none."""
    if re.match(r"#[^\n]*\{#", t):
        return t
    t = re.sub(r"\A(.+)\n=+\n", r"# \1\n", t)  # setext -> ATX
    m = re.match(r"# ([^\n{]+)\n", t)
    return t if not m else f"# {m.group(1).strip()} {{#{Path(f).stem}-page}}\n" + t[m.end():]


def lean_page(f, t):
    """A page of the Lean companion: give its headings explicit (GitHub-style)
    ids, nest all but its first page under the companion's title, and make
    its links work from a flat set of files: lean/chapter9.md is
    lean-chapter9.md here, and ../9.md is 9.md."""
    from lean2md import slug
    out, in_code = [], False
    for line in t.splitlines(keepends=True):
        if line.startswith("```"):
            in_code = not in_code
        m = None if in_code else re.match(r"(#+) (.*?)\s*$", line)
        if m:
            level = len(m.group(1)) + (0 if f == "lean/index.md" else 1)
            line = f"{'#' * level} {m.group(2)} {{#{slug(m.group(2))}}}\n"
        out.append(line)
    t = "".join(out)
    t = re.sub(r"\]\((?!\.\./|[a-z]+:|#)([\w-]+\.md)", r"](lean-\1", t)
    t = t.replace("](../", "](").replace("](images/", "](lean-images/")
    for ext in ("pdf", "epub"):
        t = t.replace(f"](haskell-proof-companion.{ext})", f"]({SITE}lean/haskell-proof-companion.{ext})")
    return t


def flat(f):
    return f.replace("lean/", "lean-")


def ids_of(t):
    return set(re.findall(r"\{#([^\s}]+)", t)) | set(re.findall(r'\bid="([^"]+)"', t))


# ---- Build ---------------------------------------------------------------

def main():
    out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "Website" / "book" / "haskellcraft.epub"
    sources = re.findall(r"\]\(([^)]+\.md)\)", (CH / "SUMMARY.md").read_text())
    texts = {}
    for src in sources:
        t = (CH / src).read_text()
        if src.startswith("lean/"):
            t = lean_page(src, t)
        texts[flat(src)] = page_id(flat(src), clean(t))
    files = list(texts)

    today = datetime.date.today()
    texts["license.md"] += (
        f"\n\nThis ebook was made on {today.day} {today:%B %Y} from the "
        f"[online edition]({SITE}), which is also available as a "
        "[PDF](https://github.com/simonjohnthompson/haskellcraft/blob/main/Book/root.pdf).\n"
    )

    count = Counter(i for t in texts.values() for i in ids_of(t))
    dups = {i for i, c in count.items() if c > 1}
    page_ids = {f: ids_of(t) for f, t in texts.items()}
    first = {f: re.search(r"\{#([^\s}]+)", t).group(1) for f, t in texts.items()}

    def new_id(f, i):
        return f"c{Path(f).stem}-{i}" if i in dups else i

    for f in files:
        t = texts[f]
        t = re.sub(r"\{#([^\s}]+)", lambda m: "{#" + new_id(f, m.group(1)), t)
        t = re.sub(r'\bid="([^"]+)"', lambda m: f'id="{new_id(f, m.group(1))}"', t)

        def link(m):
            target, frag = m.group(2), m.group(3)
            if target and target not in texts:
                return m.group(0)
            tf = target or f
            if frag and frag not in page_ids[tf]:
                frag = None  # an id mdBook makes but pandoc doesn't: go to the page
            return m.group(1) + "#" + new_id(tf, frag or first[tf])

        t = re.sub(r'(\]\(|href=")([\w-]+\.md)?(?:#([^)"\s]+))?(?=[)"])', link, t)
        t = re.sub(r"\[\^([^\]]+)\]", lambda m: f"[^c{Path(f).stem}-{m.group(1)}]", t)
        texts[f] = t

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "Pictures").symlink_to(CH / "Pictures")
        (work / "lean-images").symlink_to(CH / "lean" / "images")
        for f in files:
            (work / f).write_text(texts[f])
        cmd = [
            PANDOC, "--from=markdown", "--to=epub3",
            "--toc", "--toc-depth=2", "--split-level=1",
            f"--css={ASSETS / 'epub.css'}",
            f"--epub-cover-image={ASSETS / 'cover.png'}",
            "--metadata", "title=Haskell: The Craft of Functional Programming",
            "--metadata", "subtitle=Fourth edition",
            "--metadata", "author=Simon Thompson",
            "--metadata", "lang=en-GB",
            "--metadata", "rights=© Simon Thompson. Licensed under CC BY-NC-SA 4.0.",
            "--metadata", f"date={today.isoformat()}",
            "--metadata", f"identifier={SITE}",
            "--metadata", "description=An introduction to functional programming in Haskell.",
            "-o", str(out), *files,
        ]
        r = subprocess.run(cmd, cwd=work, capture_output=True, text=True)
    # pandoc warns about three headings without explicit ids whose generated
    # ids clash with ids elsewhere; it renames them, and no link uses them.
    warnings = [w for w in r.stderr.splitlines() if w and "Duplicate identifier" not in w]
    if r.returncode or warnings:
        print(r.stderr, file=sys.stderr)
        sys.exit(r.returncode or 1)
    print(f"wrote {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out} "
          f"({out.stat().st_size / 1e6:.1f} MB, {len(files)} files)")


if __name__ == "__main__":
    main()
