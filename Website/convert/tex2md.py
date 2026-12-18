#!/usr/bin/env python3
"""LaTeX -> Markdown converter for the Haskell Craft book.

Preprocesses the book's custom LaTeX macros into something Pandoc's LaTeX
reader can parse cleanly, shells out to Pandoc for the actual conversion,
then post-processes the resulting Markdown (fenced code blocks, image
paths).

Usage:
    python3 tex2md.py <output-dir> <chapter.tex> [<chapter.tex> ...]

Requires pandoc. Figures referenced from Pictures/*.pdf need to be
converted to web-friendly images separately (e.g. via `sips` on macOS or
`pdftoppm`/`pdftocairo` from poppler) -- this script only rewrites the
Markdown to point at Pictures/<name>.png, it doesn't render them.
"""
import hashlib
import html
import json
import re
import subprocess
import sys
from pathlib import Path

BOOK_DIR = Path(__file__).resolve().parent.parent.parent / "Book"

# Pandoc pin -- see Admin/PANDOC-VERSION-DRIFT-REPORT.md for the full
# history. Originally pinned to an unmanaged, 2019 Pandoc 2.7.3 binary
# because a newer Pandoc (3.x) rendered any figure/table with an
# embedded \label/\index as raw HTML instead of plain Markdown, which
# this script's postprocessing didn't recognise -- a silent, quietly
# degraded chapter rather than an error. That's now fixed: preprocess()
# and postprocess() were updated (across several rounds of full-corpus
# verification, including a real page-by-page rendered-HTML diff, not
# just markdown-source comparison) to handle Pandoc 3.11's output
# shape, and the pin was moved here. Homebrew-managed rather than a raw
# absolute path to an unmanaged binary this time -- update the version
# check below (and re-verify with the same discipline: full-corpus
# regeneration under the pinned binary, plus a rendered-HTML diff
# against whatever changed) before trusting a version this hasn't
# actually been tested against, should Homebrew ever move it forward.
_PINNED_PANDOC = "/opt/homebrew/bin/pandoc"
PANDOC_BIN = _PINNED_PANDOC if Path(_PINNED_PANDOC).exists() else "pandoc"


def _check_pandoc_version():
    """Warn, rather than silently regenerate degraded output, if PANDOC_BIN
    isn't the 3.11 this script's postprocessing was built against. Runs
    once per invocation, not once per chapter.
    """
    try:
        result = subprocess.run(
            [PANDOC_BIN, "--version"], capture_output=True, text=True
        )
        first_line = result.stdout.splitlines()[0] if result.stdout else ""
    except FileNotFoundError:
        first_line = ""
    if not first_line.startswith("pandoc 3.11"):
        print(
            f"warning: using {PANDOC_BIN!r} ({first_line or 'not found'}), "
            "not the pinned Pandoc 3.11 -- figure/table postprocessing "
            "may silently fail to apply. See Admin/PANDOC-VERSION-DRIFT-REPORT.md.",
            file=sys.stderr,
        )


def _find_matching_brace(s, open_pos):
    """Given the index of a real '{' in s, return the index just past its
    matching '}'. Skips escaped \\{ and \\} (e.g. inside \\minx{\\{-} for
    Haskell's `{-` comment delimiter) -- those are two-character literal
    tokens, not real grouping braces, even though the second character is
    itself a brace glyph.
    """
    assert s[open_pos] == "{"
    depth = 1
    j = open_pos + 1
    while depth > 0 and j < len(s):
        if s[j] == "\\" and j + 1 < len(s) and s[j + 1] in "{}":
            j += 2
            continue
        if s[j] == "{":
            depth += 1
        elif s[j] == "}":
            depth -= 1
        j += 1
    return j


def strip_balanced_macro(text, macro, replacement=lambda arg: ""):
    """Remove \\macro{...} where {...} may contain nested (and escaped)
    braces."""
    pattern = re.compile(r"\\" + re.escape(macro) + r"\{")
    while True:
        m = pattern.search(text)
        if not m:
            break
        start = m.start()
        j = _find_matching_brace(text, m.end() - 1)
        arg = text[m.end():j - 1]
        text = text[:start] + replacement(arg) + text[j:]
    return text


def strip_two_arg_macro(text, macro, fmt):
    """Remove \\macro{a}{b}, replacing with fmt(a, b). Each arg may itself
    contain balanced (and escaped) braces."""
    pattern = re.compile(r"\\" + re.escape(macro) + r"\{")

    def read_group(s, start):
        assert s[start] == "{"
        j = _find_matching_brace(s, start)
        return s[start + 1:j - 1], j

    while True:
        m = pattern.search(text)
        if not m:
            break
        start = m.start()
        arg1, after1 = read_group(text, m.end() - 1)
        if after1 >= len(text) or text[after1] != "{":
            break  # malformed use; bail rather than loop forever
        arg2, after2 = read_group(text, after1)
        text = text[:start] + fmt(arg1, arg2) + text[after2:]
    return text


def strip_three_arg_macro(text, macro, fmt):
    """Remove \\macro{a}{b}{c}, replacing with fmt(a, b, c). Each arg may
    itself contain balanced (and escaped) braces."""
    pattern = re.compile(r"\\" + re.escape(macro) + r"\{")

    def read_group(s, start):
        assert s[start] == "{"
        j = _find_matching_brace(s, start)
        return s[start + 1:j - 1], j

    while True:
        m = pattern.search(text)
        if not m:
            break
        start = m.start()
        arg1, after1 = read_group(text, m.end() - 1)
        if after1 >= len(text) or text[after1] != "{":
            break  # malformed use; bail rather than loop forever
        arg2, after2 = read_group(text, after1)
        if after2 >= len(text) or text[after2] != "{":
            break
        arg3, after3 = read_group(text, after2)
        text = text[:start] + fmt(arg1, arg2, arg3) + text[after3:]
    return text


def unwrap_bare_beware_figures(tex):
    r"""\begin{figure}[...]\beware{title}{content}\end{figure} -- used at
    37 of the book's 66 \beware call sites (the other 29 call \beware
    bare, with no figure wrapper, and already convert cleanly), added by
    hand around specific instances purely to get LaTeX float placement in
    the printed book. Pandoc's markdown writer can only degrade a Figure
    block to plain Markdown when its sole content is a bare image; any
    other content -- here, \beware's own blockquote -- forces a raw HTML
    fallback, and for \beware specifically that means any Haskell code
    inside it comes out as Pandoc's own syntax-highlighted HTML instead
    of a plain ```haskell``` fenced block. Stripping the \begin{figure}
    wrapper here (only when \beware, plus optionally a few leading
    \index{} calls -- or, since this runs after
    mark_first_index_occurrences() has already turned most of those into
    \hypertarget{id}{} calls, leading \hypertarget{...}{...} calls too --
    is the wrapper's sole content; anything else inside is left
    untouched) brings these sites in line with the ones that already
    convert cleanly. Only touches the in-memory text handed to Pandoc:
    the real .tex source and the printed book's own float placement are
    untouched.
    """
    begin_pat = re.compile(r"\\begin\{figure\}(?:\[[^\]\n]*\])?")
    out = []
    pos = 0
    while True:
        m = begin_pat.search(tex, pos)
        if not m:
            out.append(tex[pos:])
            break

        scan = m.end()
        while True:
            ws = re.match(r"\s*", tex[scan:])
            scan += ws.end()
            lead = re.match(r"\\(?:index|hypertarget)\{", tex[scan:])
            if not lead:
                break
            close = _find_matching_brace(tex, scan + lead.end() - 1)
            if lead.group().startswith(r"\hypertarget"):
                if close >= len(tex) or tex[close] != "{":
                    break  # malformed; stop skipping, let \beware check fail below
                close = _find_matching_brace(tex, close)
            scan = close

        bw = re.match(r"\\beware\{", tex[scan:])
        if not bw:
            out.append(tex[pos:m.end()])
            pos = m.end()
            continue

        close1 = _find_matching_brace(tex, scan + bw.end() - 1)
        if close1 >= len(tex) or tex[close1] != "{":
            out.append(tex[pos:m.end()])  # malformed \beware; leave alone
            pos = m.end()
            continue
        close2 = _find_matching_brace(tex, close1)

        # allow a trailing "% end beware"-style comment before \end{figure}
        tail = re.match(r"[ \t]*(?:%[^\n]*)?\s*\\end\{figure\}", tex[close2:])
        if not tail:
            out.append(tex[pos:m.end()])  # figure has other content too
            pos = m.end()
            continue

        out.append(tex[pos:m.start()])
        out.append(tex[m.end():close2])  # keep any leading \index/\hypertarget calls
        pos = close2 + tail.end()
    return "".join(out)


def unwrap_bare_code_listing_figures(tex):
    r"""\begin{figure}[...]...\begin{alltt}...\end{alltt}...\end{figure} --
    a plain Haskell code listing (or, twice in Chapter 1/6, ASCII-art
    "pictures" drawn with \begin{alltt}) wrapped in \begin{figure} purely
    for the printed book's float placement, the same "figure added by
    hand around otherwise-plain content" pattern as \beware
    (unwrap_bare_beware_figures) and a genuine table
    (convert_table_figures_to_table_env). 26 instances across 9 chapters
    (1, 2, 6, 14, 15, 16, 17, 20, 21), every one with its own
    \caption{...}\label{...} -- this was wrongly believed already fixed
    in an earlier version of Admin/PANDOC-VERSION-DRIFT-REPORT.md ("no
    longer shows up in the fallback scan"); it wasn't, that scan just
    didn't check for this failure shape.

    Unlike \beware, this doesn't need to validate the figure's *entire*
    content -- just strip the \begin{figure}(bracket)?/\end{figure}
    tokens themselves and leave everything between them completely
    untouched, however it's arranged (a wrapping \begin{center}, leading
    \index{}/\hypertarget{}/\minx{} decorators, a \vspace{}/\vspace*{}
    before or after the caption, a trailing \index{} after the label --
    every one of these shapes occurs somewhere in the corpus). Two
    things confirmed by direct testing make this safe without that
    validation:
    - A bare \begin{center} (no \begin{figure} around it) wrapping
      non-image content already renders as plain Markdown under *both*
      pandoc versions -- 2.7.3 drops it outright, 3.11 emits a
      "::: center ... :::" fenced Div that postprocess() already
      unwraps (see its own comment, "the rare non-image case (e.g.
      Chapter 21's a centered table)"). So the wrapping \begin{center}
      some of these figures have doesn't need touching either.
    - \vspace{}/\vspace*{} is an unrecognized macro with a single
      braced argument -- confirmed by fragment test, pandoc silently
      drops the whole thing, the same as every other such macro handled
      elsewhere in this file by simply not needing to be recognized.
    - The caption's own \label{X} is only ever kept as a real \label by
      _label_replacement when it's *primary* (find_primary_heading_
      labels), which requires \label to immediately follow a literal
      \caption{ token -- but mark_non_image_captions has already
      replaced every one of these captions with plain CAPTIONSENTINEL
      text by the time that runs (it's one of the very first things
      preprocess() does), so the adjacency is already broken and the
      label falls through to \hypertarget regardless of whether the
      figure wrapper is still there. Confirmed against the *already
      live* site: Chapter 2's "FirstScript.hs" example caption already
      renders this way today, with a separate <a id="FirstScript">
      anchor, not a real \label -- unwrapping the figure here changes
      nothing about that.

    Must run after mark_non_image_captions, for exactly that reason --
    the caption needs to already be sentinel-protected before its
    figure wrapper comes off, or a bare \caption{...} outside any float
    is just an unrecognized macro to pandoc and vanishes outright (the
    same failure mark_non_image_captions exists to prevent). Must run
    before the \begin{alltt} -> \begin{minted}{haskell} conversion,
    since it looks for the literal \begin{alltt} spelling. Only touches
    the in-memory text handed to Pandoc; the real .tex source's
    \begin{figure} (needed for the printed book's own float placement)
    is untouched.
    """
    fig_re = re.compile(r"\\begin\{figure\}(?:\[[^\]\n]*\])?")
    end_fig_re = re.compile(r"\\end\{figure\}")
    out = []
    pos = 0
    while True:
        m = fig_re.search(tex, pos)
        if not m:
            out.append(tex[pos:])
            break
        end_m = end_fig_re.search(tex, m.end())
        if not end_m:
            out.append(tex[pos:])
            break
        body = tex[m.end():end_m.start()]
        eligible = (
            len(re.findall(r"\\begin\{alltt\}", body)) == 1
            and r"\includegraphics" not in body
            and r"\beware" not in body
            and r"\begin{tabular}" not in body
            and r"\begin{tabular*}" not in body
        )
        out.append(tex[pos:m.start()])
        if eligible:
            out.append(body)  # drop just the \begin{figure}/\end{figure} tokens
        else:
            out.append(tex[m.start():end_m.end()])
        pos = end_m.end()
    return "".join(out)


def unwrap_center_around_image(tex):
    r"""\begin{figure}...\begin{center}\includegraphics[...]{...}
    \end{center}...\end{figure} -- a plain centering wrapper used all
    over the book around a figure's image (Chapter 1's "Calculating a
    rotation" figure, among many others). Confirmed directly against
    Pandoc 3.11: its Markdown writer only degrades a *figure* to plain
    Markdown when its content is exactly a bare \includegraphics with
    nothing wrapping it -- a \begin{center} wrapper alone is enough to
    force the same raw, un-styled HTML fallback as a placement argument
    (see strip_figure_placement_args) or genuine non-image content, and
    in practice every one of this book's placement-argument figures is
    also center-wrapped, so stripping the placement argument alone
    verified to fix nothing -- this has to run too.

    Deliberately narrow in two ways, both confirmed necessary by direct
    testing:
    - Only unwraps a \begin{center} that's the figure's own leading
      content (immediately after \begin{figure}, modulo whitespace and
      the same \index/\hypertarget leading decorators
      unwrap_bare_beware_figures tolerates) -- never a bare, standalone
      \begin{center}\includegraphics\end{center} out in running prose
      (Chapter 1's "blackHorse" illustration is exactly this: no
      \begin{figure} around it at all). Confirmed by diffing a fresh
      2.7.3 regeneration: unwrapping *that* case is not a no-op -- it
      turns a block-level image sitting in its own paragraph into an
      inline one flowing mid-sentence, a real visual regression pandoc's
      own Figure-block handling doesn't apply to protect against outside
      an actual \begin{figure}.
    - Only unwraps when the center's content, once whitespace is
      trimmed, is one or more \includegraphics calls -- consecutive
      side-by-side images sharing one caption, book convention for a
      "before/after" or multi-diagram figure (e.g. Chapter 16's 3- and
      4-image search-tree diagrams, Chapter 19's tree-transformation
      before/after pair), separated by \hfill or \hspace*{...}/
      \hspace{...} -- optionally followed by the figure's own
      \caption{...} and then \label{...} (Chapter 20's "Positioned
      images" figure is the book's only instance of the latter shape:
      caption and label sit inside the \begin{center} rather than after
      it) -- anything else inside (other text) is left untouched.
      Confirmed by fragment test: pandoc treats \caption/\label the
      same whether they're inside or outside the \begin{center}, so
      this is exactly as safe as the single-image case.

    Within those bounds this is confirmed a true no-op against the
    pinned 2.7.3 (every such figure in the corpus converts identically
    with or without the wrapper), so it only matters if this pipeline
    ever moves to a newer Pandoc. Only touches the in-memory text handed
    to Pandoc; the real .tex source's \begin{center} (meaningless for the
    printed book's layout anyway, since a figure's contents are already
    centered by default) is untouched.
    """
    fig_pat = re.compile(r"\\begin\{figure\}")
    out = []
    pos = 0
    while True:
        m = fig_pat.search(tex, pos)
        if not m:
            out.append(tex[pos:])
            break

        scan = m.end()
        while True:
            ws = re.match(r"\s*", tex[scan:])
            scan += ws.end()
            lead = re.match(r"\\(?:index|hypertarget)\{", tex[scan:])
            if not lead:
                break
            close = _find_matching_brace(tex, scan + lead.end() - 1)
            if lead.group().startswith(r"\hypertarget"):
                if close >= len(tex) or tex[close] != "{":
                    break
                close = _find_matching_brace(tex, close)
            scan = close

        center_m = re.match(r"\\begin\{center\}", tex[scan:])
        if not center_m:
            out.append(tex[pos:m.end()])
            pos = m.end()
            continue

        body_start = scan + center_m.end()
        end_m = re.search(r"\\end\{center\}", tex[body_start:])
        if not end_m:
            out.append(tex[pos:m.end()])
            pos = m.end()
            continue
        body_end = body_start + end_m.start()

        img_re = re.compile(r"\s*\\includegraphics(?:\[[^\]\n]*\])?\{")
        sep_re = re.compile(r"\s*(?:\\hfill|\\hspace\*?\{[^{}]*\})")

        img_m = img_re.match(tex[body_start:body_end])
        if not img_m:
            out.append(tex[pos:m.end()])
            pos = m.end()
            continue
        close = body_start + img_m.end() - 1
        close = _find_matching_brace(tex, close)

        while True:
            sep_m = sep_re.match(tex[close:body_end])
            if not sep_m:
                break
            after_sep = close + sep_m.end()
            img_m2 = img_re.match(tex[after_sep:body_end])
            if not img_m2:
                break
            close = after_sep + img_m2.end() - 1
            close = _find_matching_brace(tex, close)

        cap_m = re.match(r"\s*\\caption\{", tex[close:body_end])
        if cap_m:
            close = _find_matching_brace(tex, close + cap_m.end() - 1)
            lbl_m = re.match(r"\s*\\label\{", tex[close:body_end])
            if lbl_m:
                close = _find_matching_brace(tex, close + lbl_m.end() - 1)

        if close > body_end or tex[close:body_end].strip():
            out.append(tex[pos:m.end()])
            pos = m.end()
            continue

        out.append(tex[pos:scan])  # keep \begin{figure} + any leading decorators
        out.append(tex[body_start:body_end])  # the bare \includegraphics, verbatim
        pos = body_start + end_m.end()  # resume right after \end{center}
    return "".join(out)


def split_multi_image_figures(tex):
    r"""\begin{figure}...N \includegraphics calls (separated by \hfill or
    \hspace*{...}/\hspace{...}), sharing one \caption{...}\label{...}...
    \end{figure} -- side-by-side "before/after" or multi-diagram figures
    (Chapter 16's 3- and 4-image search-tree diagrams, Chapter 19's
    tree-transformation before/after pair; the book's only 3 instances).
    unwrap_center_around_image already strips these three figures'
    wrapping \begin{center} (it tolerates multiple images too), but
    that alone isn't enough: confirmed by direct fragment test against
    Pandoc 3.11, even a completely bare, wrapper-free multi-image
    \begin{figure} still degrades to raw HTML -- unlike a placement
    argument or a \begin{center} wrapper, this isn't something removing
    a wrapper can fix. Pandoc's writer only has a plain-Markdown
    representation for a Figure block holding *one* image.

    The fix: split one N-image \begin{figure} into N separate
    \begin{figure} blocks, each with just one image and the *same*
    \caption{...}\label{...} repeated. Confirmed by fragment test that
    this round-trips correctly: pandoc emits N adjacent plain
    ![]()-image lines (each tagged, under 2.7.3, with its own "fig:"
    side-by-side marker -- 3.11 drops that marker but the images are
    otherwise identical), and postprocess()'s own pair_re merge pass
    (see its docstring, "N images placed side by side sharing one
    caption") already exists specifically to recombine a run of
    adjacent same-caption images back into one <figure> -- which is
    exactly what it does today for the *unsplit* 2.7.3 case already, so
    this is squarely in the shape that logic was built to expect,
    now also reachable under 3.11.

    Deliberately conservative: only splits when the whole figure body,
    after any leading \index{}/\hypertarget{} decorators, is *exactly*
    "image (separator image)+ \caption{...}\label{...}" with nothing
    else at all -- confirmed against the corpus that all 3 real
    instances match this exactly (no trailing \index{}, no \vspace{}),
    so there's no need to guess how those would interact with a split.
    Must run after unwrap_center_around_image, which is what clears the
    \begin{center} wrapper these three otherwise have.
    """
    fig_re = re.compile(r"\\begin\{figure\}(?:\[[^\]\n]*\])?")
    end_fig_re = re.compile(r"\\end\{figure\}")
    img_re = re.compile(r"\\includegraphics(?:\[[^\]\n]*\])?\{[^{}]*\}")
    sep_re = re.compile(r"\s*(?:\\hfill|\\hspace\*?\{[^{}]*\})\s*")
    out = []
    pos = 0
    while True:
        m = fig_re.search(tex, pos)
        if not m:
            out.append(tex[pos:])
            break
        end_m = end_fig_re.search(tex, m.end())
        if not end_m:
            out.append(tex[pos:])
            break
        body = tex[m.end():end_m.start()]

        scan = 0
        while True:
            ws = re.match(r"\s*", body[scan:])
            scan += ws.end()
            lead = re.match(r"\\(?:index|hypertarget)\{", body[scan:])
            if not lead:
                break
            close = _find_matching_brace(body, scan + lead.end() - 1)
            if lead.group().startswith(r"\hypertarget"):
                if close >= len(body) or body[close] != "{":
                    break
                close = _find_matching_brace(body, close)
            scan = close
        decorators = body[:scan]
        rest = body[scan:]

        images = []
        im = img_re.match(rest)
        eligible = bool(im)
        cursor = im.end() if im else 0
        if im:
            images.append(im.group(0))
            while True:
                sm = sep_re.match(rest[cursor:])
                if not sm:
                    break
                after = cursor + sm.end()
                im2 = img_re.match(rest[after:])
                if not im2:
                    break
                images.append(im2.group(0))
                cursor = after + im2.end()
            eligible = len(images) >= 2

        caption_label = None
        if eligible:
            cap_m = re.match(r"\s*\\caption\{", rest[cursor:])
            if cap_m:
                cap_start = cursor + cap_m.start()
                close1 = _find_matching_brace(rest, cursor + cap_m.end() - 1)
                lbl_m = re.match(r"\s*\\label\{", rest[close1:])
                if lbl_m:
                    close2 = _find_matching_brace(rest, close1 + lbl_m.end() - 1)
                    if not rest[close2:].strip():
                        caption_label = rest[cap_start:close2]
            eligible = caption_label is not None

        out.append(tex[pos:m.start()])
        if eligible:
            pieces = [
                r"\begin{figure}" + decorators + img + "\n" + caption_label + r"\end{figure}"
                for img in images
            ]
            out.append("\n".join(pieces))
        else:
            out.append(tex[m.start():end_m.end()])
        pos = end_m.end()
    return "".join(out)


def hoist_hypertargets_out_of_figures(tex):
    r"""A run of \hypertarget{X}{} calls sitting directly before a figure's
    own \end{figure}, or directly before its \caption{...} -- almost
    always a first-occurrence \index{} entry (mark_first_index_
    occurrences) landing right next to the figure's \label{}/\caption{},
    e.g. Chapter 11's \label{plmb}\index{plumbing} (trailing case) or
    Chapter 2's GHCiPreludeModules figure, \end{center} \index{GHCi!
    modules in}\caption{...} (before-caption case) -- is, on its own,
    enough extra content to make Pandoc 3.x's Markdown writer fall back
    to raw HTML for the whole figure instead of a plain ![]() image, the
    same "bare image with nothing else" rule as strip_figure_placement_
    args/unwrap_center_around_image/_label_replacement (confirmed
    directly against Pandoc 3.11). Unlike a \label, which pandoc can
    attach as a real {#id} attribute, a \hypertarget has nowhere to
    attach -- it's only ever rendered as its own separate anchor, so its
    exact position doesn't matter. Move it out to right after
    \end{figure} (trailing case) or past the \caption{...} (and a
    \label{...} immediately following it, if present -- before-caption
    case) instead of leaving it where it forces the figure non-bare;
    under 2.7.3 leaving it in place is harmless, since that version
    doesn't have this restriction.

    Deliberately narrow: only a run immediately before \end{figure} or
    immediately before \caption{ (modulo whitespace), never one
    anywhere else in the figure. A hypertarget can also sit deep inside
    a figure's own content -- e.g. Chapter 2's GHCi-commands table (one
    of this book's few genuine tables nested in a figure, already
    documented as a separate, unfixed issue in
    Admin/PANDOC-VERSION-DRIFT-REPORT.md), which plants one next to
    almost every row for that row's own index entry. Hoisting *those*
    out would silently detach each anchor from the specific row it's
    meant to mark -- a real regression to today's pinned-2.7.3 output,
    confirmed by a full-corpus diff catching it when this function
    first tried to sweep up every hypertarget in the figure rather than
    just the trailing run.
    """
    def _hoist_trailing(t):
        return re.sub(
            r"((?:\\hypertarget\{[^{}]*\}\{\}\s*)+)\\end\{figure\}",
            lambda m: r"\end{figure}" + "".join(re.findall(r"\\hypertarget\{[^{}]*\}\{\}", m.group(1))),
            t,
        )
    tex = _hoist_trailing(tex)

    ht_run = re.compile(r"(?:\\hypertarget\{[^{}]*\}\{\}\s*)+")
    cap_re = re.compile(r"\\caption\{")
    out = []
    pos = 0
    while True:
        m = ht_run.search(tex, pos)
        if not m:
            out.append(tex[pos:])
            break
        cm = cap_re.match(tex, m.end())
        if not cm:
            out.append(tex[pos:m.end()])
            pos = m.end()
            continue
        close = _find_matching_brace(tex, cm.end() - 1)
        lbl_m = re.match(r"\s*\\label\{", tex[close:])
        if lbl_m:
            close = _find_matching_brace(tex, close + lbl_m.end() - 1)
        targets = "".join(re.findall(r"\\hypertarget\{[^{}]*\}\{\}", m.group(0)))
        out.append(tex[pos:m.start()])
        out.append(tex[m.end():close])
        out.append(targets)
        pos = close
    tex = "".join(out)

    # A before-caption hoist can land a hypertarget right before
    # \end{figure} (Chapter 2's case: the caption is immediately
    # followed by \label{...}, itself immediately followed by
    # \end{figure}) -- run the trailing pass again to catch that.
    return _hoist_trailing(tex)


def move_hypertargets_off_table_row_starts(tex):
    r"""A \hypertarget{X}{} sitting right after a table row's \\ (or
    \\[len]) separator -- e.g. Chapter 3's special-characters table
    (\begin{mytable}, \\[3pt]\index{tab (...)}, one per row) -- ends up,
    positionally, as the very *first* thing in the *next* row's first
    cell. Confirmed directly by fragment test: a hypertarget as the
    first content of a table cell makes pandoc treat it as its own
    block-level Div rather than an inline Span, *regardless* of what
    follows it or whether whitespace separates them. tex2md.py invokes
    pandoc with grid/multiline/simple tables all disabled (only pipe
    tables), and a pipe table can't represent a cell with block-level
    content at all -- pandoc has nowhere else to fall back to but raw
    HTML for the *entire* table.

    The fix confirmed by the same fragment test: a hypertarget anywhere
    else in the cell (in particular, right after some real inline
    content instead of before it) stays a normal inline span. Since its
    exact position doesn't matter semantically, move a row-leading
    hypertarget run to right after the next bit of real content in that
    same cell (up to the following "&" or the next row's own "\\")
    instead of before it -- stopping only at an actual "&"/"\\", not
    just any single backslash, since cell content routinely contains
    other backslash commands of its own (\verb+\+, \texttt{...}, ...)
    that must stay put, not be mistaken for a row/cell boundary.

    A hypertarget in the very *last* row has no following row to swap
    with -- there, it's the same "trailing before an end token" shape
    already handled for figures (see hoist_hypertargets_out_of_figures):
    hoist it out to just after \end{tabular} instead.

    Scoped to inside \begin{tabular}/\begin{tabular*} blocks only --
    this is a table-cell-parsing quirk specific to pandoc's table
    reader, not a general "hypertarget at the start of a paragraph"
    rule (prose elsewhere in the book already has plenty of these with
    no issue).
    """
    trailing_re = re.compile(r"((?:\\hypertarget\{[^{}]*\}\{\}\s*)+)(\\end\{tabular\*?\})")
    row_re = re.compile(
        r"(\\\\(?:\[[^\]\n]*\])?[ \t]*\n?[ \t]*)"
        r"((?:\\hypertarget\{[^{}]*\}\{\}[ \t]*\n?[ \t]*)+)"
        r"((?:(?!&|\\\\)[\s\S])+)"
    )
    def _fix_table(m):
        block = trailing_re.sub(
            lambda tm: tm.group(2) + "".join(re.findall(r"\\hypertarget\{[^{}]*\}\{\}", tm.group(1))),
            m.group(0),
        )
        return row_re.sub(r"\1\3\2", block)
    return re.sub(r"\\begin\{tabular\*?\}.*?\\end\{tabular\*?\}", _fix_table, tex, flags=re.DOTALL)


def strip_figure_placement_args(tex):
    r"""\begin{figure}[t]/[b]/[htbp]/etc. -- the placement argument only
    matters to real LaTeX's own float algorithm in the printed book. Left
    in place, it makes Pandoc 3.x (not the pinned 2.7.3, but worth
    guarding against regardless -- see Admin/PANDOC-VERSION-DRIFT-REPORT.md)
    emit an otherwise-bare-image figure as a
    data-latex-placement="..."-bearing raw HTML <figure> instead of plain
    ![](...) Markdown, since there's no plain-Markdown way to carry that
    attribute alongside the image's id. Affects 15 chapters currently.
    Strip it here, before Pandoc ever sees it -- only touches the
    in-memory text handed to Pandoc, not the real .tex source, so the
    printed book's own float placement (built straight from Book/*.tex by
    Book/Makefile, entirely separate from this script) is untouched.
    """
    return re.sub(r"\\begin\{figure\}\[[^\]\n]*\]", r"\\begin{figure}", tex)


def merge_footnotemark_footnotetext(tex):
    r"""\caption{...\protect\footnotemark} paired with a later
    \footnotetext{...} -- used once in the book (Book/13.tex's Wikimedia
    image-attribution footnote on the "Haskell Base classes" figure),
    split this way because \caption is a moving argument and a plain
    \footnote{} directly inside it breaks the real LaTeX build (see
    commit 5159fdf). That split is required for the printed book, but
    Pandoc -- 2.7.3 and 3.11 alike, confirmed by direct test -- silently
    drops both halves outright, losing the attribution entirely rather
    than just mis-rendering it. Since the real .tex source can't change,
    fix it here instead: merge \footnotemark and its nearest following
    \footnotetext{...} back into one \footnote{...} in the text handed to
    Pandoc, which it (and any Markdown writer) understands natively.
    """
    mark_pattern = re.compile(r"(?:\\protect)?\\footnotemark\b")
    edits = []
    for m in mark_pattern.finditer(tex):
        ft = re.search(r"\\footnotetext\{", tex[m.end():])
        if not ft:
            continue
        ft_open = m.end() + ft.end() - 1
        ft_close = _find_matching_brace(tex, ft_open)
        content = tex[ft_open + 1:ft_close - 1]
        edits.append((m.start(), m.end(), r"\footnote{%s}" % content))
        edits.append((m.end() + ft.start(), ft_close, ""))
    if not edits:
        return tex
    edits.sort()
    out = []
    pos = 0
    for start, end, repl in edits:
        out.append(tex[pos:start])
        out.append(repl)
        pos = end
    out.append(tex[pos:])
    return "".join(out)


def convert_braced_tt(tex):
    r"""{\tt ...} (plain LaTeX's typewriter-font switch, self-scoped by
    its own enclosing braces -- e.g. Chapter 4's "{\tt fun} {\tt
    (n-1)}" in a heading, or Chapter 12's "{\tt x} & {\tt x} is any
    character..." in a table) -- confirmed by a rendered-HTML diff
    against Pandoc 3.11 that this is a currently-live formatting gap,
    not a version-drift issue: Pandoc 2.7.3's markdown writer has no
    equivalent for a bare font switch and just emits the scoped text
    unstyled (silently, no visible leak -- the same "invisible until
    compared against print" issue \mi/\ttfamily have, see
    wrap_bare_font_switches), so this content is rendering as plain
    text on the real site right now where it should be code. Unlike
    \mi/\ttfamily, \tt is never used as a bare declaration extending to
    the end of its enclosing scope in this book -- every one of its 78
    uses (confirmed book-wide) is immediately wrapped in its own
    self-contained {\tt ...} group -- so this can simply become
    \texttt{...}, no scope-boundary detection needed.
    """
    out = []
    pos = 0
    pat = re.compile(r"\{\\tt ")
    while True:
        m = pat.search(tex, pos)
        if not m:
            out.append(tex[pos:])
            break
        close = _find_matching_brace(tex, m.start())
        out.append(tex[pos:m.start()])
        out.append(r"\texttt{" + tex[m.end():close - 1] + "}")
        pos = close
    return "".join(out)


def wrap_bare_font_switches(tex):
    """\\mi (defs0.tex: \\newcommand{\\mi}{\\mytt}, \\newfont{\\mytt}
    {cmtt10} -- the Computer Modern Typewriter font), \\ttfamily (plain
    LaTeX's own typewriter-font switch), and bare \\tt (LaTeX's older,
    equivalent switch -- \\tt not immediately followed by its own "{",
    which convert_braced_tt above already turned into \\texttt{...};
    8 real uses, all Chapter 12's "meaning of regular expressions"
    tables, e.g. "\\tt x & ...") are all bare font-switch declarations,
    not \\mi{...}/\\ttfamily{...}/\\tt{...}-wrapped commands: real LaTeX
    applies each to everything up to the next "&" (table cell boundary),
    "\\\\" (row end), or "}" (enclosing group close). \\mi/\\ttfamily
    used 71/76 times respectively across most chapters, almost always
    inside a plain \\begin{tabular} (not \\texttt{}) for typewriter-style
    cell content -- e.g. Chapter 3's Boolean truth tables (\\mi
    \\tone\\ \\&\\& \\ttwo, \\mi T, ...) and its "Floating-point
    operations and functions." table (\\ttfamily + - *, \\ttfamily
    Float -> Float -> Float, ...). \\mi/bare \\tt are unknown to Pandoc
    and silently dropped outright; \\ttfamily is real LaTeX Pandoc does
    recognize structurally, but its markdown writer has no equivalent
    for a bare font switch and just emits the scoped text unstyled --
    either way, not even a visible leak, just plain text where
    monospace was intended, invisible until compared against the print
    original (confirmed via a rendered-HTML diff against Pandoc 3.11,
    which -- unlike 2.7.3 -- does apply code formatting to a bare \\tt's
    scope, exposing this as a currently-live formatting gap rather than
    a version-drift difference). Materialize each one's implicit scope
    into an explicit \\texttt{...} wrapper here, which the rest of the
    pipeline already turns into a real code span.
    """
    out = []
    pos = 0
    # (?![a-zA-Z]), not \b: a LaTeX control *word* ends at the first
    # non-letter character, digits included -- \b is a regex "word"
    # boundary instead, which treats a digit as the same character
    # class as a letter, so \b alone fails to end the command name
    # right before one. Confirmed a real, live bug this way: the
    # glossary's "\mi456.23" (no space between the font switch and the
    # number, e.g. "{\mi456.23}") wasn't recognized as \mi at all --
    # the whole number silently vanished on the real site. "ttfamily"
    # must come before the bare "tt" alternative -- re tries
    # alternatives in order and takes the first match, so "tt" listed
    # first would match just the first two letters of "\ttfamily" and
    # leave "family" behind as leftover text.
    switch_re = re.compile(r"\\(?:mi|ttfamily|tt)(?![a-zA-Z])")
    while True:
        m = switch_re.search(tex, pos)
        if not m:
            out.append(tex[pos:])
            break
        out.append(tex[pos:m.start()])
        i = m.end()
        depth = 0
        while i < len(tex):
            c = tex[i]
            if c == "\\" and i + 1 < len(tex):
                if tex[i + 1] == "\\":
                    break  # \\ (row end)
                if tex[i:].startswith(r"\end{") or tex[i:].startswith(r"\begin{"):
                    break  # \mi's scope can't extend past the environment itself
                # Any other backslash-escaped character (\&, \%, \_, \{,
                # \}, or the start of a command like \tone) isn't a real
                # boundary -- skip both chars so e.g. \& (a literal "&")
                # doesn't get mistaken for a real column-separator &.
                i += 2
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                if depth == 0:
                    break
                depth -= 1
            elif c == "&" and depth == 0:
                break
            i += 1
        # A font switch with nothing after it before the boundary (e.g.
        # opsTable.tex's "\ttfamily \\" / "\ttfamily &", marking a
        # deliberately empty table cell) has no content to wrap --
        # \texttt{} with nothing inside it is not a real CommonMark
        # inline code span (an empty "``" doesn't parse as code at all),
        # so it leaked as literal backticks on the real site. Just drop
        # the declaration instead of wrapping an empty scope.
        content = tex[m.end():i].strip()
        if content:
            out.append(r"\texttt{" + content + "}")
        pos = i
    return "".join(out)


def _parse_ttfamily_colspec(spec):
    """Parse a \\begin{tabular}{<spec>} column spec into (new_spec,
    ttfamily_cols): new_spec has every array-package >{...}/<{...}
    per-column decorator stripped out (pandoc's LaTeX table reader
    doesn't understand them and garbles the whole table if they're left
    in -- confirmed directly: a >{\\ttfamily} prefix caused a whole cell's
    "[a]" to vanish and stray backticks to appear elsewhere), and
    ttfamily_cols is the set of column indices (0-based) whose >{...}
    decorator was exactly \\ttfamily or \\mi -- those need their cell
    content rewrapped in a real \\texttt{...} by the caller, the same
    convention wrap_bare_font_switches already applies to a bare mid-cell
    \\ttfamily, since column-level font declarations have no pandoc
    equivalent otherwise (Chapter 6's polymorphic/monomorphic list-
    operation tables mark their first two columns this way).
    """
    tokens = []
    ttfamily_cols = set()
    i = 0
    col_idx = 0
    n = len(spec)
    while i < n:
        ch = spec[i]
        if ch.isspace():
            i += 1
            continue
        if ch in "><":
            j = spec.index("{", i)
            close = _find_matching_brace(spec, j)
            if ch == ">" and spec[j + 1:close - 1].strip() in (r"\ttfamily", r"\mi"):
                ttfamily_cols.add(col_idx)
            i = close
            continue
        if ch in "lcr":
            tokens.append(ch)
            col_idx += 1
            i += 1
            continue
        if ch in "pmb":
            j = spec.index("{", i)
            close = _find_matching_brace(spec, j)
            tokens.append(spec[i:close])
            col_idx += 1
            i = close
            continue
        # Column-separator decoration (|, @{...}, etc.) -- not a column of
        # its own; pass through untouched.
        if ch == "@":
            j = spec.index("{", i)
            close = _find_matching_brace(spec, j)
            tokens.append(spec[i:close])
            i = close
            continue
        tokens.append(ch)
        i += 1
    return "".join(tokens), ttfamily_cols


def _split_tabular_body(body):
    """Split a tabular environment's body into rows of cells, splitting
    on \\\\  (row end) and & (cell separator) only at brace depth 0, so a
    nested macro argument containing either (e.g. \\texttt{a \\&\\& b})
    isn't mistaken for a real separator.
    """
    rows = []
    row = []
    cell_start = 0
    depth = 0
    i = 0
    n = len(body)
    while i < n:
        c = body[i]
        if depth == 0 and c == "\\" and body[i:i + 2] == "\\\\":
            row.append(body[cell_start:i])
            rows.append(row)
            row = []
            i += 2
            cell_start = i
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        elif c == "&" and depth == 0:
            row.append(body[cell_start:i])
            i += 1
            cell_start = i
            continue
        i += 1
    row.append(body[cell_start:])
    rows.append(row)
    return rows


def convert_ttfamily_table_columns(tex):
    """\\begin{tabular}{>{\\ttfamily}p{0.7in}...} -- see
    _parse_ttfamily_colspec's docstring for why this has to be rewritten
    (a >{...} column decorator left in place garbles the whole table for
    pandoc, not just left unstyled). Rewrites the column spec to drop the
    decorators and wraps each marked column's own cell content in
    \\texttt{...} directly, which the rest of the pipeline already turns
    into a real code span.
    """
    out = []
    pos = 0
    begin_re = re.compile(r"\\begin\{tabular\}\{")
    while True:
        m = begin_re.search(tex, pos)
        if not m:
            out.append(tex[pos:])
            break
        spec_open = m.end() - 1
        spec_close = _find_matching_brace(tex, spec_open)
        spec = tex[spec_open + 1:spec_close - 1]
        if r"\ttfamily" not in spec and r"\mi}" not in spec:
            out.append(tex[pos:spec_close])
            pos = spec_close
            continue
        new_spec, tt_cols = _parse_ttfamily_colspec(spec)
        end_m = re.search(r"\\end\{tabular\}", tex[spec_close:])
        if not end_m:
            out.append(tex[pos:spec_close])
            pos = spec_close
            continue
        body_end = spec_close + end_m.start()
        body = tex[spec_close:body_end]
        new_rows = []
        for row in _split_tabular_body(body):
            new_cells = [
                r"\texttt{%s}" % cell.strip() if col_idx in tt_cols and cell.strip() else cell
                for col_idx, cell in enumerate(row)
            ]
            new_rows.append("&".join(new_cells))
        out.append(tex[pos:m.start()])
        out.append(r"\begin{tabular}{%s}" % new_spec)
        out.append("\\\\".join(new_rows))
        pos = body_end
    return "".join(out)


def strip_index_trailing_percent(tex):
    """Drop a bare "%" immediately following \\index{...}/\\minx{...} --
    the common "\\index{term}%" idiom authors use so the index call
    doesn't introduce a spurious paragraph break (real LaTeX's "%"
    comments out the rest of the line *and* the newline after it,
    gluing the next line straight on with no space). The generic
    \\index/\\minx strip further down deletes the macro itself but
    leaves this trailing "%" behind as plain orphaned text.

    Almost everywhere this is harmless: pandoc's own LaTeX reader (we
    run it with `-f latex`) treats that orphaned "%" exactly as real
    LaTeX would, silently dropping the rest of its line -- which is
    usually empty anyway. But number_exercises() runs earlier in this
    same preprocess() pass and, for the last exercise in a
    \\begin{exercises} block, glues its own EXERCISECLOSE sentinel
    directly onto the end of that exercise's text with no separator --
    so when that text ends in one of these orphaned "%"s (e.g. Chapter
    3's "\\index{numbers!integers|)}%" right before \\end{exercises}),
    pandoc's comment handling silently eats EXERCISECLOSE itself,
    leaving that exercise's wrapper div unclosed and the *next*
    exercise's raw, unprocessed sentinel leaking straight into the
    rendered page (GitHub issue #3). Removing the "%" here, before
    number_exercises() ever sees the text, fixes this at the source
    rather than special-casing the glue point.
    """
    out = []
    pos = 0
    pattern = re.compile(r"\\(?:index|minx)\{")
    while True:
        m = pattern.search(tex, pos)
        if not m:
            out.append(tex[pos:])
            break
        j = _find_matching_brace(tex, m.end() - 1)
        out.append(tex[pos:j])
        pos = j
        if pos < len(tex) and tex[pos] == "%":
            pos += 1
    return "".join(out)


def collapse_standalone_index_lines(tex):
    """\\index{X}/\\minx{X} planted alone on its own source line --
    e.g. Chapter 3's "...the guards and results\\n\\index{clause}\\nare
    lined up" -- is just a LaTeX source-formatting habit; \\index{}
    itself carries no visible content, and LaTeX doesn't treat a lone
    newline as a paragraph break anyway (only a *blank* line is). The
    generic \\index/\\minx strip elsewhere just deletes the command
    text and leaves both surrounding newlines in place, though, so once
    that line's content is gone those two newlines end up adjacent --
    a blank line, splitting one sentence into two separate paragraphs.
    Collapse the whole "\\n<index commands>\\n" span (a run of one or
    more \\index{}/\\minx{} calls, in case several are stacked) into a
    single space instead, wherever nothing but those calls and
    whitespace occupies that line, so the sentence rejoins.
    """
    out = []
    pos = 0
    line_start_re = re.compile(r"\n[ \t]*")
    idx_re = re.compile(r"\\(?:index|minx)\{")
    while True:
        m = line_start_re.search(tex, pos)
        if not m:
            out.append(tex[pos:])
            break
        i = m.end()
        consumed_any = False
        while True:
            im = idx_re.match(tex, i)
            if not im:
                break
            i = _find_matching_brace(tex, im.end() - 1)
            consumed_any = True
        rest_m = consumed_any and re.match(r"[ \t]*\n", tex[i:])
        if rest_m:
            out.append(tex[pos:m.start()])
            out.append(" ")
            pos = i + rest_m.end()
            continue
        out.append(tex[pos:m.end()])
        pos = m.end()
    return "".join(out)


def _load_subscript_shorthands():
    """miradefs.tex defines ~35 shorthand macros like \\vone, \\gtwo, \\ei
    as pre-filled \\subscr{letter}{index} calls (v1, v2, ..., vn, g1, g2,
    ... used in the book's generic-pattern pseudocode listings, e.g.
    `f v1 v2 ... vn`). Parse them from the source instead of hand-copying,
    so a future edit to miradefs.tex doesn't silently go stale here.
    """
    path = BOOK_DIR / "miradefs.tex"
    table = {}
    if not path.exists():
        return table
    for m in re.finditer(
        r"\\newcommand\{\\([a-zA-Z]+)\}\{\\(sub|super)scr\{([^{}]*)\}\{([^{}]*)\}\}",
        path.read_text(),
    ):
        name, kind, base, idx = m.groups()
        sep = "^" if kind == "super" else "_"
        table[name] = f"{base}{sep}{idx}"
    return table


SUBSCRIPT_SHORTHANDS = _load_subscript_shorthands()

# The order root.tex \includes them in -- also the book's own chapter
# numbering (0 is the intro; the back matter has no chapter number).
CHAPTER_STEMS = [str(i) for i in range(0, 23)] + [
    "appendix1", "glossary", "opsTable", "otherHs", "errors", "projects", "further",
]


# Bare zero-argument symbol/logic macros that show up inside code listings
# (mostly in the proof/property exercises, e.g. `\all{}x (square x = x*x)`)
# and, via \symbol{N}-spelled operator characters, in a few index entries
# for symbolic operators (e.g. \symbol{62}\symbol{46}\symbol{62} for the
# book's `>.>` operator, escaped that way because a literal `>.>` in an
# \index{} argument would collide with the syntax there).
SYMBOL_MACROS = {
    "dag": "†", "dagger": "†", "ddag": "‡",
    "geqq": "≥", "leqq": "≤", "lll": "≪", "eqq": "≡",
    "geq": "≥", "leq": "≤", "neq": "≠", "times": "×", "cdot": "·",
    "cup": "∪", "cap": "∩", "in": "∈", "notin": "∉", "subseteq": "⊆", "subset": "⊂",
    "Th": "Θ",
    "all": "∀", "allv": "∀", "exi": "∃", "forall": "∀", "exists": "∃",
    "ou": "∨", "an": "∧", "imp": "⇒", "no": "¬",
    "bi": "⇔", "turn": "⊢", "bo": "⊥", "se": "≡",
    "step": "~>",
    "lambda": "λ", "uparrow": "↑", "downarrow": "↓", "epsilon": "ε",
    "pm": "±", "mid": "∣", "rightarrow": "→",
    # Card-suit shorthands defined in root.tex, not any per-chapter file
    # this script actually reads (\newcommand{\spade}{\ensuremath{\spadesuit}}
    # and friends) -- used in Chapter 6's card-games exercise.
    "spade": "♠", "heart": "♥", "dia": "♦", "club": "♣",
    "spadesuit": "♠", "heartsuit": "♥", "diamondsuit": "♦", "clubsuit": "♣",
    # miradefs.tex/defs0.tex, also never \input by this pipeline.
    "eps": "ε", "noteq": "≠", "twid": "~",
}


def _rule_to_symbol(width, height):
    """\\rule{width}{height}: real LaTeX's black-bar primitive. A roughly
    square, non-zero rule (e.g. \\blackbox's \\rule{8pt}{8pt}, an
    end-of-proof mark, and Chapter 9's own description of it, "We use
    the box, \\rule{8pt}{8pt}\\ , to signify...") is meant to look like a
    filled black square in print -- left as real LaTeX, pandoc reads a
    bare \\rule as a *thematic break* (a horizontal "---" rule) instead,
    which is not just the wrong shape but corrupts the surrounding
    paragraph into three separate blocks. Render it as U+2B1B (BLACK
    LARGE SQUARE) instead, which needs no such reinterpretation. A
    zero-width or zero-height rule (e.g. Chapter 4's alltt-diagram
    \\rule{0cm}{0.4cm} row-spacing struts) is invisible spacing with no
    mark and no web equivalent, so stays dropped instead.
    """
    def _is_zero(dim):
        m = re.match(r"\s*([0-9.]+)", dim)
        return m is not None and float(m.group(1)) == 0
    return "" if _is_zero(width) or _is_zero(height) else "⬛"


def _frac_display(a, b):
    # Clean each side first (not just .strip()) so e.g. "\mbox{\mi -b}"
    # loses its \mi token and the space it leaves behind, rather than
    # surfacing as "( -b" once wrapped in parens below.
    a, b = clean_label_text(a), clean_label_text(b)
    return f"({a})/({b})" if (" " in a or " " in b) else f"{a}/{b}"


def clean_label_text(text):
    """Flatten inline formatting out of a heading/caption/index term/prose
    math span so it's usable as plain display text (e.g. \\texttt{Pictures}
    -> Pictures, \\symbol{62} -> >, \\forall -> ∀, \\frac{22}{7} -> 22/7).
    """
    for macro in ("texttt", "textbf", "textit", "emph", "textrm", "textsl", "textsc",
                  "mbox", "boldmath", "ensuremath"):
        text = strip_balanced_macro(text, macro, lambda arg: arg)
    text = strip_balanced_macro(text, "index", lambda arg: "")
    text = strip_balanced_macro(text, "minx", lambda arg: "")
    text = strip_balanced_macro(text, "symbol", lambda arg: chr(int(arg)) if arg.strip().isdigit() else "")
    text = strip_balanced_macro(text, "sqrt", lambda arg: f"√({arg.strip()})")
    text = strip_two_arg_macro(text, "rule", _rule_to_symbol)  # e.g. \blackbox's \rule{8pt}{8pt}
    text = strip_two_arg_macro(text, "frac", _frac_display)
    for macro in ("superscr", "subscr", "smsubscr"):
        sep = "^" if macro == "superscr" else "_"
        text = strip_two_arg_macro(text, macro, lambda a, b, sep=sep: f"{a}{sep}{b}")

    # X^{\circ}/X^\circ means "X degrees" -- has to run before \circ falls
    # into the generic symbol table below, which would otherwise leave a
    # stray composition-operator "X^∘" instead of "X°".
    text = re.sub(r"\^\{?\\circ\}?", "°", text)

    # Bare font-switch declarations (no braces, unlike \textrm{...} etc.
    # above) -- meaningless once this is plain text.
    for name in ("tt", "rm", "bf", "sl", "it", "mi"):
        text = re.sub(r"\\" + name + r"(?![a-zA-Z])", "", text)

    # Math-mode delimiters: run this *after* the macro unwrapping above, so
    # e.g. \boldmath{$\pm$} -- a $...$ span nested inside another macro's
    # argument -- gets a second chance at stripping once \boldmath's own
    # braces are gone (the pass below only runs once).
    text = re.sub(r"\\\(|\\\)|\\\[|\\\]", "", text)
    text = re.sub(r"(?<!\\)\$([^$]*)\$", r"\1", text)

    for name, symbol in SYMBOL_MACROS.items():
        text = re.sub(r"\\" + name + r"(?![a-zA-Z])(\{\})?", symbol, text)
    for esc, plain in (("#", "#"), ("%", "%"), ("&", "&"), ("_", "_"), ("$", "$")):
        text = text.replace("\\" + esc, plain)
    for spacer in (",", ";", "!", " "):  # LaTeX inter-word spacing tweaks
        text = text.replace("\\" + spacer, " ")
    text = re.sub(r"\\[a-zA-Z]+", "", text)  # anything else left -> drop the command
    text = text.replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", text).strip()


# Matches whichever of these comes next; m.lastgroup says which.
_LABEL_CONTEXT_TOKEN = re.compile(
    r"(?P<heading>\\(?:chapter|section|subsection|subsubsection)\*?(?:\[[^\]]*\])?\{)"
    r"|(?P<caption>\\caption\{)"
    r"|(?P<label>\\label\{)"
    r"|(?P<chapstart>\\chapstart(?![a-zA-Z]))"
    r"|(?P<decorator>\\(?:index|minx|markright)\{)"
    r"|(?P<decorator2>\\markboth\{)"
    r"|(?P<decorator3>\\addcontentsline\{)"
    r"|(?P<hypertarget>\\hypertarget\{)"
)


def _skip_extra_brace_groups(text, pos, count):
    """Skip `count` further {...} groups starting at pos (whitespace
    tolerated before each), returning the position right after the last
    one. Shared by every label-context decorator that takes more than one
    brace argument."""
    for _ in range(count):
        k = pos
        while k < len(text) and text[k].isspace():
            k += 1
        if k < len(text) and text[k] == "{":
            pos = _find_matching_brace(text, k)
        else:
            break
    return pos


def _skip_decorator2(text, open_pos):
    """\\markboth{left}{right}'s second {...} argument -- decorator2 only
    covers the first via _find_matching_brace like every other decorator,
    so this skips the immediately-following second group too."""
    return _skip_extra_brace_groups(text, _find_matching_brace(text, open_pos), 1)


def _skip_decorator3(text, open_pos):
    """\\addcontentsline{toc}{chapter}{title}'s second and third {...}
    arguments -- decorator3 only covers the first via _find_matching_brace
    like every other decorator, so this skips the two more that follow."""
    return _skip_extra_brace_groups(text, _find_matching_brace(text, open_pos), 2)


def find_primary_heading_labels(text):
    """Which \\label{X} calls are the *first* one following a given
    \\chapter/\\section/.../\\caption in this text (same decorator-skipping
    scan as build_label_map()). Pandoc's LaTeX reader can only attach one
    \\label to a heading as its real {#id} -- a book convention of
    stacking two or three on the same heading (adjacent, on separate
    lines, or split across \\index{} entries -- all three occur) means
    every one past the first needs to become \\hypertarget{X}{} instead,
    or it's left as a stray, unrenderable inline span pandoc has no
    heading left to attach it to.

    By the time this runs, mark_first_index_occurrences() has already
    replaced some \\index{...} decorators between a heading and its label
    with \\hypertarget{ix-...}{}  -- e.g. Chapter 3's
    \\section{Syntax}\\index{syntax|(}\\label{syntax} -- so that also has
    to be skipped as a no-op, the same as a bare \\index{...} would be,
    or \\label{syntax} reads as not-immediately-following the heading,
    loses its "primary" status, and becomes a second, redundant
    \\hypertarget{syntax}{} that collides with the heading's own
    auto-generated id="syntax".
    """
    primary = set()
    pos = 0
    pending = False  # is there an unclaimed heading/caption context open?
    while pos < len(text):
        m = _LABEL_CONTEXT_TOKEN.search(text, pos)
        if not m:
            break
        if text[pos:m.start()].strip():
            pending = False

        kind = m.lastgroup
        if kind == "chapstart":
            pos = m.end()
            continue
        if kind == "decorator":
            pos = _find_matching_brace(text, m.end() - 1)
            continue
        if kind in ("decorator2", "hypertarget"):
            pos = _skip_decorator2(text, m.end() - 1)
            continue
        if kind == "decorator3":
            pos = _skip_decorator3(text, m.end() - 1)
            continue
        if kind in ("heading", "caption"):
            pos = _find_matching_brace(text, m.end() - 1)
            pending = True
            continue
        if kind == "label":
            j = _find_matching_brace(text, m.end() - 1)
            if pending:
                primary.add(text[m.end():j - 1])
                pending = False
            pos = j
            continue
    return primary


def hoist_labels_out_of_captions(text):
    """Chapter 6's \\caption{An example \\texttt{Image}.\\label{horsePos}}
    plants its \\label mid-sentence inside the caption text, instead of
    right after the caption's closing brace like every other captioned
    figure in the book. Every label-scanning function here jumps straight
    from \\caption{ to its matching closing brace in one step, so a label
    buried inside is skipped entirely -- never registered in LABEL_MAP,
    so \\ref{horsePos} elsewhere falls back to the raw label name with a
    dead link, and downstream in preprocess() the resulting
    \\hypertarget{horsePos}{} stays nested inside the caption text too,
    corrupting the image's alt attribute with literal anchor HTML. Move
    it out to right after the caption instead, matching the book's usual
    shape, so the rest of the pipeline needs no special-casing for it.
    """
    out = []
    pos = 0
    cap_re = re.compile(r"\\caption\{")
    while True:
        m = cap_re.search(text, pos)
        if not m:
            out.append(text[pos:])
            break
        j = _find_matching_brace(text, m.end() - 1)
        inner = text[m.end():j - 1]
        lm = re.search(r"\\label\{[^{}]*\}", inner)
        out.append(text[pos:m.start()])
        if lm:
            out.append(r"\caption{" + inner[:lm.start()] + inner[lm.end():] + "}" + lm.group(0))
        else:
            out.append(text[m.start():j])
        pos = j
    return "".join(out)


def swap_label_before_caption(text):
    """Chapter 14's two \\includegraphics{...}\\label{X}\\caption{Y}
    figures put \\label before \\caption, the reverse of the order every
    other captioned figure in the book (and every label-scanning
    function here) uses -- a label claims whichever \\caption/heading
    came *before* it. Unclaimed, the label falls into LABEL_MAP's
    "other" bucket, using its own raw name as link text instead of the
    figure's real caption (\\ref{either} rendered as the bare word
    "either" rather than "Joining together functions."). Swap the two
    into the order the rest of the book already uses.
    """
    out = []
    pos = 0
    pat = re.compile(r"\\label\{([^{}]*)\}\s*\\caption\{")
    while True:
        m = pat.search(text, pos)
        if not m:
            out.append(text[pos:])
            break
        j = _find_matching_brace(text, m.end() - 1)
        caption_inner = text[m.end():j - 1]
        out.append(text[pos:m.start()])
        out.append(r"\caption{" + caption_inner + "}" + r"\label{%s}" % m.group(1))
        pos = j
    return "".join(out)


def convert_table_figures_to_table_env(tex):
    r"""Three figures in the book (Chapters 2, 3, 6 -- the book's only
    \begin{figure} blocks wrapping a \begin{tabular}/\begin{tabular*}
    with no \includegraphics) are genuine tables, wrapped in
    \begin{figure} purely so LaTeX would float them in the printed
    book. \begin{figure} is the wrong environment for them on the web
    in two ways at once: Pandoc's LaTeX reader only recognizes
    \caption{...} inside a \begin{figure} for the single-bare-image
    case (see mark_non_image_captions -- these three are exactly the
    "once, a table" case its docstring mentions, currently rescued via
    a sentinel), and Pandoc 3.x's Markdown writer can't degrade a
    non-image Figure block to plain Markdown at all, forcing the same
    raw-HTML fallback as every other figure issue in this file.

    \begin{table} sidesteps both: confirmed by direct fragment test
    against both the pinned 2.7.3 and Pandoc 3.11, a \begin{table}
    wrapping the same tabular content plus \caption{...}\label{...}
    parses the caption/label correctly *without* any sentinel, and
    renders as a genuine plain-Markdown table with a
    ": Caption {#id}" caption line under it -- no raw HTML, in either
    Pandoc version (postprocess() converts that caption line into this
    pipeline's usual <figure>/<figcaption> convention). Any placement
    argument (\begin{figure}[t]) is dropped outright rather than
    carried over -- meaningless on the web either way, same reasoning
    as strip_figure_placement_args.

    Run before mark_non_image_captions: once a block's environment is
    swapped here, mark_non_image_captions's own \begin{figure} search no
    longer matches it, so there's no need to special-case these three
    there too. Only touches the in-memory text handed to Pandoc; the
    real .tex source's \begin{figure} (needed for the printed book's own
    float placement) is untouched. Figure environments never nest in
    this book (checked book-wide, see mark_non_image_captions), so plain
    start/end string search is safe.
    """
    out = []
    pos = 0
    fig_re = re.compile(r"\\begin\{figure\}(?:\[[^\]\n]*\])?")
    end_fig_re = re.compile(r"\\end\{figure\}")
    while True:
        m = fig_re.search(tex, pos)
        if not m:
            out.append(tex[pos:])
            break
        end_m = end_fig_re.search(tex, m.end())
        if not end_m:
            out.append(tex[pos:])
            break
        out.append(tex[pos:m.start()])
        block = tex[m.start():end_m.end()]
        if r"\includegraphics" not in block and re.search(r"\\begin\{tabular\*?\}", block):
            block = fig_re.sub(r"\\begin{table}", block, count=1)
            block = end_fig_re.sub(r"\\end{table}", block, count=1)
        out.append(block)
        pos = end_m.end()
    return "".join(out)


def mark_non_image_captions(tex):
    """Pandoc's LaTeX reader only turns \\caption{...} into a real
    caption (which this pipeline then renders as alt text -> a visible
    <figcaption>, see postprocess()) for the specific case of a
    \\begin{figure} containing a single \\includegraphics. A sizeable
    number of \\begin{figure} blocks in this book instead wrap a code
    listing (\\begin{alltt}...) or, once, a table, purely for print
    placement -- for those, \\caption{...} is just a standalone command
    Pandoc doesn't recognize, and (the same "unknown macro swallows its
    argument" failure as \\beware and friends) the caption vanishes
    outright, not merely hidden in an attribute. \\ref{X} elsewhere still
    resolves correctly (LABEL_MAP is built straight from the LaTeX
    source), so the caption text is only missing where a reader actually
    lands.

    Mark these with sentinels instead of touching \\caption directly, so
    Pandoc still does its own normal formatting of the caption text
    (\\texttt{} -> backtick code, etc.) before postprocess() wraps the
    result in a visible caption. Figure environments never nest in this
    book (checked book-wide), so plain start/end string search is safe.
    """
    out = []
    pos = 0
    fig_re = re.compile(r"\\begin\{figure\}")
    end_fig_re = re.compile(r"\\end\{figure\}")
    while True:
        m = fig_re.search(tex, pos)
        if not m:
            out.append(tex[pos:])
            break
        end_m = end_fig_re.search(tex, m.end())
        if not end_m:
            out.append(tex[pos:])
            break
        out.append(tex[pos:m.start()])
        block = tex[m.start():end_m.end()]
        if r"\includegraphics" not in block:
            block = strip_balanced_macro(
                block, "caption",
                lambda arg: "\n\nCAPTIONSENTINELOPEN " + arg + " CAPTIONSENTINELCLOSE\n\n",
            )
        out.append(block)
        pos = end_m.end()
    return "".join(out)


def convert_description_item_braces(tex):
    """\\begin{description}'s \\item takes an optional *bracketed*
    argument, \\item[label] -- Chapter 6's cabal-commands list uses
    \\item{label} (braces) instead, which Pandoc's LaTeX reader doesn't
    recognize as a description term at all, dropping it outright (the
    label -- e.g. "cabal update" -- vanished from the start of every
    entry, the same "unknown-looking argument silently swallowed"
    failure as \\beware and friends). Only \\item{...} inside a
    description environment needs converting: itemize/enumerate's
    \\item{...} (Chapters 9/13/18/19) already renders fine as ordinary
    scoped text starting the item body -- unwrapping *those* braces
    instead would let any \\bf/\\it font declaration inside bleed into
    the rest of the list instead of staying scoped to just that item.

    description environments nest in this book (Chapter 6 has one
    inside another), so track \\begin/\\end depth by hand rather than a
    single non-greedy regex, which would mispair with the first inner
    \\end{description} it finds.

    Every one of Chapter 6's terms is \\mbox{\\texttt{...}} -- \\texttt
    alone inside \\item[...] parses fine, but \\mbox specifically breaks
    Pandoc's bracket-argument parser for description terms even on its
    own (confirmed in isolation: \\item[\\mbox{X}] loses X the same way),
    so \\mbox is stripped from the term while converting -- it only
    ever meant "don't break this across lines" in print anyway, nothing
    a web page needs.
    """
    out = []
    pos = 0
    token_re = re.compile(r"\\begin\{description\}|\\end\{description\}|\\item\{")
    depth = 0
    while pos < len(tex):
        m = token_re.search(tex, pos)
        if not m:
            out.append(tex[pos:])
            break
        out.append(tex[pos:m.start()])
        if m.group(0) == r"\begin{description}":
            depth += 1
            out.append(m.group(0))
            pos = m.end()
        elif m.group(0) == r"\end{description}":
            depth = max(0, depth - 1)
            out.append(m.group(0))
            pos = m.end()
        else:  # \item{
            j = _find_matching_brace(tex, m.end() - 1)
            arg = tex[m.end():j - 1]
            if depth > 0:
                arg = strip_balanced_macro(arg, "mbox", lambda a: a)
                out.append(r"\item[%s]" % arg)
            else:
                out.append(tex[m.start():j])
            pos = j
    return "".join(out)


def build_label_map():
    """Scan every chapter's real \\label{...} for cross-reference targets.

    A label right after \\chapter/\\section/... (skipping only whitespace
    and no-op decorators like \\index{...}/\\chapstart/\\markright{...}/
    \\markboth{...}{...}, the last a print-only running-header pair often
    sandwiched between a heading and its label) names that heading; a
    label right after \\caption{...} names that figure; a label with
    neither (an equation, a mid-paragraph anchor, one planted at the
    start of a list/code listing/etc.) falls back to the title of
    whichever heading encloses it -- the book always refers to these as
    "Section \\ref{X}"/"Chapter \\ref{X}", so the raw label name alone
    would read as nonsense text in place of a section title. Only a
    label with no enclosing heading at all (shouldn't happen -- every
    chapter opens with \\chapter{...}) falls back to its own name.
    """
    label_map = {}
    for stem in CHAPTER_STEMS:
        path = BOOK_DIR / f"{stem}.tex"
        if not path.exists():
            continue
        text = swap_label_before_caption(hoist_labels_out_of_captions(path.read_text(encoding="utf-8")))
        pending_title = None
        pending_caption = None
        enclosing_title = None
        pos = 0
        while pos < len(text):
            m = _LABEL_CONTEXT_TOKEN.search(text, pos)
            if not m:
                break
            if text[pos:m.start()].strip():
                # real content between the last heading/caption and here
                pending_title = None
                pending_caption = None

            kind = m.lastgroup
            if kind == "chapstart":
                pos = m.end()
                continue
            if kind == "decorator":
                pos = _find_matching_brace(text, m.end() - 1)
                continue
            if kind in ("decorator2", "hypertarget"):
                pos = _skip_decorator2(text, m.end() - 1)
                continue
            if kind == "decorator3":
                pos = _skip_decorator3(text, m.end() - 1)
                continue
            if kind == "heading":
                j = _find_matching_brace(text, m.end() - 1)
                pending_title = clean_label_text(text[m.end():j - 1])
                pending_caption = None
                enclosing_title = pending_title
                pos = j
                continue
            if kind == "caption":
                j = _find_matching_brace(text, m.end() - 1)
                pending_caption = clean_label_text(text[m.end():j - 1])
                pending_title = None
                pos = j
                continue
            if kind == "label":
                j = _find_matching_brace(text, m.end() - 1)
                name = text[m.end():j - 1]
                if pending_title is not None:
                    label_map[name] = {"file": f"{stem}.md", "kind": "heading", "text": pending_title}
                elif pending_caption is not None:
                    label_map[name] = {"file": f"{stem}.md", "kind": "figure", "text": pending_caption}
                elif enclosing_title is not None:
                    # Not a heading/caption's own label (a mid-paragraph
                    # anchor, or one planted at the start of a list/code
                    # listing/etc.) -- but the book always refers to these
                    # as "Section \ref{X}"/"Chapter \ref{X}", so the raw
                    # label name alone (e.g. "ShowBrowser") would read as
                    # nonsense text where a section title belongs. Fall
                    # back to the title of whichever heading encloses it.
                    # Deliberately not "heading" kind: that also decides
                    # whether \label{X} is kept as a real \label (see
                    # preprocess()), which must stay a plain \hypertarget
                    # here since this label isn't the heading's own id.
                    label_map[name] = {"file": f"{stem}.md", "kind": "enclosing", "text": enclosing_title}
                else:
                    label_map[name] = {"file": f"{stem}.md", "kind": "other", "text": name}
                pos = j
                continue
    return label_map


LABEL_MAP = build_label_map()

# Populated by number_exercises() as it assigns each real exercise its
# chapter.exercise id, across the whole run -- the AI exercise-feedback
# Worker's manifest (see build_exercise_manifest()). Keying off the same
# counter that produces the id printed in the book means there's no
# second parser to keep in sync and no way for an id to drift.
EXERCISE_MANIFEST = {}


def _web_image_ext_path(path):
    """Pictures/X.pdf (or an extension-less Pictures/X, which LaTeX
    resolves by trying .pdf/.png/... in turn) -> the web-friendly
    Pictures/X.png this script's own image batch actually produces."""
    if path.lower().endswith((".png", ".jpg", ".jpeg", ".gif")):
        return path
    if path.lower().endswith(".pdf"):
        return path[:-4] + ".png"
    return path + ".png"


def build_wrapfigure_images():
    """Every Pictures/X.png inside a \\begin{wrapfigure}[lines]{l or r}
    {width} anywhere in the book, mapped to its 'l'/'r' placement --
    wrapfigure images are meant to float beside body text (their whole
    point), not sit centered on their own line like every other figure,
    so postprocess() needs to know both which images these are (to skip
    centering them) and which side to float them on. Pandoc drops the
    distinction entirely by the time postprocess() sees plain markdown
    (\\begin{wrapfigure} and \\begin{center} both collapse to the same
    bare ![](...)), so this has to be figured out from the raw LaTeX
    source instead, the same way LABEL_MAP is.
    """
    images = {}
    pattern = re.compile(
        r"\\begin\{wrapfigure\}(?:\[[^\]]*\])?\{([lr])\}.*?\\end\{wrapfigure\}",
        re.DOTALL,
    )
    img_pattern = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^{}]*)\}")
    for stem in CHAPTER_STEMS:
        path = BOOK_DIR / f"{stem}.tex"
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for m in pattern.finditer(text):
            placement = m.group(1)
            for im in img_pattern.finditer(m.group(0)):
                images[_web_image_ext_path(im.group(1))] = placement
    return images


WRAPFIGURE_IMAGES = build_wrapfigure_images()

# LaTeX accent commands that show up in author names (BibTeX escapes them
# so they survive non-UTF-8 tools) -- e.g. Lipova{\v c}a.
LATEX_ACCENTS = {
    "v c": "č", "v C": "Č", "v s": "š", "v S": "Š", "v z": "ž", "v Z": "Ž",
    "'e": "é", "'a": "á", "'i": "í", "'o": "ó", "'u": "ú",
    "`e": "è", "`a": "à", "~n": "ñ", '"o': "ö", '"u': "ü",
}


def clean_bib_text(text):
    """Flatten a BibTeX field value into plain display text: brace-protected
    capitalization ({{Title}}, {F}unctional), name/case escapes ({\\v c}),
    \\# and friends, and a \\texttt{URL}/\\url{URL} howpublished note
    turned into a real link.
    """
    for cmd, replacement in LATEX_ACCENTS.items():
        text = text.replace("{\\" + cmd + "}", replacement)
    text = strip_balanced_macro(text, "texttt", lambda arg: f"<{arg}>")
    text = strip_balanced_macro(text, "url", lambda arg: f"<{arg}>")
    text = text.replace(r"\#", "#").replace(r"\&", "&").replace(r"\%", "%")
    text = text.replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", text).strip()


def _split_bib_names(field):
    """BibTeX author/editor lists are " and "-separated; each name is
    either "First Last" or "Last, First", and a multi-word surname may be
    brace-protected ("Simon {Peyton Jones}") so it isn't misread as
    multiple names. That brace is the only thing distinguishing a
    protected surname from an ordinary "First Last" name once it's
    cleaned away, so it has to be checked before clean_bib_text() strips
    it. Returns a list of (display_name, surname) pairs.
    """
    names = []
    for raw in field.split(" and "):
        raw = raw.strip()
        if not raw:
            continue
        protected = re.search(r"\{([^{}]+)\}\s*$", raw)
        if protected:
            surname = clean_bib_text(protected.group(1))
            display = clean_bib_text(raw)
        elif "," in raw:
            surname_part, _, rest = raw.partition(",")
            surname = clean_bib_text(surname_part)
            display = f"{clean_bib_text(rest)} {surname}".strip()
        else:
            display = clean_bib_text(raw)
            tokens = display.split()
            surname = tokens[-1] if tokens else display
        names.append((display, surname))
    return names


def format_author_list(field):
    """Full "First Last, First Last, and First Last" form, for the
    bibliography entry itself."""
    names = [d for d, _ in _split_bib_names(field)]
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1]) + f", and {names[-1]}"


def format_citation_authors(field):
    """Short "Surname" / "Surname1 and Surname2" / "Surname1 et al." form,
    for an inline \\cite/\\citeyear."""
    surnames = [s for _, s in _split_bib_names(field)]
    if not surnames:
        return ""
    if len(surnames) == 1:
        return surnames[0]
    if len(surnames) == 2:
        return f"{surnames[0]} and {surnames[1]}"
    return f"{surnames[0]} et al."


def parse_bibtex(path):
    """Minimal BibTeX parser: enough for this book's big.bib (no @string
    macros, no crossref-inheritance), handling BibDesk's brace-nesting
    (double braces for full-title case protection, single-word braces for
    partial protection) via the same balanced-brace scanner used
    everywhere else in this script.
    """
    entries = {}
    if not path.exists():
        return entries
    text = path.read_text(encoding="utf-8", errors="replace")
    entry_start = re.compile(r"@(\w+)\{([^,\s]+),")
    pos = 0
    while True:
        m = entry_start.search(text, pos)
        if not m:
            break
        entry_type, key = m.group(1).lower(), m.group(2)
        fields = {}
        fpos = m.end()
        field_re = re.compile(r"\s*([A-Za-z][A-Za-z-]*)\s*=\s*")
        while True:
            fm = field_re.match(text, fpos)
            if not fm:
                break
            name = fm.group(1).lower()
            vpos = fm.end()
            if vpos < len(text) and text[vpos] == "{":
                j = _find_matching_brace(text, vpos)
                value = text[vpos + 1:j - 1]
                fpos = j
            else:
                # bare/unbraced value, e.g. Year = 1987
                vm = re.match(r"[^,}]*", text[vpos:])
                value = vm.group(0)
                fpos = vpos + vm.end()
            fields[name] = value
            # optional trailing comma before the next field or entry close
            comma = re.match(r"\s*,", text[fpos:])
            if comma:
                fpos += comma.end()
        entries[key] = {"type": entry_type, "fields": fields}
        pos = fpos
    return entries


BIB_ENTRIES = parse_bibtex(BOOK_DIR / "big.bib")


def format_bib_entry(key):
    """One reference-list entry, formatted roughly per the book's own
    (Chicago, author-date) bibliography style."""
    entry = BIB_ENTRIES.get(key)
    if not entry:
        return f"**{key}**: (source not found in big.bib)"
    f = entry["fields"]
    kind = entry["type"]
    title = clean_bib_text(f.get("title", key))
    year = clean_bib_text(f.get("year", "n.d."))

    if "author" in f:
        who = format_author_list(f["author"])
    elif "editor" in f:
        editor_names = _split_bib_names(f["editor"])
        label = "eds." if len(editor_names) > 1 else "ed."
        who = f"{format_author_list(f['editor'])} ({label})"
    else:
        who = ""

    publisher = clean_bib_text(f["publisher"]) if "publisher" in f else ""
    booktitle = clean_bib_text(f["booktitle"]) if "booktitle" in f else ""
    journal = clean_bib_text(f["journal"]) if "journal" in f else ""
    pages = clean_bib_text(f["pages"]) if "pages" in f else ""
    howpublished = clean_bib_text(f["howpublished"]) if "howpublished" in f else ""
    note = clean_bib_text(f["note"]) if "note" in f else ""

    parts = [who] if who else []
    parts.append(f"*{title}*" if kind in ("book", "proceedings") else f"“{title}”")
    if kind == "inproceedings" and booktitle:
        tail = f"In *{booktitle}*"
        if pages:
            tail += f", {pages}"
        parts.append(tail)
    elif kind == "incollection" and booktitle:
        parts.append(f"In *{booktitle}*")
    elif kind == "article" and journal:
        parts.append(f"*{journal}*" + (f", {f['volume']}" if "volume" in f else ""))
    if publisher and kind != "misc":
        parts.append(publisher)
    parts.append(year)
    text = ", ".join(p for p in parts if p) + "."
    for extra in (howpublished, note):
        if extra:
            text += f" {extra}" + ("" if extra.endswith(".") else ".")
    return text


# Short link labels for the back-of-book index (a term can rack up dozens
# of chapter mentions -- "1, 2, 15" reads far better than the full title
# repeated every time).
CHAPTER_SHORT_LABELS = {str(i): f"Ch. {i}" for i in range(0, 23)}
CHAPTER_SHORT_LABELS.update({
    "appendix1": "Appendix", "glossary": "Glossary", "opsTable": "Operators",
    "otherHs": "Other implementations", "errors": "Errors", "projects": "Projects",
    "further": "Problem solving",
})


def _split_index_level(s, ch):
    """Split an \\index{...} argument on `ch` (! between hierarchy levels,
    @ between a sort key and its display text), skipping occurrences that
    are escaped (\\!) or inside a brace group (so a literal ! or @ that
    happens to land inside e.g. \\texttt{...} doesn't split the entry)."""
    parts = []
    current = []
    depth = 0
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            current.append(s[i:i + 2])
            i += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        if c == ch and depth == 0:
            parts.append("".join(current))
            current = []
            i += 1
            continue
        current.append(c)
        i += 1
    parts.append("".join(current))
    return parts


def _index_anchor_id(stem, level_path):
    """Deterministic, URL-safe anchor id for the first occurrence of a
    given index term within a given chapter. Shared between
    mark_first_index_occurrences() (which plants the anchor in the
    chapter text) and build_index_tree() (which points the index page's
    link at it) purely by both computing the same id from the same
    (stem, level_path) pair -- no need to coordinate through anything
    else, e.g. position in the source text, which could easily drift
    out of sync between the two (build_index_tree scans the raw file
    directly; preprocess() sees it after earlier steps have already
    touched it).
    """
    # Symbol-only terms (e.g. "@", "&", "\forall" once cleaned to "∀") have
    # no letters/digits at all, so the a-z0-9 slug below comes out empty --
    # falling back to a fixed placeholder there would collide two different
    # symbol terms in the same chapter onto the same id (seen for real: Ch.
    # 17's "&" and ">*>" both wanting "ix-17-x"). Hash the raw key instead,
    # so it stays deterministic (same key -> same id, still in sync with
    # build_index_tree()) but distinct per term.
    def _slug(key):
        s = re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-")
        return s or "s" + hashlib.md5(key.encode()).hexdigest()[:6]

    slug = "-".join(_slug(key) for key in level_path)
    return f"ix-{stem}-{slug}"


def _scan_index_calls(text):
    """Yield (start, end, level_path, see_target, levels, anchorable) for
    every \\index{...} call in text, in source order. `anchorable` is True
    for exactly one occurrence of a given level_path per call to this
    generator: the first one that is both a real term (not a |see{}
    cross-reference) and outside an alltt-derived code listing (see below).
    Shared by mark_first_index_occurrences() (plants a \\hypertarget{} at
    each anchorable occurrence) and build_index_tree() (points the index
    page's link at that same spot) so the two independent scans -- one
    over text already reshaped by earlier preprocess() steps, one over
    the chapter's raw file straight off disk -- agree on what "first"
    means without needing to coordinate any other way.

    Several contexts can't safely receive a \\hypertarget{...}{}, verified
    directly against pandoc rather than assumed -- an \\index{} occurrence
    in any of them is never anchorable; if every occurrence of a term in a
    chapter happens to fall in one, that term simply gets no precise
    anchor there (the caller falls back to linking the chapter as a
    whole, as it did before this existed):

    - alltt listings (and the \\so...\\st shorthand for the same): they
      bypass Pandoc's LaTeX parsing entirely (simplify_alltt_body
      flattens them to plain text by hand, the same reason a mid-listing
      \\label{} has to be pulled out rather than left in place -- see
      that function's docstring), so a hypertarget left inside one would
      show up as literal, visible "\\hypertarget{ix-...}{}" text in the
      rendered code block.
    - \\texttt{...} arguments: pandoc turns these into an inline Code
      node, which can only hold literal text -- any \\hypertarget nested
      inside is silently dropped (confirmed: \\texttt{\\hypertarget{x}{}y}
      -> plain `y`, no trace of the anchor at all), unlike e.g.
      \\textbf{...}/\\emph{...}, which keep it (-> **[]{#x}y**).
    - display math (\\[...\\], $$...$$) and inline math ($...$): not
      real LaTeX content to Pandoc's math parser, so a hypertarget there
      is dropped the same way.
    - the gap between \\begin{itemize,titemize,description,enumerate} and
      its first \\item: confirmed dropped entirely (pandoc has nowhere
      to attach floating content before the list's first item starts).
    - commented-out lines (an unescaped "%" earlier on the same source
      line): the \\index{} call itself never reaches pandoc at all, so
      textually matching it here would plant a hypertarget that's just
      as dead -- and, independently of anchoring, a commented-out
      \\index{} was never really "in the book" and arguably shouldn't
      count as making that chapter contain the term either.
    """
    def _spans(pat):
        return [(m.start(), m.end()) for m in re.finditer(pat, text, flags=re.DOTALL)]

    unsafe_spans = _spans(r"\\begin\{alltt\}.*?\\end\{alltt\}|\\so\b.*?\\st\b")
    # (?<!\\) on the opening \[ rules out "\\[-9pt]" (a real, common LaTeX
    # line-break-with-spacing, \\ followed by a [len] argument) being
    # misread as the start of a \[...\] display-math block and then
    # swallowing everything up to some unrelated \] far later in the
    # chapter as one giant bogus "unsafe" span (found for real: Chapter
    # 20's tabular row spacing did exactly this).
    unsafe_spans += _spans(r"(?<!\\)\\\[.*?\\\]|\$\$.*?\$\$")
    unsafe_spans += _spans(r"(?<!\\)\$[^$]*(?<!\\)\$")
    unsafe_spans += _spans(
        r"\\begin\{(?:itemize|titemize|description|enumerate)\}.*?(?=\\item\b)"
    )
    for m in re.finditer(r"\\texttt\{", text):
        j = _find_matching_brace(text, m.end() - 1)
        unsafe_spans.append((m.start(), j))

    def _unsafe(start):
        return any(a <= start < b for a, b in unsafe_spans)

    def _commented_out(start):
        line_start = text.rfind("\n", 0, start) + 1
        line = text[line_start:start]
        return bool(re.search(r"(?<!\\)%", line))

    seen = set()
    pos = 0
    pattern = re.compile(r"\\index\{")
    while True:
        m = pattern.search(text, pos)
        if not m:
            return
        j = _find_matching_brace(text, m.end() - 1)
        arg = text[m.end():j - 1]
        if _commented_out(m.start()):
            pos = j
            continue
        levels, see_target = parse_index_entry(arg)
        level_path = tuple(sort_key for sort_key, _ in levels)
        valid = level_path and not see_target and all(k.strip() for k in level_path)
        anchorable = valid and level_path not in seen and not _unsafe(m.start())
        if anchorable:
            seen.add(level_path)
        yield m.start(), j, level_path, see_target, levels, anchorable
        pos = j


def mark_first_index_occurrences(tex, stem):
    """The back-of-book index used to link every term only to the
    *chapter* it appears in (Figure X.Y), not the specific spot within
    it -- \\index{...} carries no reader-visible content, so nothing
    was ever left behind to link to. Plant a real, invisible anchor
    (\\hypertarget{...}{}, the same mechanism used for \\label{} that
    can't stay a real \\label -- see preprocess()) at the first
    anchorable occurrence of each distinct index term in this chapter
    (see _scan_index_calls), so the index page can point there directly
    instead. Later occurrences of the same term in the same chapter are
    left as plain \\index{...}, still stripped with no anchor by the
    generic pass further down -- the index page's link only ever needs
    to reach *a* mention of the term in that chapter, and anchoring every
    single occurrence would scatter far more invisible anchors through
    the text than useful, for no reader-visible benefit.

    Must run first, before anything else in preprocess() touches
    \\index{...} or reshapes the surrounding text, since build_index_tree()
    (which this has to stay in exact agreement with about what "first"
    means) scans each chapter's raw, unmodified file from disk.
    """
    out = []
    pos = 0
    for start, end, level_path, _see_target, _levels, anchorable in _scan_index_calls(tex):
        out.append(tex[pos:start])
        if anchorable:
            out.append(r"\hypertarget{%s}{}" % _index_anchor_id(stem, level_path))
        else:
            out.append(tex[start:end])
        pos = end
    out.append(tex[pos:])
    return "".join(out)


def parse_index_entry(arg):
    """\\index{...} syntax (makeidx convention): term[!subterm...][@display]
    [|( or |) (range markers, meaningless without page numbers, ignored)
    or |see{...}/|seealso{...}]. Returns (levels, see_target) where levels
    is [(sort_key, display_text), ...], one pair per hierarchy level, and
    see_target is a cleaned "see also" string or None.
    """
    # |( and |) (range markers) have no argument; |see{...}/|seealso{...}
    # do, and that argument routinely contains further braces of its own
    # (\index{sequencing|see{\texttt{do}}}), so it needs the same
    # balanced-brace scan as everything else, not a [^{}]* regex.
    see_target = None
    if arg.endswith("|(") or arg.endswith("|)"):
        arg = arg[:-2]
    else:
        m = re.search(r"\|(see|seealso)\{", arg)
        if m and _find_matching_brace(arg, m.end() - 1) == len(arg):
            target = arg[m.end():-1]
            see_target = clean_label_text(target)
            arg = arg[:m.start()]

    levels = []
    for level in _split_index_level(arg, "!"):
        # Exactly one @ is the documented syntax (key@display); rejoin
        # anything past a second one rather than silently dropping it --
        # e.g. one entry in the book has a doubled @ that looks like a
        # source typo.
        segments = _split_index_level(level, "@")
        sort_key = clean_label_text(segments[0])
        display = clean_label_text("@".join(segments[1:])) if len(segments) > 1 else sort_key
        levels.append((sort_key or display, display or sort_key))
    return levels, see_target


def build_index_tree():
    """Scan every chapter's real \\index{...} entries into a term tree:
    {sort_key: {"display": str, "files": {stem: anchor_id|None}, "see":
    str|None, "children": {...}}}. Terms merge across chapters (and
    across slightly different \\index{} spellings of the same term) by
    sort key, e.g. "scale@\\texttt{scale}" always merging under "scale".
    files maps each chapter this term appears in to the anchor id of its
    first *anchorable* occurrence there (see _scan_index_calls, and
    mark_first_index_occurrences which plants the matching
    \\hypertarget{...}{} in the chapter text using the exact same
    (stem, level_path) -> id scheme via _index_anchor_id) -- so the index
    page can link straight to that spot instead of just the chapter as a
    whole. None means the term only ever occurs there inside an alltt
    listing, so no anchor exists to link to; the index page falls back to
    linking the chapter as a whole, as it did before this existed.
    """
    root = {}
    for stem in CHAPTER_STEMS:
        path = BOOK_DIR / f"{stem}.tex"
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for _start, _end, level_path, see_target, levels, anchorable in _scan_index_calls(text):
            if any(not sort_key.strip() for sort_key, _ in levels):
                # A handful of entries index a symbol via a macro this
                # script doesn't decode (\imp, \forall in math mode, ...)
                # and clean to nothing -- not a useful web index term.
                continue
            node_dict = root
            node = None
            for sort_key, display in levels:
                node = node_dict.setdefault(
                    sort_key, {"display": display, "files": {}, "see": None, "children": {}}
                )
                node_dict = node["children"]
            if node is None:
                continue
            if see_target:
                node["see"] = see_target
            elif anchorable:
                node["files"][stem] = _index_anchor_id(stem, level_path)
            elif stem not in node["files"]:
                node["files"][stem] = None
    return root


def _render_index_node(sort_key, node, depth):
    label = CHAPTER_SHORT_LABELS
    indent = "  " * depth
    bullet = f"{indent}- **{node['display']}**" if depth == 0 else f"{indent}- {node['display']}"
    if node["see"]:
        line = f"{bullet} — see *{node['see']}*"
    else:
        def _link(f):
            anchor = node["files"][f]
            target = f"{f}.md#{anchor}" if anchor else f"{f}.md"
            return f"[{label.get(f, f)}]({target})"

        links = ", ".join(_link(f) for f in sorted(node["files"], key=_chapter_sort_key))
        line = f"{bullet} — {links}" if links else bullet
    lines = [line]
    for child_key in sorted(node["children"], key=str.lower):
        lines.extend(_render_index_node(child_key, node["children"][child_key], depth + 1))
    return lines


def _chapter_sort_key(stem):
    return (0, int(stem)) if stem.isdigit() else (1, CHAPTER_STEMS.index(stem))


def build_index_page(out_dir: Path):
    tree = build_index_tree()
    lines = ["Index", "=====", ""]
    by_letter = {}
    for sort_key, node in tree.items():
        letter = (sort_key[:1] or "#").upper()
        by_letter.setdefault(letter, []).append(sort_key)
    for letter in sorted(by_letter):
        lines.append(f"### {letter}")
        lines.append("")
        for sort_key in sorted(by_letter[letter], key=str.lower):
            lines.extend(_render_index_node(sort_key, tree[sort_key], 0))
        lines.append("")
    # Not "index.md": mdBook reserves index.html for the book's own
    # landing page (a copy of SUMMARY.md's first entry) -- a src/index.md
    # of ours would silently win that filename collision and replace the
    # landing page with this term index instead.
    out_path = out_dir / "term-index.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def chapter_titles():
    """stem -> cleaned title, read from each file's own \\chapter{...} or
    \\chapter*{...} (root.tex \\includes every CHAPTER_STEMS file at
    exactly that level -- one chapter/appendix heading each)."""
    titles = {}
    pattern = re.compile(r"\\chapter\*?\{")
    for stem in CHAPTER_STEMS:
        path = BOOK_DIR / f"{stem}.tex"
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        m = pattern.search(text)
        if not m:
            continue
        j = _find_matching_brace(text, m.end() - 1)
        titles[stem] = clean_label_text(text[m.end():j - 1])
    return titles


def _numbered_chapter_labels():
    """[(stem, label), ...] for every CHAPTER_STEMS file: chapters 1-21
    numbered, 0's bare \\chapter* left as-is (e.g. "Preface"), and
    everything from root.tex's \\appendix onward lettered (Appendix A,
    B, ...) -- the book's own numbering scheme, read from each file's
    real \\chapter{...}/\\chapter*{...} title via chapter_titles().
    """
    titles = chapter_titles()
    appendix_start = CHAPTER_STEMS.index("appendix1")
    labels = []
    for i, stem in enumerate(CHAPTER_STEMS):
        title = titles.get(stem, stem)
        if stem == "0":
            label = title
        elif i < appendix_start:
            label = f"Chapter {stem}: {title}"
        else:
            letter = chr(ord("A") + (i - appendix_start))
            label = f"Appendix {letter}: {title}"
        labels.append((stem, label))
    return labels


def build_license_page(out_dir: Path):
    """A short front-matter page, listed first in SUMMARY.md ahead of the
    Preface, carrying the CC BY-NC-SA 4.0 license for the online edition."""
    lines = [
        "License",
        "=" * 7,
        "",
        "This online edition of *Haskell: The Craft of Functional "
        "Programming* is licensed under a "
        "[Creative Commons Attribution-NonCommercial-ShareAlike 4.0 "
        "International License](https://creativecommons.org/licenses/by-nc-sa/4.0/) "
        "(CC BY-NC-SA 4.0).",
        "",
        "This book was previously published by Pearson Education Limited.",
        "",
        "Under this license you are free to:",
        "",
        "-   **Share** -- copy and redistribute the material in any medium "
        "or format",
        "-   **Adapt** -- remix, transform, and build upon the material",
        "",
        "under the following terms:",
        "",
        "-   **Attribution** -- You must give appropriate credit, provide "
        "a link to the license, and indicate if changes were made.",
        "-   **NonCommercial** -- You may not use the material for "
        "commercial purposes.",
        "-   **ShareAlike** -- If you remix, transform, or build upon the "
        "material, you must distribute your contributions under the same "
        "license as the original.",
        "",
        "No additional restrictions -- you may not apply legal terms or "
        "technological measures that legally restrict others from doing "
        "anything the license permits.",
        "",
        "© Simon Thompson.",
    ]
    out_path = out_dir / "license.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def build_summary_page(out_dir: Path):
    """SUMMARY.md, in the exact structure mdBook requires for its sidebar:
    an unlisted prefix chapter (the Preface), a numbered "Chapters" part,
    a lettered "Appendices" part, the Lean proof companion, then Index/References as unlisted
    suffix chapters after a horizontal rule. See
    https://rust-lang.github.io/mdBook/format/summary.html
    """
    labels = dict(_numbered_chapter_labels())
    appendix_start = CHAPTER_STEMS.index("appendix1")
    # Preface must stay first: mdBook's index.html (the site's landing
    # page at the root URL) is a copy of SUMMARY.md's first entry.
    lines = ["# Summary", "", f"[{labels['0']}](0.md)", "[License](license.md)", "", "# Chapters", ""]
    for stem in CHAPTER_STEMS[1:appendix_start]:
        lines.append(f"- [{labels[stem]}]({stem}.md)")
    lines += ["", "# Appendices", ""]
    for stem in CHAPTER_STEMS[appendix_start:]:
        lines.append(f"- [{labels[stem]}]({stem}.md)")
    # The Lean proof companion: its own part, with pages made by lean2md.py.
    from lean2md import summary_lines
    lines += ["", *summary_lines()]
    lines += ["", "---", "", "[Index](term-index.md)", "[References](bibliography.md)"]
    out_path = out_dir / "SUMMARY.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


# Plain LaTeX text-mode escapes that survive into code listings; only
# meaningful once we're inside a verbatim block (elsewhere pandoc's LaTeX
# reader already converts these on its own).
ESCAPED_CHARS = {
    r"\#": "#", r"\$": "$", r"\%": "%", r"\&": "&",
    r"\@": "@", r"\_": "_",
    r"\^{}": "^",
}

# \{ and \} (literal brace characters, e.g. \minx{\{-} for Haskell's `{-`
# comment delimiter) can't be unescaped to real '{'/'}' this early: the
# code block they're in is about to be spliced back into the full chapter
# text, which then goes through several more balanced-brace macro strips
# (\index, \minx, \ref, ...) scanning the *whole* document. A bare '}'
# sitting in what's now plain code-block text would be misread as closing
# some later, unrelated group. Placeholder now, swap back to real
# characters only once (in preprocess(), after all of that has run).
BRACE_PLACEHOLDER_OPEN = "\uE000"
BRACE_PLACEHOLDER_CLOSE = "\uE001"

# Bare font/typeface declarations with no argument -- meaningless in a
# code block that's monospace already, so just drop the token.
FONT_DECLARATIONS = (
    "ttfamily", "itshape", "slshape", "bfseries", "rmfamily", "normalfont",
    "mi", "latt", "mytt", "smtt", "em", "tt", "bf", "rm", "it", "sl",
)


def simplify_alltt_body(body: str, in_beware: bool = False):
    """alltt lets LaTeX commands appear inside literal code (unlike
    verbatim); the book leans on that for right-aligned annotations
    (\\hfill\\textrm{...}), underlining a rewritten sub-term
    (\\underline{...}), literal backslashes in string literals (\\bs{n}
    for "\\n"), and subscript/superscript pseudocode notation (\\vone,
    \\subscr{g}{i}, ...) in generic function-pattern listings. verbatim
    won't interpret any of that, so flatten it all to plain text before
    the env swap.

    Returns (cleaned_body, labels): a handful of listings plant a
    \\label{X} inside the code (naming a definition so prose elsewhere can
    link to it), which can't stay literal text in the displayed code, but
    also can't become \\hypertarget{X}{} in place either -- that's a real
    LaTeX command, meaningless as inert characters inside a literal
    environment. Pulled out here; the caller anchors them just before the
    code block instead.

    in_beware: whether this listing sits inside a \\beware box. A blank
    source line there (unlike one in an ordinary top-level alltt listing,
    which really is a blank line in print -- verbatim-like environments
    preserve those faithfully) gets collapsed away by \\beware's own
    \\parbox nesting in the real book -- confirmed directly against
    print, e.g. Chapter 3's "prop_max3" example is single-spaced there
    despite a blank source line between every line. A fenced code block
    has no such special-cased collapsing, so left alone this leaked
    straight through as an actually double-spaced listing on the web.
    """
    # A couple of listings \input{} an external file (e.g. FirstScript.hs,
    # Pictures.tex) rather than duplicating its source in the chapter --
    # splice the real file in so the listing isn't left as a literal
    # "\input{...}" line. Those files are themselves pre-escaped for
    # direct inclusion in an alltt block (e.g. FirstScript.hs opens with
    # \{- ... -\} for Haskell's `{-` comment), so this must run first and
    # let the rest of this function process the splice normally.
    def _resolve_input(m):
        path = BOOK_DIR / m.group(1)
        if not path.exists():
            return m.group(0)
        return path.read_text()
    body = re.sub(r"\\input\{([^{}]+)\}", _resolve_input, body)

    labels = []
    body = strip_balanced_macro(body, "label", lambda arg: labels.append(arg) or "")

    # \\  (LaTeX hard linebreak) shows up inside \begin{tabbing} blocks used
    # for a couple of nested "scope box" diagrams (e.g. Chapter 4's boxed
    # where-clause trace) and inside \beware boxes (whose \parbox nesting
    # stops alltt's normal per-source-line splitting from working, so
    # \\  is used to force each line explicitly instead) -- turn it into a
    # real newline before anything else touches single backslashes.
    #
    # \\  is always written at the end of its own source line, which
    # already has a real newline character right after it in the file
    # (ordinary .tex formatting, one statement per line) -- a plain
    # string .replace() doesn't consume that trailing newline, so it
    # survives *in addition to* the newline the replacement just added,
    # doubling every such line break into a blank line. That is invisible
    # in the printed book (LaTeX's own \\  already ends the line; the
    # incidental source newline after it is inert either way), but very
    # visible here: a fenced code block preserves blank lines literally,
    # so e.g. Chapter 5's fibStep/fibTwoStep comparison ends up rendered
    # as five separate paragraphs of code instead of five plain lines.
    # Consume that one optional trailing newline (plus any trailing
    # horizontal whitespace before it) as part of the same replacement so
    # \\  always becomes exactly one line break, matching print, not two.
    body = re.sub(r"\\\\[ \t]*\n?", "\n", body)

    # Inline/display math delimiters -- keep the content, drop the wrapper.
    # Must run before \bs{...} below: \bs{}\bs{}[x] (Haskell's \\ operator,
    # written as two separate literal-backslash macros because a raw "\\"
    # inside alltt would be read as a LaTeX linebreak) expands to two real
    # backslashes immediately followed by "[" -- if this math-delimiter
    # pass ran after that, it would misparse the second backslash + "[" as
    # a "\[" display-math opener and eat it.
    body = re.sub(r"\\\(|\\\)|\\\[|\\\]", "", body)
    body = re.sub(r"(?<!\\)\$([^$]*)\$", r"\1", body)

    body = re.sub(r"\\hfill\s*", "  -- ", body)

    # Subscripts (\vone, \subscr{v}{1}, ...) render as "v1" here, not
    # "v_1" -- inside a monospace code listing there's no way to show a
    # real typeset subscript, and the underscore reads as if it were
    # part of the identifier itself rather than a subscript marker.
    # Superscripts keep their "^" separator (\up{2}/\superscr{n}{2} ->
    # "n^2"): unlike subscripts, dropping it would change the meaning
    # (n2 doesn't read as "n squared").
    if SUBSCRIPT_SHORTHANDS:
        shorthand_pat = re.compile(
            r"\\(" + "|".join(re.escape(k) for k in SUBSCRIPT_SHORTHANDS) + r")(?![a-zA-Z])"
        )
        body = shorthand_pat.sub(lambda m: SUBSCRIPT_SHORTHANDS[m.group(1)].replace("_", ""), body)

    body = strip_two_arg_macro(body, "subscr", lambda a, b: f"{a}{b}")
    body = strip_two_arg_macro(body, "smsubscr", lambda a, b: f"{a}{b}")
    body = strip_two_arg_macro(body, "superscr", lambda a, b: f"{a}^{b}")
    body = strip_two_arg_macro(body, "rule", lambda a, b: "")  # decorative spacer rule

    body = strip_balanced_macro(body, "bs", lambda arg: "\\" + arg)
    body = strip_balanced_macro(body, "up", lambda arg: "^" + arg)  # Chapter 20's local \up{n}
    body = strip_balanced_macro(body, "symbol", lambda arg: chr(int(arg)))
    body = strip_balanced_macro(body, "hspace", lambda arg: "    ")
    body = strip_balanced_macro(body, "hspace*", lambda arg: "    ")
    body = strip_balanced_macro(body, "vertline", lambda arg: "")  # decorative connector line
    body = strip_balanced_macro(body, "ensuremath", lambda arg: arg)
    # \colorbox{color}{text} -- print-only highlighting (e.g. Chapter 3's
    # simulated GHCi error messages, \colorbox{white}{use of `-' at
    # ...}); no web equivalent needed inside a code block, just keep the
    # text. Pandoc doesn't recognize it either way, so left alone it
    # leaks as literal "\colorbox{white}{...}" in the rendered code.
    body = strip_two_arg_macro(body, "colorbox", lambda color, text: text)

    # Collapse a genuinely blank (or whitespace-only) source line -- see
    # in_beware's docstring note above -- before the "\ " conversion
    # just below turns a *deliberate* single-line separator (e.g.
    # Chapter 5's fibStep/fibTwoStep example, written "\ \\ " on its own
    # line) into something that would otherwise look identical: a line
    # containing only a space. Run first, so that distinction is still
    # visible: a bare "\ " isn't matched by [ \t]* (it contains a
    # backslash), so a deliberate separator line survives this untouched
    # and only a truly-empty-or-plain-whitespace line collapses.
    if in_beware:
        body = re.sub(r"\n[ \t]*\n+", "\n", body)

    # Bare \  (a backslash followed by a literal space -- LaTeX's
    # "explicit interword space", used here purely for indentation, e.g.
    # "\ \ \ \ No instance for ..." = 4 spaces). Not real LaTeX
    # whitespace-collapsing behavior to worry about inside alltt (which
    # already preserves whitespace verbatim) -- it's simply never
    # processed at all, so it leaks as the literal two characters
    # "\ " instead of becoming a single space.
    body = re.sub(r"\\ ", " ", body)
    # \makebox[width][pos]{text}, e.g. \makebox[0pt][l]{/}\tone (a
    # zero-width "/" overlaid on the following character, in one of the
    # ex-\so/\st type-checking examples in Chapter 11) -- drop the
    # optional positioning args, keep the content.
    body = re.sub(r"\\makebox(?:\[[^\]]*\])*\{([^{}]*)\}", r"\1", body)

    # \begin{minipage}{1in}\begin{tabbing} ... \end{tabbing}\end{minipage}:
    # a boxed sub-diagram nested inside a code listing. We can't draw the
    # box in plain text, so drop the environment scaffolding and keep the
    # (now newline-broken, see above) content.
    body = re.sub(r"\\begin\{minipage\}(?:\{[^}]*\})?", "", body)
    body = re.sub(r"\\end\{minipage\}", "", body)
    body = re.sub(r"\\begin\{tabbing\}", "", body)
    body = re.sub(r"\\end\{tabbing\}", "", body)

    # {\rm text} / {\it text} / ... -- old-style bare font-switch group.
    # Requires a word boundary + real separator (space, or {} as in
    # `{\rm{}or}`) after the command name so this can't misfire on a
    # longer command sharing the same prefix, e.g. \ttfamily starting
    # with \tt.
    body = re.sub(r"\{\\(?:rm|it|sl|bf)(?![a-zA-Z])(?:\{\}|\s+)([^{}]*)\}", r"\1", body)

    body = body.replace(r"\ldots", "...")
    body = re.sub(r"\\bl(?![a-zA-Z])", "", body)  # forces a blank line in the listing
    body = re.sub(r"\\hrulefill", "", body)

    for name, symbol in SYMBOL_MACROS.items():
        body = re.sub(r"\\" + name + r"(?![a-zA-Z])(\{\})?", symbol, body)

    # A couple of spots in the book write \texttt[x] (square brackets) by
    # typo instead of \texttt{x}; strip_balanced_macro only handles the
    # brace form, so drop the bare command name and leave "[x]" as-is.
    body = re.sub(r"\\texttt(?=\[)", "", body)

    for macro in ("texttt", "textrm", "textbf", "textsl", "underline",
                  "mbox", "framebox"):
        body = strip_balanced_macro(body, macro, lambda arg: arg)

    # \minx{X} is a pure index marker (no visible content of its own,
    # unlike the formatting macros above) -- dropping the wrapper but
    # keeping X, like those, would leak the index term as visible code
    # text (e.g. "above = (++)\minx{above}" -> "above = (++)above").
    body = strip_balanced_macro(body, "minx", lambda arg: "")

    for name in FONT_DECLARATIONS:
        body = re.sub(r"\\" + name + r"(?![a-zA-Z])", "", body)

    for esc, plain in ESCAPED_CHARS.items():
        body = body.replace(esc, plain)

    # See BRACE_PLACEHOLDER_OPEN/_CLOSE comment: don't unescape \{ / \}
    # to real brace characters yet, or they'd corrupt brace-depth counting
    # in the macro strips preprocess() still has to run over the whole
    # document (\index, \minx, \ref, ...). Swapped back to real braces at
    # the very end of preprocess().
    body = body.replace(r"\{", BRACE_PLACEHOLDER_OPEN).replace(r"\}", BRACE_PLACEHOLDER_CLOSE)

    return body, labels


def strip_newcommand_defs(text):
    """A couple of chapters define their own local macro right in the
    chapter body (e.g. Chapter 20 opens with
    \\newcommand{\\up}[1]{\\ensuremath{{}^{\\mbox{\\footnotesize\\texttt #1}}}}).
    Left in, pandoc parses the \\newcommand fine but its own expansion of
    the resulting macro is unreliable and leaks raw LaTeX into inline code
    spans -- so drop the definition itself; usages are handled by our own
    rules below (e.g. \\up{X} -> "^X") instead of relying on pandoc to
    expand them.
    """
    pattern = re.compile(r"\\newcommand\{\\[a-zA-Z]+\}(?:\[[0-9]+\])?\{")
    while True:
        m = pattern.search(text)
        if not m:
            break
        depth = 1
        j = m.end()
        while depth > 0 and j < len(text):
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
            j += 1
        text = text[:m.start()] + text[j:]
    return text


def _find_math_close(text, open_pos):
    """Index of the '$' closing the math span opened at open_pos, treating
    a '$' that occurs while brace-depth > 0 as literal content rather than
    a delimiter -- needed for e.g. \\boldmath{$\\pm$}, a $...$ span nested
    inside another macro's argument, which real (La)TeX math mode doesn't
    actually support nesting, but this book's DEFS0/miradefs macros make
    room for anyway. Returns None if unterminated.
    """
    depth = 0
    j = open_pos + 1
    while j < len(text):
        c = text[j]
        if c == "\\" and j + 1 < len(text):
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        elif c == "$" and depth == 0:
            return j
        j += 1
    return None


def _as_literal_texttt(cleaned):
    """Wrap already-cleaned plain text back in \\texttt{...} before
    splicing it into the LaTeX source. Pandoc's markdown writer escapes
    a bare ^ in ordinary prose (b^2 -> b\\^2, to avoid colliding with the
    superscript markdown extension) but never inside a Code inline node
    -- so route flattened math through one instead of emitting it as
    plain prose text. clean_label_text() already unescaped LaTeX's own
    special characters (%, &, #, _) as part of flattening to plain text,
    so they need re-escaping here or pandoc's LaTeX *reader* would trip
    over them the second time around (e.g. a stray % starting a comment).
    """
    if not cleaned:
        return ""
    protected = cleaned
    for ch in ("%", "&", "#", "_"):
        protected = protected.replace(ch, "\\" + ch)
    return r"\texttt{" + protected + "}"


def flatten_prose_math(text):
    """$...$/\\(...\\)/\\[...\\] in running prose (outside code listings,
    already handled inside simplify_alltt_body) -> plain text via
    clean_label_text. This book's math is mostly simple enough (angles,
    a Pythagorean a^2=b^2+c^2, an explicit quadratic formula) that
    flattening it reads fine without a MathJax dependency, and it's the
    same treatment already used for headings/captions/index terms rather
    than a one-off special case just for prose.
    """
    # \rightarrow\!\!\mid is drawn from a GHCi keyboard-shortcuts table to
    # mean the Tab key -- \rightarrow and \mid decode separately (below)
    # to "→" and "∣", which doesn't read as "Tab" the way ⇥ does.
    text = text.replace(r"\ensuremath{\rightarrow\!\!\mid}", "⇥")

    out = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == "\\" and i + 1 < n and text[i + 1] in "([":
            close = text.find(r"\)" if text[i + 1] == "(" else r"\]", i)
            if close != -1:
                out.append(_as_literal_texttt(clean_label_text(text[i + 2:close])))
                i = close + 2
                continue
        if c == "$":
            close = _find_math_close(text, i)
            if close is not None:
                out.append(_as_literal_texttt(clean_label_text(text[i + 1:close])))
                i = close + 1
                continue
        if text[i:i + 12] == r"\ensuremath{":
            close = _find_matching_brace(text, i + 11)
            out.append(_as_literal_texttt(clean_label_text(text[i + 12:close - 1])))
            i = close
            continue
        if c == "\\" and i + 1 < n:
            out.append(text[i:i + 2])
            i += 2
            continue
        out.append(c)
        i += 1
    result = "".join(out)

    # A handful of symbol macros (the card-suit shorthands, so far) get
    # used bare in running prose rather than wrapped in $...$/\ensuremath{}
    # -- real LaTeX still renders them correctly since \newcommand{\spade}
    # {\ensuremath{\spadesuit}} enters math mode on its own, but nothing
    # above touches text outside a math span, and Pandoc's LaTeX reader
    # just drops a bare command it doesn't recognize. Catch those here,
    # the same table simplify_alltt_body uses for code listings.
    for name, symbol in SYMBOL_MACROS.items():
        result = re.sub(r"\\" + name + r"(?![a-zA-Z])(\{\})?", symbol, result)
    return result


def escape_bare_underscores_in_texttt(text):
    """A bare `_` outside math mode is invalid LaTeX (needs `\\_`), but a
    handful of \\texttt{...} calls in the book have one anyway -- real
    LaTeX seems to tolerate it, pandoc's reader does not ("unexpected _"),
    so escape it before pandoc ever sees it. We edit the argument in
    place (don't remove \\texttt{...} itself), so track position rather
    than repeatedly re-searching from the start.
    """
    pattern = re.compile(r"\\texttt\{")
    pos = 0
    while True:
        m = pattern.search(text, pos)
        if not m:
            break
        j = _find_matching_brace(text, m.end() - 1)
        arg = text[m.end():j - 1]
        fixed = re.sub(r"(?<!\\)_", r"\\_", arg)
        text = text[:m.end()] + fixed + text[j - 1:]
        pos = m.end() + len(fixed) + 1
    return text


def _split_top_level_items(body):
    """Split the contents of a \\begin{exercises}/\\begin{exerciseone}
    block into (label, content) pairs, one per \\item, where label is
    None for a normal numbered exercise, or the (possibly empty) text of
    an explicit \\item[label] override (root.tex Chapter 12's exercises
    open with \\item[] of introductory prose that isn't itself a
    numbered exercise -- LaTeX's \\item[...] form skips the counter step
    that \\item alone triggers via \\theenumi, so it must not consume a
    number here either).

    Splits only on \\item at environment-nesting depth 0: several
    chapters' exercises contain a nested itemize/titemize sub-list (its
    own \\item's), which must not be mistaken for new exercises.
    """
    marks = []
    depth = 0
    for m in re.finditer(r"\\begin\{[a-zA-Z*]+\}|\\end\{[a-zA-Z*]+\}|\\item\b", body):
        text = m.group()
        if text.startswith(r"\begin"):
            depth += 1
        elif text.startswith(r"\end"):
            depth -= 1
        elif depth == 0:
            marks.append(m)
    if not marks:
        return [(None, body)]
    items = []
    n = len(body)
    for idx, m in enumerate(marks):
        after = m.end()
        label = None
        if after < n and body[after] == "[":
            close = body.find("]", after)
            label = body[after + 1:close]
            after = close + 1
        end = marks[idx + 1].start() if idx + 1 < len(marks) else n
        items.append((label, body[after:end]))
    return items


def _exercise_text_for_manifest(content):
    """A real exercise's raw content, as captured inside number_exercises()'s
    replace() closure, cleaned up enough to paste into an LLM prompt -- this
    is context for a model, not rendered HTML, so it doesn't need to be
    pixel-perfect. By this point in preprocess() (number_exercises() runs
    well after the \\ref/\\cite sentinels and the \\begin{alltt} ->
    \\begin{minted} conversion), most of the heavy lifting is already done;
    this just mops up what's left.
    """
    def _ref(m):
        return LABEL_MAP.get(m.group(1), {}).get("text", "")
    content = re.sub(r"XREFOPEN([A-Za-z0-9_\-]+)XREFCLOSE", _ref, content)
    content = re.sub(r"XCITE(?:YEAR|N)?OPEN.*?XCITECLOSE", "", content, flags=re.DOTALL)
    content = re.sub(
        r"\\begin\{minted\}\{haskell\}(.*?)\\end\{minted\}",
        lambda m: f"```haskell{m.group(1)}```",
        content,
        flags=re.DOTALL,
    )
    # Code blocks are already-correct Haskell, verbatim -- the LaTeX
    # unescaping below would otherwise mistake Haskell's own backslashes
    # (a lambda `\x ->`, the list-difference operator `\\`) for LaTeX
    # macros, and the whitespace collapsing further down would flatten
    # deliberately-indented layout. Stash each fenced block out, clean up
    # the surrounding prose, then restore the blocks completely untouched.
    code_blocks = []
    def _stash(m):
        code_blocks.append(m.group(0))
        return f"\x00{len(code_blocks) - 1}\x00"
    content = re.sub(r"```haskell.*?```", _stash, content, flags=re.DOTALL)

    content = content.replace("\\\\", "\n")  # LaTeX's own \\ line break
    content = re.sub(r"\\hypertarget\{[^{}]*\}\{\}", "", content)
    content = re.sub(r"\\texttt\{([^{}]*)\}", r"`\1`", content)
    content = re.sub(r"\\(?:emph|textbf|textit)\{([^{}]*)\}", r"\1", content)
    content = content.replace(r"\/", "")  # italic correction, zero-width
    # \{ and \} (literal brace characters) need protecting, via sentinels,
    # from the bare-grouping-brace strip below -- everything else in
    # ESCAPED_CHARS (see its own definition) unescapes straight to the
    # real character.
    content = content.replace(r"\{", "\x01").replace(r"\}", "\x02")
    for macro, char in ESCAPED_CHARS.items():
        content = content.replace(macro, char)
    content = content.replace(r"\,", " ").replace(r"\:", " ").replace("\\ ", " ")
    # Generic catch-all for anything still left: a macro with a single
    # braced arg keeps the arg, a bare macro (a font/style declaration,
    # e.g. old-style \em, \tt) is dropped, and the bare grouping braces
    # that declaration leaves behind are meaningless outside LaTeX, so
    # those go too -- only the two sentinels above still mark a real,
    # literal brace character by this point.
    content = re.sub(r"\\[a-zA-Z]+\{([^{}]*)\}", r"\1", content)
    content = re.sub(r"\\[a-zA-Z]+", "", content)
    content = content.replace("{", "").replace("}", "")
    content = content.replace("\x01", "{").replace("\x02", "}")
    content = re.sub(r"[ \t]+", " ", content)
    content = re.sub(r"\n{3,}", "\n\n", content)
    content = content.strip()

    content = re.sub(r"\x00(\d+)\x00", lambda m: code_blocks[int(m.group(1))], content)
    return content


def number_exercises(tex, stem):
    """Restore the book's cumulative-within-chapter exercise numbering
    (Exercise N.M, the Mth exercise of chapter N -- root.tex:
    \\newtheorem{exercise}{Exercise}[chapter], reset only at each
    \\chapter, not at each \\begin{exercises} block) which the previous
    plain \\begin{enumerate} conversion lost -- pandoc/CommonMark ordered
    lists only support literal integers, and (more visibly) restart
    from 1 at every \\begin{exercises}, of which a chapter can have
    several. Instead of a list, render each exercise as its own
    paragraph with a bold run-in number -- exactly how root.tex's
    \\labelenumi (\\sffamily\\bfseries \\theenumi, no trailing period)
    renders it in the real book.

    Chapter 6 also has one \\begin{exercise}...\\end{exercise} (singular)
    -- the bare \\newtheorem{exercise}{Exercise}[chapter] environment
    itself, used directly for a single exercise embedded mid-narrative
    rather than via the \\begin{exercises}/\\begin{exerciseone} list
    wrapper. It shares the same "exercise" counter (confirmed against
    the rebuilt PDF: this one prints as "Exercise 6.55", correctly
    cumulative with the surrounding \\begin{exercises} blocks), but
    root.tex's \\newtheorem default renders it as a run-in "Exercise
    N.M" with no "Exercises" heading -- unlike the plural wrapper, which
    prints "Exercises" once for the whole list and labels each item with
    just its bare number.
    """
    if not stem.isdigit():
        return tex
    chapter_num = int(stem)
    counter = [0]

    def replace(m):
        kind = m.group(1)
        items = _split_top_level_items(m.group(2))
        parts = []
        for label, content in items:
            content = content.strip()
            if label is not None:
                label = label.strip()
                parts.append(f"\\textbf{{{label}}} {content}" if label else content)
            else:
                counter[0] += 1
                num = f"{chapter_num}.{counter[0]}"
                prefix = f"Exercise {num}" if kind == "exercise" else num
                EXERCISE_MANIFEST[num] = {
                    "chapter": chapter_num,
                    "text": _exercise_text_for_manifest(content),
                }
                parts.append(
                    f"EXERCISEOPEN{num}EXERCISEMID\\textbf{{{prefix}}} {content}EXERCISECLOSE"
                )
        if kind == "exercise":
            return "\n\n".join(parts)
        return "\\textbf{Exercises}\n\n" + "\n\n".join(parts)

    return re.sub(
        r"\\begin\{(exercises|exerciseone|exercise)\}(.*?)\\end\{\1\}",
        replace,
        tex,
        flags=re.S,
    )


def preprocess(tex, stem):
    # Must run before anything else touches \index{...} -- see
    # mark_first_index_occurrences's docstring (it has to see each
    # chapter's \index{} calls in exactly the order/form
    # build_index_tree() does, scanning the same raw file from disk).
    tex = mark_first_index_occurrences(tex, stem)

    # A hypertarget just planted above can end up sitting directly between
    # a heading/caption and its \label{} (e.g. Chapter 3's \section{Syntax}
    # \index{syntax|(}\label{syntax} -- the \index{} there is now a
    # hypertarget). Pandoc only attaches \label{} to its enclosing heading
    # as a real {#id} when the label immediately follows the heading with
    # nothing at all in between -- confirmed directly: even an inert
    # \hypertarget{}{} in the gap is enough to break it, leaving the label
    # as an orphaned, unrenderable span instead (find_primary_heading_labels
    # still correctly decides to keep it a real \label further down, since
    # it already treats a hypertarget as a no-op decorator to see through
    # -- but that only decides which label pandoc *should* attach; pandoc
    # itself still needs the adjacency for real). So move any run of
    # hypertargets immediately before a \label to just after it instead --
    # harmless if the label wasn't a heading's primary label anyway, since
    # both end up as inert anchors in the same vicinity regardless of order.
    # Whitespace between the hypertarget and the label is optional, not
    # required -- Chapter 1's \section{Types}\index{type}\label{typesIntro}
    # has \index{type} (this book's first occurrence, so it's already a
    # \hypertarget by this point) glued directly onto \label with no space
    # or newline at all, which an earlier \s*\n\s* (newline required) never
    # matched, silently orphaning that label -- confirmed live on the real
    # site as literal "[[typesIntro]]"-style bracket text near "Types".
    tex = re.sub(
        r"((?:\\hypertarget\{[^{}]*\}\{\}\s*)+)(\\label\{[^{}]*\})",
        r"\2\n\1",
        tex,
    )

    # Must run before anything else touches \caption content -- a
    # \footnotemark left inside \caption{...} until later passes look at
    # it is just an unrecognised macro to them, same as it is to Pandoc.
    tex = merge_footnotemark_footnotetext(tex)

    # Must run before anything else touches \caption/\label -- see
    # hoist_labels_out_of_captions's docstring (Chapter 6's \label{horsePos}
    # sits mid-sentence inside its \caption{...} instead of right after it).
    tex = hoist_labels_out_of_captions(tex)
    tex = swap_label_before_caption(tex)

    # Must run before mark_non_image_captions -- see
    # convert_table_figures_to_table_env's docstring. Once a table's
    # \begin{figure} becomes \begin{table} here, mark_non_image_captions's
    # own \begin{figure} search no longer matches it.
    tex = convert_table_figures_to_table_env(tex)

    tex = mark_non_image_captions(tex)

    # Must run after mark_non_image_captions and before the
    # \begin{alltt} -> \begin{minted}{haskell} conversion below -- see
    # unwrap_bare_code_listing_figures's docstring.
    tex = unwrap_bare_code_listing_figures(tex)

    tex = convert_description_item_braces(tex)
    # Must run before wrap_bare_font_switches below: a >{\ttfamily} column
    # decorator's \ttfamily would otherwise be seen as a bare mid-text
    # font switch and "materialized" right there in the column spec
    # itself, corrupting it (see convert_ttfamily_table_columns's
    # docstring) instead of being recognized as a per-column decorator.
    tex = convert_ttfamily_table_columns(tex)

    # {\tt ...} -- see convert_braced_tt's docstring. Run before
    # wrap_bare_font_switches, for the same ordering reason as that
    # comment above: any \mi/\ttfamily-scoped shorthand inside a {\tt
    # ...} group should end up inside the resulting \texttt{...} too.
    tex = convert_braced_tt(tex)

    # Must run before the SYMBOL_MACROS/subscript-shorthand prose passes
    # below, so e.g. \tone inside \mi's scope ends up inside the
    # \texttt{...} wrapper wrap_bare_font_switches materializes for it.
    tex = wrap_bare_font_switches(tex)

    # \mbox{X} in ordinary prose/tables (48 occurrences) -- \mbox only
    # ever means "don't break this across lines" in print, nothing a
    # web page needs, but left alone it's a recurring source of content
    # silently vanishing: confirmed in isolation that \mbox specifically
    # (not \texttt) breaks Pandoc's \item[...] bracket-argument parser
    # for description terms (see convert_description_item_braces), and
    # Chapter 3's truth table has a whole cell -- \mbox{\texttt{||}} --
    # disappear the same way. clean_label_text/simplify_alltt_body/
    # convert_description_item_braces already strip \mbox in their own
    # narrower contexts; this covers everywhere else.
    tex = strip_balanced_macro(tex, "mbox", lambda arg: arg)

    # \hbox{X} (plain LaTeX's own "don't break this across lines"
    # primitive, root cause pandoc has no notion of -- same rationale
    # as \mbox above, its one real book use (Chapter 13's "...and
    # \hbox{\texttt{a -> [a]}}.") has its whole argument silently
    # dropped otherwise, confirmed via a rendered-HTML diff: it's
    # missing from the sentence on the real site right now, not a
    # Pandoc-version issue -- reproduces identically under 2.7.3 and
    # 3.11 alike).
    tex = strip_balanced_macro(tex, "hbox", lambda arg: arg)

    # \so / \st (defs0.tex: \so = \begin{ttdisplay}\parindent 1pc, itself
    # \begin{alltt}% with some catcode/spacing setup, \st = the matching
    # \end{ttdisplay}) are an older, shorter way to mark a code/verbatim
    # display, used for dozens of short type signatures and code
    # fragments inline in running text across Chapters 7, 11 and the
    # appendix -- entirely missed by the \begin{alltt} regex below (it
    # only matches that literal spelling), so all of this was rendering
    # as ordinary flowed prose with its line breaks collapsed, not code.
    # Converting to \begin{alltt}/\end{alltt} up front lets it join the
    # same pipeline as every other code listing in the book. {\hskip1pc}
    # (sometimes doubled) is just print-layout indentation at the start
    # of a line -- drop it before that regex runs too, or it leaks as
    # literal text inside the resulting code block.
    tex = re.sub(r"\\so\b", r"\\begin{alltt}", tex)
    tex = re.sub(r"\\st\b", r"\\end{alltt}", tex)
    tex = re.sub(r"\{\\hskip[0-9.]+[a-z]+\}", "", tex)

    # Bare (unbraced) \hskip<len> -- print-layout horizontal spacing with
    # no web equivalent, same as the braced form above, just used 64
    # times without braces around it too (e.g. Chapter 13's
    # \item{\bf Reuse}\hskip 1em The definition..., where an unhandled
    # \hskip 1em leaked as literal "1em" right after "Reuse").
    tex = re.sub(r"\\hskip\s*[0-9.]+[a-z]+", "", tex)

    # \looseness=N (real LaTeX register assignment, no braces -- a
    # paragraph-tightness hint for the printed book's own line
    # breaking, 4 uses across Chapters 4/16/17) -- pandoc's reader drops
    # \looseness itself as an unrecognized command but doesn't know the
    # "=N" is part of it, leaving that half as literal text (confirmed:
    # already live on the real site today, e.g. Chapter 4's "...e.g.
    # `"for: maxThree 6 4 1"`.=-1" -- not a Pandoc-version issue,
    # reproduces identically under 2.7.3 and 3.11).
    tex = re.sub(r"\\looseness=-?[0-9]+", "", tex)

    # \verb+X+ (plain LaTeX's verbatim-inline command, always +-delimited
    # in this book, 7 real uses across Chapters 3/6/7) -- Pandoc 3.11
    # (not 2.7.3, confirmed by a rendered-HTML diff, isolated to a
    # minimal fragment) loses track of the closing delimiter specifically
    # when \verb sits inside a table cell, leaking it as literal text
    # right after the content (e.g. Chapter 3's "backslash (`\`+)" --
    # confirmed the same happens with a "|" delimiter too, so it's not
    # "+" specific, and confirmed clean in ordinary prose, so it's not
    # \verb itself, only \verb-inside-a-table). None of this book's
    # \verb content needs anything \texttt{} plus the existing
    # underscore-escaping below (escape_bare_underscores_in_texttt)
    # doesn't already handle just as well, so convert every use rather
    # than special-casing the table ones -- except a literal backslash
    # has to become \textbackslash{} first (matching how \bs already
    # renders one elsewhere, see strip_balanced_macro(tex, "bs", ...)
    # below): unlike \verb, where every character is genuinely literal,
    # a bare "\" right before \texttt{...}'s closing "}" parses in real
    # LaTeX as an *escaped* brace, not "backslash then close" -- Chapter
    # 3's \verb+\+ (a literal backslash) becoming \texttt{\} this way
    # first regressed the whole rest of that table cell and the row's
    # own anchor, caught by a full-corpus id-diff before it shipped.
    tex = re.sub(
        r"\\verb\+([^+]*)\+",
        lambda m: r"\texttt{%s}" % m.group(1).replace("\\", r"\textbackslash{}"),
        tex,
    )

    tex = strip_newcommand_defs(tex)
    tex = escape_bare_underscores_in_texttt(tex)

    # Code listings: \begin{alltt}...\end{alltt} -> \begin{minted}{haskell}...\end{minted}.
    # Two reasons this beats \verbatim: (1) pandoc's alltt reader chokes on
    # literal underscores, and a literal environment sidesteps that; (2) a
    # bare \verbatim produces an *indented* CodeBlock with no language, and
    # when one of those sits inside a list item pandoc indents its
    # continuation prose by the same 4 spaces as the code -- our own
    # indent-based fence detection couldn't tell them apart (see the
    # Chapter 19 "(Note that equation ...)" false-positive leak warning).
    # \minted{haskell} carries an explicit language class, so pandoc always
    # emits a real ``` fence for it, list-nesting or not.
    # Whether a listing sits inside a \beware box matters to
    # simplify_alltt_body (see its in_beware docstring note) -- computed
    # here, on tex as it stands right before \beware itself gets
    # processed much further down, since \beware's own \parbox{\textwidth}
    # argument is exactly what breaks alltt's normal per-line spacing in
    # the first place.
    beware_spans = []
    pos = 0
    beware_re = re.compile(r"\\beware\{")
    while True:
        bm = beware_re.search(tex, pos)
        if not bm:
            break
        j1 = _find_matching_brace(tex, bm.end() - 1)
        k = j1
        while k < len(tex) and tex[k].isspace():
            k += 1
        if k < len(tex) and tex[k] == "{":
            j2 = _find_matching_brace(tex, k)
            beware_spans.append((bm.start(), j2))
            pos = j2
        else:
            pos = j1

    def _in_beware(start):
        return any(a <= start < b for a, b in beware_spans)

    # Chapter 16's "A two-list queue" figure wraps its centered image
    # between two genuinely empty \begin{alltt}\end{alltt} blocks (the
    # book's only use of this) -- vestigial, likely a print-only
    # vertical-spacing hack. Left as-is, each becomes a real but
    # entirely empty code block on the web (a pointless blank grey box)
    # and, worse, is itself enough non-image content inside the figure
    # to trip Pandoc 3.x's "bare image only" raw-HTML fallback (see
    # strip_figure_placement_args and friends). Drop before the real
    # \begin{alltt} -> \begin{minted} conversion below ever sees it.
    tex = re.sub(r"\\begin\{alltt\}\s*\\end\{alltt\}", "", tex)

    def _convert_alltt(m):
        body, code_labels = simplify_alltt_body(m.group(1), in_beware=_in_beware(m.start()))
        anchors = "".join(r"\hypertarget{%s}{}" % lbl for lbl in code_labels)
        return anchors + r"\begin{minted}{haskell}" + body + r"\end{minted}"
    tex = re.sub(r"\\begin\{alltt\}(.*?)\\end\{alltt\}", _convert_alltt, tex, flags=re.DOTALL)

    # \[\begin{tabular}...\end{tabular}\] (Chapter 21's only use: an
    # exercise question aligning three lines with a table purely for
    # print layout, wrapped in \[...\] math delimiters despite not
    # being math at all -- LaTeX doesn't require particular delimiters
    # around a tabular used this way, so \[...\] was presumably just a
    # convenient way to get a blank line before/after in the original
    # source). Pandoc's math-mode reader doesn't understand \begin{
    # tabular} and just treats the whole thing, table syntax and all,
    # as literal math source text -- confirmed live on the real site as
    # garbled text ("tabularll associative: & ..."). Strip just the
    # \[/\] delimiters and leave the tabular bare; confirmed by fragment
    # test that pandoc's ordinary (non-math) table reader then handles
    # it correctly, producing a real Markdown table.
    tex = re.sub(
        r"\\\[\s*(\\begin\{tabular\}.*?\\end\{tabular\})\s*\\\]",
        r"\1",
        tex,
        flags=re.DOTALL,
    )

    # Flatten leftover $...$/\(...\)/\[...\] math in prose -- but skip over
    # \minted{haskell} blocks: Haskell's `$` (function application) operator
    # is bare code content there, not a math delimiter, and running the
    # same dollar-scanning logic over it would misparse two unrelated `$`
    # operators as one (nonexistent) math span. Split on the code blocks
    # and only flatten the prose gaps between them, rather than one
    # regex trying to express both "skip this" and "transform that".
    minted_re = re.compile(r"\\begin\{minted\}\{haskell\}.*?\\end\{minted\}", re.DOTALL)
    pieces = []
    pos = 0
    for m in minted_re.finditer(tex):
        pieces.append(flatten_prose_math(tex[pos:m.start()]))
        pieces.append(m.group(0))
        pos = m.end()
    pieces.append(flatten_prose_math(tex[pos:]))
    tex = "".join(pieces)

    # Chapter 20's local \up{X}, root.tex's near-identical \uppp{X}
    # (Chapter 12), and miradefs.tex's \pow{X} (Chapter 20) -- all three
    # mean "superscript X" (e.g. n\up{2}), used inline in prose, not just
    # inside code listings.
    tex = strip_balanced_macro(tex, "up", lambda arg: "^" + arg)
    tex = strip_balanced_macro(tex, "uppp", lambda arg: "^" + arg)
    tex = strip_balanced_macro(tex, "pow", lambda arg: "^" + arg)

    # defs0.tex's \bs{X} (\ttfamily \symbol{92}X) is a literal backslash
    # followed by X, used in prose (usually inside \texttt{...}) to write
    # Haskell lambdas like \n -> ...; Pandoc silently drops the whole
    # argument since \bs is unknown. simplify_alltt_body already handles
    # \bs inside code listings -- this covers the prose usage. Emit
    # \textbackslash{} (a real Pandoc-supported command) rather than a
    # bare "\" + arg, since a bare "\n" would itself be parsed as an
    # unknown control word and dropped the same way.
    tex = strip_balanced_macro(tex, "bs", lambda arg: r"\textbackslash{}" + arg)

    # miradefs.tex's \superscr{a}{b}/\subscr{a}{b}/\smsubscr{a}{b} (e.g.
    # \superscr{2.1}{444}, meaning "2.1 x 10^444") used inline in prose
    # (almost always inside \texttt{...}, e.g. Chapter 3's "the
    # expressions \texttt{\ei} or guards \texttt{\gi}") -- same
    # silent-drop issue as \bs above. clean_label_text and
    # simplify_alltt_body already handle these for headings/index text
    # and code listings respectively; subscripts render there as "v1"
    # rather than "v_1" (a monospace/code context has no way to show a
    # real typeset subscript, and the underscore reads as if it were
    # part of the identifier), so match that here too rather than
    # falling back to an escaped-underscore prose convention nothing
    # else in the book actually uses. Superscripts keep "^"
    # (\superscr{n}{2} -> "n^2"): dropping it would change the meaning.
    tex = strip_two_arg_macro(tex, "superscr", lambda a, b: f"{a}^{b}")
    tex = strip_two_arg_macro(tex, "subscr", lambda a, b: f"{a}{b}")
    tex = strip_two_arg_macro(tex, "smsubscr", lambda a, b: f"{a}{b}")

    # miradefs.tex's other ~35 pre-filled \subscr/\superscr shorthands
    # (\vone, \gtwo, \pone, ...) -- simplify_alltt_body already expands
    # these inside code listings, but they're also used bare in ordinary
    # prose (\texttt{\pone,\ptwo,...}), where the same silent-drop issue
    # applies. Same "v1" not "v_1" convention as above.
    for _name, _repl in SUBSCRIPT_SHORTHANDS.items():
        tex = re.sub(r"\\" + _name + r"(?![a-zA-Z])", _repl.replace("_", ""), tex)

    # \blackbox (defs0.tex: \hfill\rule{8pt}{8pt}, an end-of-proof QED
    # mark) and \startpr (\subparagraph{Proof}, a "Proof" lead-in) --
    # neither takes an argument, and both are silently dropped by Pandoc
    # otherwise (unknown bare commands). \inso/\inst (defs0.tex) are a
    # font-switch pair wrapping a single number in Chapter 3 ("written as
    # \inso\mbox{}1.16e+143\inst"); neither has a visible symbol of its
    # own, so just drop both.
    tex = re.sub(r"\\blackbox(?![a-zA-Z])", "⬛", tex)
    tex = re.sub(r"\\startpr(?![a-zA-Z])", "\n\n" + r"\textbf{Proof}" + "\n\n", tex)
    tex = re.sub(r"\\inso(?![a-zA-Z])", "", tex)
    tex = re.sub(r"\\inst(?![a-zA-Z])", "", tex)

    # A bare \rule{...}{...} in ordinary prose (Chapter 9's own
    # description of \blackbox: "We use the box, \rule{8pt}{8pt}\ , to
    # signify the end of a proof.") -- see _rule_to_symbol's docstring
    # for why this can't be left as real LaTeX for pandoc.
    tex = strip_two_arg_macro(tex, "rule", _rule_to_symbol)

    # Must run before the generic strip below, which would otherwise
    # leave a mid-sentence \index{}/\minx{} on its own line as a blank
    # line (a spurious paragraph break) once its own text is gone.
    tex = collapse_standalone_index_lines(tex)

    # Must also run before the generic strip -- see its own docstring.
    tex = strip_index_trailing_percent(tex)

    # Index entries carry no reader-visible content -> drop entirely.
    tex = strip_balanced_macro(tex, "index", lambda arg: "")
    tex = strip_balanced_macro(tex, "minx", lambda arg: "")

    # \gitem{Term} (glossary.tex: \newcommand{\gitem}[1]{\medskip\noindent
    # {\bf #1\ \ \ }} -- a *local* macro defined in glossary.tex itself,
    # not one of the shared root.tex/defs0.tex/miradefs.tex files, so it
    # was never in this pipeline's macro list at all) starts each
    # glossary entry with its bolded term. strip_newcommand_defs() above
    # already drops the \newcommand{...} definition itself so it doesn't
    # leak, but left unhandled, \gitem{Term} is just an unrecognized
    # command with an argument to Pandoc -- the same "silently swallows
    # its argument" failure as \beware and friends, so the term
    # ("Abstract type", "Algebraic type", ...) vanished from the start
    # of every single glossary definition, leaving only the definition
    # text with no visible heading at all.
    tex = strip_balanced_macro(tex, "gitem", lambda arg: "\n\n" + r"\textbf{%s}" % arg + "  ")

    # \begin{multicols}{2}...\end{multicols} (glossary.tex: 2-column
    # print layout for the whole glossary) -- Pandoc doesn't understand
    # the multicol package's environment, and its own {2} column-count
    # argument leaked as literal text right after the glossary's intro
    # paragraph. A web page reflows to its own width regardless, so
    # column count is meaningless here; keep the content, drop the
    # wrapper (and the bare \raggedright/{...} grouping around it, a
    # paragraph-alignment declaration with the same "meaningless for the
    # web" status as the font declarations already dropped elsewhere).
    tex = re.sub(r"\\begin\{multicols\}\{[0-9]+\}", "", tex)
    tex = re.sub(r"\\end\{multicols\}", "", tex)
    tex = re.sub(r"\\raggedright(?![a-zA-Z])", "", tex)

    # \markright{X}/\markboth{X}{Y} (print-only running-header text, no
    # web equivalent) commonly sit directly between \section{...} and its
    # \label{...}. Pandoc's own heading/label attachment needs \label to
    # immediately follow the heading -- left in place, these silently
    # break that, leaving the heading with no id and the label orphaned
    # as a stray inline span in the body instead. Drop both here, before
    # pandoc ever sees the text (find_primary_heading_labels/
    # build_label_map already treat them as no-op decorators for our own
    # link-text bookkeeping, but that doesn't help pandoc's parse).
    tex = strip_balanced_macro(tex, "markright", lambda arg: "")
    tex = strip_two_arg_macro(tex, "markboth", lambda a, b: "")

    # \addcontentsline{toc}{chapter}{Title} (0.tex's Preface: another
    # print-only macro, here for the LaTeX-generated table of contents --
    # meaningless on the web, where mdBook's own SUMMARY.md-driven sidebar
    # is the real table of contents) -- same "breaks heading/label
    # adjacency if left in place" issue as \markright/\markboth above.
    tex = strip_three_arg_macro(tex, "addcontentsline", lambda a, b, c: "")

    # Cross references. A label right after a \chapter/\section/... is left
    # as a real \label{X} -- pandoc auto-attaches those to the heading as
    # an explicit id ("## Title {#X}") -- everything else (figures,
    # equations, mid-paragraph anchors) becomes \hypertarget{X}{}, which
    # pandoc turns into an explicit (if inert) anchor div wherever it
    # sits. Protect the "keep as \label" case with a placeholder first:
    # strip_balanced_macro's search loop would otherwise immediately
    # re-match a \label{X} we'd just re-inserted and spin forever.
    #
    # A few headings carry two or three \label{}s -- adjacent, on separate
    # lines, or split across \index{} entries, e.g. Chapter 1's
    # \section{Tests, properties and proofs}\label{proof}\label{pictureProps}
    # -- LABEL_MAP classifies all of them as "heading" kind (right link
    # text either way), but pandoc's LaTeX reader can only attach *one*
    # \label to a heading as its real {#id}; every one after the first
    # doesn't get silently dropped, it's orphaned into a stray inline span
    # pandoc has nowhere left to attach it ([\[pictureProps\]]{#pictureProps
    # ...}). find_primary_heading_labels() says which one that first one
    # is, so only that one gets to stay a real \label; the rest are forced
    # through the \hypertarget path below regardless of LABEL_MAP's kind.
    #
    # find_primary_heading_labels() treats a \caption{...}'s first following
    # label exactly the same way as a heading's (see its own docstring) --
    # so a figure's own label is just as much a "primary" label as a
    # heading's, and needs the same real-\label treatment: left as
    # \hypertarget, Pandoc 3.x can only degrade a \begin{figure} to plain
    # ![]() Markdown when its content is a bare image with *nothing* else
    # accompanying it, and a bare \hypertarget{X}{} sitting in the figure is
    # enough on its own to force the raw-HTML fallback instead (see
    # Admin/PANDOC-VERSION-DRIFT-REPORT.md). Keeping the label lets Pandoc
    # attach it as the image's own {#X} attribute instead, the same way it
    # attaches a heading's id.
    primary_heading_labels = find_primary_heading_labels(tex)

    def _label_replacement(arg):
        info = LABEL_MAP.get(arg)
        if info and info["kind"] in ("heading", "figure") and arg in primary_heading_labels:
            return BRACE_PLACEHOLDER_OPEN + "keeplabel" + BRACE_PLACEHOLDER_OPEN + arg + BRACE_PLACEHOLDER_CLOSE
        return r"\hypertarget{%s}{}" % arg
    tex = strip_balanced_macro(tex, "label", _label_replacement)
    tex = re.sub(
        BRACE_PLACEHOLDER_OPEN + "keeplabel" + BRACE_PLACEHOLDER_OPEN + r"([^" + BRACE_PLACEHOLDER_CLOSE + r"]*)" + BRACE_PLACEHOLDER_CLOSE,
        lambda m: r"\label{%s}" % m.group(1),
        tex,
    )

    # \ref{X} -> a plain-ASCII sentinel resolved after pandoc runs, once we
    # know both this chapter's own output filename and (for labels defined
    # in another chapter) the target's. A bracketed placeholder here would
    # risk pandoc's markdown writer treating it as broken link syntax and
    # escaping it; page numbers are meaningless on a website, so \pageref
    # and the "on page N" phrasing around it just get dropped.
    tex = re.sub(r",?\s*on\s+page\s*\\pageref\{[^{}]*\}", "", tex)
    tex = re.sub(r",?\s*page\s*\\pageref\{[^{}]*\}", "", tex)
    tex = strip_balanced_macro(tex, "pageref", lambda arg: "")
    tex = strip_balanced_macro(tex, "ref", lambda arg: f"XREFOPEN{arg}XREFCLOSE")

    # "Chapter \ref{X}"/"Section \ref{X}"/"Figure \ref{X}" (and plurals,
    # e.g. "Figures \ref{a} and \ref{b}"; "Table \ref{X}" too, though the
    # book has none currently) render in LaTeX as "Chapter 5"/"Figure
    # 5.2" -- a word followed by a number. On the website \ref resolves
    # to the target heading/caption's actual title text instead of a
    # number (numbering doesn't carry over the same way to the web), so
    # the same phrasing would read as "Figure A generator and a
    # transformer.". Drop the leading word -- the linked title alone
    # reads naturally and the link itself shows it's a cross-reference.
    tex = re.sub(r"\b(?:Chapters?|Sections?|Figures?|Tables?)[\s~]*(?=XREFOPEN)", "", tex)

    # \cite{a,b}/\citeyear{x}/\citeN{x}/\shortcite{a,b} (chicago.sty) -> a
    # sentinel resolved once the bibliography page exists to link against
    # (build_bibliography_page(), called from __main__ after every
    # chapter's been converted). Left unhandled, these are unknown macros
    # to Pandoc, which silently swallows both the macro and its braced
    # argument -- not just dropping the citation's formatting but the
    # citation itself, with no trace in the output. \shortcite renders
    # the same as \cite here since format_citation_authors() already
    # always uses chicago.sty's short ("Surname") author form; \citeN is
    # its own sentinel since it's textual ("Author (Year)") rather than
    # parenthetical.
    tex = strip_balanced_macro(tex, "citeyear", lambda arg: f"XCITEYEAROPEN{arg}XCITECLOSE")
    tex = strip_balanced_macro(tex, "citeN", lambda arg: f"XCITENOPEN{arg}XCITECLOSE")
    tex = strip_balanced_macro(tex, "shortcite", lambda arg: f"XCITEOPEN{arg}XCITECLOSE")
    tex = strip_balanced_macro(tex, "cite", lambda arg: f"XCITEOPEN{arg}XCITECLOSE")

    # \codelink{url}{text} (see miradefs.tex) -> a sentinel wrapping the
    # link text, so Pandoc still applies its normal formatting to that
    # text (e.g. \texttt{Palin.hs} -> `Palin.hs`) -- only the surrounding
    # markers are resolved afterwards, in postprocess(), into a raw HTML
    # anchor that opens in a new tab.
    tex = strip_two_arg_macro(tex, "codelink", lambda url, txt: f"CODELINKOPEN{url}CODELINKMID{txt}CODELINKCLOSE")

    # \begin{webvideos}\webvideo{id}{title}...\end{webvideos} (Book/webdefs.tex)
    # -- a chapter's list of related videos from the YouTube lecture course.
    # In print this becomes a plain bulleted list of hyperlinks (webdefs.tex's
    # own definition), which Pandoc could in principle reproduce -- but the
    # web edition should show embedded players, not a list of links, and
    # there's no Markdown/CommonMark source construct for an embedded
    # <iframe>. So, same idiom as \codelink just above: swap the whole block
    # for plain-text sentinels before Pandoc ever sees it (avoiding both
    # \begin{itemize} and \item, neither of which the web edition wants),
    # and build the real embeds afterwards, in postprocess().
    tex = re.sub(r"\\begin\{webvideos\}", "WEBVIDEOSOPEN", tex)
    tex = re.sub(r"\\end\{webvideos\}", "WEBVIDEOSCLOSE", tex)
    tex = strip_two_arg_macro(tex, "webvideo", lambda vid, title: f"WEBVIDEOOPEN{vid}WEBVIDEOMID{title}WEBVIDEOCLOSE")

    # Book-specific glyphs/commands with no args.
    tex = tex.replace(r"\step", "~>")
    tex = tex.replace(r"\chapstart", "")
    tex = tex.replace(r"\ddag", "\u2021")  # double dagger

    # \parbox{width}{text} or \parbox\textwidth{text} (bare-macro width,
    # no braces -- valid LaTeX, but pandoc's reader doesn't handle it) is
    # a fixed-width box; for plain text we only want its content. Strip
    # "\parbox" plus its width arg (braced or a bare \command); the
    # remaining bare {text} group is just local scoping to pandoc, which
    # renders its content directly with no wrapper left behind.
    tex = re.sub(r"\\parbox(?:\\[a-zA-Z]+|\{[^{}]*\})(?=\{)", "", tex)
    tex = re.sub(r"\\leftskip\s*-?[0-9.]+[a-z]+\s*", "", tex)
    tex = re.sub(r"\\par(?![a-zA-Z])", "", tex)

    # Environments defined in root.tex that pandoc doesn't know about.
    tex = re.sub(r"\\begin\{titemize\}", r"\\begin{itemize}", tex)
    tex = re.sub(r"\\end\{titemize\}", r"\\end{itemize}", tex)
    tex = re.sub(r"\\begin\{summary\}", r"\\section*{Summary}", tex)
    tex = re.sub(r"\\end\{summary\}", r"", tex)
    tex = number_exercises(tex, stem)

    # \begin{wrapfigure}[lines]{placement}{width} ... \end{wrapfigure}: the
    # real wrapfig package (root.tex \usepackage{wrapfig}), for a figure
    # with body text wrapped around it -- pandoc's LaTeX reader has no
    # built-in notion of it, and without stripping this first, its
    # [8]{r}{5cm}-style arguments leak into the page as literal text (e.g.
    # "r5cm") right before the image. No plain-Markdown equivalent of
    # text-wrap-around-a-figure anyway, so just drop the wrapper and keep
    # the \includegraphics inside as an ordinary image.
    tex = re.sub(r"\\begin\{wrapfigure\}(?:\[[^\]]*\])?\{[^{}]*\}\{[^{}]*\}", "", tex)
    tex = re.sub(r"\\end\{wrapfigure\}", "", tex)

    # \begin{example}...\end{example} (root.tex: \newtheorem{example}
    # {Example}) groups a run of \subexample*{N.}/\subsubexample*{N. Title}
    # sub-items -- always several per block, always starred, always
    # renumbered from 1 inside each block (verified across every use in
    # chapters 4/5/7/8/9/17/20). \subexample's \@startsection afterskip is
    # negative (-1em) -- LaTeX's convention for a *run-in* heading, so the
    # title flows into the same paragraph as the text after it;
    # \subsubexample's is positive (6pt), i.e. a normal standalone
    # paragraph heading. Pandoc has no notion of any of these three
    # commands, and -- unlike \begin{wrapfigure}'s arguments -- silently
    # drops each one's argument entirely rather than leaking it as text,
    # so every sub-example's title/number vanishes outright without this.
    #
    # \newtheorem{example}{Example} has no [chapter] qualifier, so in the
    # real book \begin{example}'s own number counts up across the whole
    # book; reproducing that exactly would need a script-run-order-
    # dependent global counter, fragile for converting a single chapter
    # in isolation (as this script is routinely used for while testing).
    # Numbered per chapter instead: still distinguishes one worked-example
    # block from the next, without depending on what else got converted
    # in this run.
    example_counter = [0]

    def _next_example_label(_m):
        example_counter[0] += 1
        return "\n\n" + r"\textbf{Example %d.}" % example_counter[0] + "\n\n"
    tex = re.sub(r"\\begin\{example\}", _next_example_label, tex)
    tex = re.sub(r"\\end\{example\}", "", tex)
    tex = strip_balanced_macro(tex, "subexample*", lambda arg: r"\textbf{%s} " % arg)
    tex = strip_balanced_macro(tex, "subsubexample*", lambda arg: "\n\n" + r"\textbf{%s}" % arg + "\n\n")

    # \begin{figure}[t]/[b]/etc. -- see strip_figure_placement_args's
    # docstring. Run before unwrap_center_around_image and
    # unwrap_bare_beware_figures so neither has to think about the
    # bracket.
    tex = strip_figure_placement_args(tex)

    # \begin{center}\includegraphics{...}\end{center} -- see
    # unwrap_center_around_image's docstring. Independent of, and just as
    # necessary as, the placement-argument strip just above: in practice
    # every placement-argument figure in this book is also center-wrapped.
    tex = unwrap_center_around_image(tex)

    # N side-by-side images sharing one caption -- see
    # split_multi_image_figures's docstring. Must run after
    # unwrap_center_around_image just above, which is what clears these
    # three figures' wrapping \begin{center}.
    tex = split_multi_image_figures(tex)

    # \begin{figure}[...]\beware{...}{...}\end{figure} -- a \begin{figure}
    # wrapper added by hand around 37 of the book's \beware call sites
    # purely for the printed book's float placement. Left in place, it
    # makes Pandoc 3.x (not the 2.7.3 this pipeline is pinned to, but
    # worth guarding against regardless -- see
    # Admin/PANDOC-VERSION-DRIFT-REPORT.md) emit the \beware box, Haskell
    # code and all, as raw syntax-highlighted HTML instead of a plain
    # blockquote with a ```haskell``` fenced block. Unwrap it before the
    # \beware substitution below ever sees it.
    tex = unwrap_bare_beware_figures(tex)

    # A trailing \hypertarget{X}{} (usually a first-occurrence \index{}
    # entry) left inside a figure -- see hoist_hypertargets_out_of_figures's
    # docstring. Must run after unwrap_bare_beware_figures just above:
    # until that runs, a \beware-wrapping \begin{figure} can span a whole
    # prose-and-code aside with several *unrelated*, correctly-placed
    # mid-content hypertargets of its own (index entries inside the
    # aside's own text) -- scanning for "\begin{figure}...\end{figure}"
    # before that wrapper's gone would sweep all of those out to the end
    # too, corrupting their real positions. By this point every remaining
    # \begin{figure} is a genuine image figure, where a hypertarget inside
    # really is just a trailing decoration safe to relocate.
    tex = hoist_hypertargets_out_of_figures(tex)

    # \beware{title}{content} (miradefs.tex: a colorbox-and-parbox
    # callout/warning box) -- used 78+ times across nearly every chapter
    # for important asides, e.g. \beware{Negative literals}{Negative
    # literals cause problems...}. Unlike every other unknown macro found
    # in this book so far, Pandoc doesn't even drop just the box styling
    # here -- the *entire* title and content vanish outright, since the
    # colorbox/parbox nesting inside the real definition confuses its
    # reader enough that it gives up on the whole unrecognized command.
    # This was the single biggest source of missing content found in this
    # conversion. No native callout/admonition block in plain CommonMark,
    # so a blockquote with a bold title is the most portable rendering
    # that still reads as "pay extra attention to this."
    tex = strip_two_arg_macro(
        tex, "beware",
        lambda title, content: "\n\n" + r"\begin{quote}\textbf{%s}" % title + "\n\n" + content + r"\end{quote}" + "\n\n",
    )

    # \begin{mytable}/\begin{mytablethree} (defs0.tex: thin aliases for
    # \begin{tabular}{<colspec>}) -- real \usepackage{array} column specs
    # Pandoc's LaTeX reader understands fine on their own, just not under
    # these two book-specific names. Swap in the real environment name
    # plus the same column spec the macro definitions use.
    tex = re.sub(r"\\begin\{mytable\}", r"\\begin{tabular}{p{1.3in}p{3in}}", tex)
    tex = re.sub(r"\\end\{mytable\}", r"\\end{tabular}", tex)
    tex = re.sub(r"\\begin\{mytablethree\}", r"\\begin{tabular}{p{0.7in}p{1.5in}p{2in}}", tex)
    tex = re.sub(r"\\end\{mytablethree\}", r"\\end{tabular}", tex)

    # A hypertarget planted earlier (mark_first_index_occurrences) can
    # end up as the leading content of a table cell -- see
    # move_hypertargets_off_table_row_starts's docstring. Must run after
    # the \begin{mytable}/\begin{mytablethree} conversion just above,
    # since it scans for the real \begin{tabular} environment name.
    tex = move_hypertargets_off_table_row_starts(tex)

    # \multicolumn{span}{align}{content} (Chapter 2's GHCi-commands table
    # header, "Command (abbrev.)" spanning the first two columns): Pandoc's
    # LaTeX table reader doesn't understand it, and -- the same "unknown
    # macro swallows its argument" failure seen throughout this pipeline --
    # the header text vanished outright, rendering as a blank row. Column
    # span and alignment have no clean equivalent in a Pandoc/CommonMark
    # table anyway, so just keep the content.
    tex = strip_three_arg_macro(tex, "multicolumn", lambda span, align, content: content)

    # \begin{definition}...\end{definition} (root.tex:
    # \newtheorem{definition}{definition}[chapter]) -- only 4 uses (4.tex,
    # 9.tex, 11.tex x2), and unlike \beware the content survives even
    # unrecognized, just missing its "Definition N" heading and box
    # styling. [chapter] resets the counter each chapter in the real
    # book, which conveniently matches the per-chapter counter already
    # used for \begin{example} above, for the same
    # script-run-order-independence reason.
    definition_counter = [0]

    def _next_definition_label(_m):
        definition_counter[0] += 1
        return "\n\n" + r"\textbf{Definition %d.}" % definition_counter[0] + "\n\n"
    tex = re.sub(r"\\begin\{definition\}", _next_definition_label, tex)
    tex = re.sub(r"\\end\{definition\}", "", tex)

    # Now safe to swap in real brace characters -- every pass above that
    # depends on brace-depth counting has already run.
    tex = tex.replace(BRACE_PLACEHOLDER_OPEN, "{").replace(BRACE_PLACEHOLDER_CLOSE, "}")

    return tex


WRAPPER = r"""\documentclass{book}
\usepackage{latexsym}
\usepackage{graphicx}
\begin{document}
%s
\end{document}
"""


def convert_chapter(src_path: Path, out_dir: Path):
    raw = src_path.read_text()
    cleaned = preprocess(raw, src_path.stem)
    wrapped = WRAPPER % cleaned

    tmp_tex = out_dir / (src_path.stem + "_wrapped.tex")
    tmp_tex.write_text(wrapped)

    out_md = out_dir / (src_path.stem + ".md")
    result = subprocess.run(
        [
            PANDOC_BIN,
            "-f", "latex",
            # -simple_tables-multiline_tables-grid_tables forces pipe_tables
            # (left enabled) for every table: pandoc's own dash-delimited
            # "simple table" format (its default choice whenever a table
            # fits) isn't GFM/CommonMark pipe-table syntax, and mdBook's
            # renderer (pulldown-cmark) doesn't understand it at all --
            # every such table rendered as one run-on paragraph with <br>
            # line breaks instead of an actual <table>.
            "-t", "markdown-raw_tex-simple_tables-multiline_tables-grid_tables",
            "--wrap=none",
            str(tmp_tex),
            "-o", str(out_md),
        ],
        cwd=BOOK_DIR,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        sys.exit(1)

    md = out_md.read_text()
    md = postprocess(md, current_file=out_md.name)
    out_md.write_text(md)
    warn_on_leaked_tex(src_path.name, md)
    return out_md


LEAK_PATTERN = re.compile(r"\\([a-zA-Z]+)")
# Legitimate Haskell uses backslash too: \x -> ... (lambda) and escape
# codes like \n, \t, \\ inside string literals. [a-zA-Z]+ greedily grabs
# any letters immediately following (e.g. "\nhippo" -> "nhippo"), so check
# just the first character against the single-char escape codes.
HASKELL_ESCAPE_FIRST_CHARS = set("ntrabfv0")
# Haskell's Show/Read for Char also spells out non-printable ASCII
# characters by their control-code mnemonic, e.g. "\EOT", "\DC3", "\FS"
# (a GHCi sample-output listing in Chapter 6 is full of these).
HASKELL_CONTROL_CODE_NAMES = {
    "NUL", "SOH", "STX", "ETX", "EOT", "ENQ", "ACK", "BEL", "BS", "HT",
    "LF", "VT", "FF", "CR", "SO", "SI", "DLE", "DC1", "DC2", "DC3", "DC4",
    "NAK", "SYN", "ETB", "CAN", "EM", "SUB", "ESC", "FS", "GS", "RS",
    "US", "SP", "DEL",
}


def warn_on_leaked_tex(chapter_name, md):
    """Fenced ```haskell blocks should be plain code; a stray backslash
    command in one means some alltt macro wasn't unwrapped by
    simplify_alltt_body, and will show up as broken syntax highlighting
    (and garbled text) instead of Haskell.
    """
    in_block = False
    for i, line in enumerate(md.split("\n"), start=1):
        if line.lstrip().startswith("```"):
            in_block = not in_block
            continue
        if not in_block:
            continue
        for m in LEAK_PATTERN.finditer(line):
            word = m.group(1)
            if word[0] in HASKELL_ESCAPE_FIRST_CHARS:
                continue
            # DC1..DC4 have a trailing digit LEAK_PATTERN's [a-zA-Z]+
            # won't capture, so "DC3" shows up here as just "DC".
            if word in HASKELL_CONTROL_CODE_NAMES or word == "DC":
                continue
            if "->" in line[m.end():]:
                continue  # \x -> ... lambda
            print(
                f"WARNING [{chapter_name}] possible leaked LaTeX in code block, line {i}: {line.strip()!r}",
                file=sys.stderr,
            )
            break


def _fix_duplicate_image_caption_footnote(md):
    r"""Pandoc 3.11 (not 2.7.3 -- confirmed by direct, minimal fragment
    test, isolated down to exactly this combination) emits a footnote
    nested inside an image's \caption{} *twice* whenever the whole
    \begin{figure} degrades to a plain ![]() Markdown image: once
    correctly, as the real in-text reference and its definition, and
    once more as an orphaned extra definition with identical text and
    no reference anywhere. Confirmed this is specific to that exact
    combination -- a footnote in a *table's* caption doesn't trigger
    it, and neither does one in a figure that *doesn't* degrade to
    plain markdown (two images forcing the raw-HTML fallback, say).
    Pure Pandoc 3.11 writer behavior, nothing this pipeline's own
    preprocessing does wrong -- the text handed to Pandoc already has
    exactly one \footnote{...} call (see
    merge_footnotemark_footnotetext, whose one use in the whole book,
    Chapter 13's Wikimedia image-attribution footnote, is this exact
    shape).

    Detect a footnote definition that's an exact duplicate of the one
    immediately before it (blank lines allowed in between) and that has
    no reference of its own anywhere in the body, drop it, and
    renumber every reference and definition after it down by one to
    close the numbering gap Pandoc's own duplicate left behind.
    """
    lines = md.split("\n")
    def_re = re.compile(r"^\[\^(\d+)\]: (.*)$")
    dup_num = None
    i = 0
    while i < len(lines) - 1:
        m1 = def_re.match(lines[i])
        if m1:
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            m2 = def_re.match(lines[j]) if j < len(lines) else None
            if m2 and m2.group(2) == m1.group(2):
                n2 = int(m2.group(1))
                if not re.search(r"\[\^%d\](?!:)" % n2, md):
                    dup_num = n2
                    del lines[i + 1:j + 1]
                    break
        i += 1
    if dup_num is None:
        return md
    md = "\n".join(lines)
    return re.sub(
        r"\[\^(\d+)\]",
        lambda m: f"[^{int(m.group(1)) - 1 if int(m.group(1)) > dup_num else int(m.group(1))}]",
        md,
    )


def postprocess(md: str, current_file: str) -> str:
    md = _fix_duplicate_image_caption_footnote(md)

    # Pandoc represents a hard line break (real LaTeX's own \\) as a
    # literal trailing "\" at the end of a line, which CommonMark's
    # hard-break rule only recognizes when *more* text follows on the
    # next line -- there's nothing to break *to* when it's the last
    # line of its own paragraph (a \\ right before the enclosing
    # environment/group closes, e.g. the Preface's sign-off,
    # "\emph{Simon Thompson}\\\n\emph{Canterbury, December
    # 2010}\\\n}" -- the second \\ has no following line), so
    # pulldown-cmark just renders it as a literal backslash character
    # instead, confirmed live on the real site (reported directly:
    # "December 2010\" in the rendered Preface). Drop a trailing "\"
    # immediately followed by a blank line or the end of the file.
    md = re.sub(r"\\(?=\n[ \t]*(?:\n|\Z))|\\\Z", "", md)

    # \minted{haskell} makes pandoc emit ``` {.haskell} (its own attribute
    # syntax) -- normalize to the plain ```haskell info-string that GitHub
    # /Docusaurus/mdBook/VitePress's highlighters all key off of. Handles
    # blocks indented under a list item ("-   ``` {.haskell}", e.g.
    # errors.md), or quoted inside a \beware blockquote
    # ("> ``` {.haskell}"), too -- confirmed via a rendered-HTML diff
    # that both were previously missed (plain leading-whitespace only):
    # left unconverted, `{.haskell}` becomes a literal, bogus CSS class
    # (`language-{.haskell}`) that no highlighter recognizes, silently
    # breaking syntax highlighting -- already live on the real site
    # today for 102 code blocks across 17 chapters, not a Pandoc-version
    # issue at all (reproduces identically under 2.7.3 and 3.11 alike).
    md = re.sub(
        r"^([ \t]*(?:>[ \t]*)*(?:[-*+][ \t]+|\d+[.)][ \t]+)?)``` \{\.haskell\}\s*$",
        r"\1```haskell",
        md,
        flags=re.MULTILINE,
    )

    # CAPTIONSENTINELOPEN/CLOSE (see mark_non_image_captions() in
    # preprocess()) mark a \caption{...} that had no \includegraphics for
    # Pandoc to attach it to as alt text -- by this point Pandoc has
    # already applied its own formatting to the caption text (texttt{} ->
    # backtick code, etc.), so it's just a matter of making it visible.
    # Not wrapped in a <figure> (there's no reliable way to locate the
    # preceding fenced code block's boundary here to wrap it too), but a
    # bare <figcaption> still picks up the same visible caption styling.
    md = re.sub(
        r"CAPTIONSENTINELOPEN\s*(.*?)\s*CAPTIONSENTINELCLOSE",
        r"<figcaption>\1</figcaption>",
        md,
        flags=re.DOTALL,
    )

    # \hypertarget{X}{} (see preprocess()) becomes an empty fenced Div when
    # it sits on its own (block-level), or an inline `[]{#X}` bracketed
    # span when it's inline before something like a code block -- neither
    # is plain CommonMark, and no site renderer would treat them as an
    # anchor. Swap both for a plain inline HTML anchor, universally
    # supported. The opening/closing ":::" lines can each carry a nesting
    # prefix: "> " for a \label{} planted as the very first thing inside
    # a \beware{title}{...} block (which becomes a blockquote -- Pandoc
    # prefixes every line of blockquote content with "> "), or a list
    # marker ("-   "/"2.  ") for one planted as \item\label{X} (naming
    # that list item) -- the opening line keeps the real marker, but
    # Pandoc indents the matching *continuation* line with plain spaces
    # of the same width instead of repeating it, so the two lines' own
    # prefixes aren't identical text the way a blockquote's are. A
    # \item[Term]\label{X} (\begin{description}, e.g. Chapter 6's
    # "Hoogle search") becomes a definition list instead -- "Term",
    # blank line, then ":   " marking the definition body -- so ":" is a
    # marker character here too, alongside "-"/"*"/"+"/a numeral.
    md = re.sub(
        r"^([ \t>]*(?:[-*+:][ \t]+|\d+[.)][ \t]+)?)"
        r"::: \{#([A-Za-z0-9_.\-]+)\}\n[ \t>]*:::[ \t]*$",
        r'\1<a id="\2"></a>',
        md,
        flags=re.MULTILINE,
    )
    md = re.sub(r"\[\]\{#([A-Za-z0-9_.\-]+)\}", r'<a id="\1"></a>', md)

    # \begin{center}...\end{center} (and any other LaTeX environment
    # with no Markdown meaning of its own -- e.g. \begin{minipage},
    # Chapter 2's narrow-column wrapper around an ASCII-art picture)
    # becomes a Pandoc fenced Div, "::: <name>" / (matching number of
    # colons, 3+, chosen by Pandoc to out-run any colon run already
    # inside the content) / ":::" -- also not plain CommonMark, so
    # mdBook's renderer (pulldown-cmark) left it as literal
    # "::: <name>"/":::" text sitting either side of the (correctly
    # rendered) content. Almost every use in the book is a bare
    # \includegraphics, which by this point has already become a
    # self-centering <figure> (see the "Images with no caption" pass
    # below/above -- .content figure has text-align:center in custom.css),
    # making the wrapper redundant; a non-image case (e.g. Chapter 21's a
    # centered table) can't be wrapped in a real <div> either, since
    # CommonMark treats a line starting with a block HTML tag as a raw
    # HTML block that swallows every line verbatim up to the next blank
    # line -- feeding a Markdown table through that would leave it as
    # literal pipe-and-dash text instead of rendering as a table (the
    # same hazard noted for <figure> above). So simply drop the fence
    # lines and keep the content exactly as Pandoc already rendered it,
    # rather than risk breaking non-image content to preserve centering.
    # Matches any environment name, not just "center": confirmed by a
    # rendered-HTML diff that Chapter 2's "::: minipage" (indented, not
    # quoted -- it sits inside an ordinary indented block, no blockquote
    # involved) was left unstripped by an earlier, "center"-only version
    # of this regex, and pulldown-cmark's definition-list extension then
    # misparsed the surrounding text into a garbled <dl>, the same
    # failure mode as the blockquote-quoted "::: center" case below. The
    # fence can also be quoted inside a \beware blockquote ("> :::
    # center", e.g. Chapter 11's "arrow is not associative" box, a bare
    # \begin{center}\includegraphics\end{center} with no \begin{figure}
    # around it -- outside the scope unwrap_center_around_image is
    # allowed to touch, see its own docstring). The content lines in
    # between keep whatever "> "/indentation prefix they already have --
    # only the fence lines themselves come out. These can nest too
    # (Chapter 2's ASCII-art picture is a \begin{minipage} -- itself
    # now its own fence -- inside a \begin{center}), so keep stripping
    # until a pass finds nothing left to strip, rather than the single
    # pass that left Chapter 2's inner "::: minipage" behind, caught by
    # a rendered-HTML diff.
    fence_re = re.compile(
        r"^([ \t>]*)(:{3,}) \S+\s*\n(.*?)\n[ \t>]*\2[ \t]*$",
        flags=re.MULTILINE | re.DOTALL,
    )
    while True:
        md, n = fence_re.subn(r"\3", md)
        if not n:
            break

    # \ref{X} -> XREFOPENxXREFCLOSE sentinel (see preprocess()) -> a real
    # link, now that we know both this file's own name and (from the
    # book-wide LABEL_MAP) which file X's anchor actually lives in.
    def _resolve_ref(m):
        name = m.group(1)
        info = LABEL_MAP.get(name)
        if not info:
            # Shouldn't happen (every \ref in the book resolves to some
            # \label), but fail visibly rather than silently mislink.
            return f"[{name}](#{name})"
        target = "" if info["file"] == current_file else info["file"]
        return f"[{info['text']}]({target}#{name})"
    md = re.sub(r"XREFOPEN([A-Za-z0-9_\-]+)XREFCLOSE", _resolve_ref, md)

    # \codelink{url}{text} -> CODELINKOPEN...CODELINKMID...CODELINKCLOSE
    # sentinel (see preprocess()) -> a raw HTML anchor that opens in a new
    # tab, now that Pandoc has already formatted the link text itself.
    md = re.sub(
        r"CODELINKOPEN(.*?)CODELINKMID(.*?)CODELINKCLOSE",
        r'<a href="\1" target="_blank" rel="noopener noreferrer">\2</a>',
        md,
        flags=re.DOTALL,
    )

    # \begin{webvideos}\webvideo{id}{title}...\end{webvideos} ->
    # WEBVIDEOSOPEN / WEBVIDEOOPEN...WEBVIDEOMID...WEBVIDEOCLOSE* /
    # WEBVIDEOSCLOSE sentinels (see preprocess()) -> a "Related videos
    # online" block of embedded YouTube players, one per video. No
    # Markdown/CommonMark equivalent of an embedded <iframe>, so this is
    # built directly as raw HTML, same as the click-to-zoom image wrapper
    # above. youtube-nocookie.com is YouTube's own privacy-enhanced embed
    # domain (no cookies/tracking until the viewer actually presses play).
    def _resolve_webvideos(m):
        videos = re.findall(
            r"WEBVIDEOOPEN(.*?)WEBVIDEOMID(.*?)WEBVIDEOCLOSE", m.group(1), re.DOTALL
        )
        if not videos:
            return ""
        players = "".join(
            '<div class="webvideo">'
            f'<iframe src="https://www.youtube-nocookie.com/embed/{vid}" '
            f'title="{html.escape(title)}" loading="lazy" allowfullscreen '
            'allow="accelerometer; autoplay; clipboard-write; encrypted-media; '
            'gyroscope; picture-in-picture; web-share" '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>'
            f'<p class="webvideo-caption">{html.escape(title)}</p></div>'
            for vid, title in videos
        )
        return (
            '\n\n<div class="webvideos">\n<p><strong>Related videos online</strong></p>\n'
            f'<div class="webvideo-grid">{players}</div>\n</div>\n\n'
        )
    md = re.sub(r"WEBVIDEOSOPEN(.*?)WEBVIDEOSCLOSE", _resolve_webvideos, md, flags=re.DOTALL)

    # EXERCISEOPEN<id>EXERCISEMID...EXERCISECLOSE (see number_exercises()) ->
    # a <div> wrapper carrying the exercise's id, plus an (initially empty)
    # mount point for the AI-feedback widget -- exercise-feedback.js fills
    # it in client-side. Unlike _resolve_webvideos above, Pandoc's own
    # rendering of the exercise's content is kept exactly as-is, just
    # wrapped; only the surrounding sentinel markers are consumed. Blank
    # lines around each tag are required so pulldown-cmark treats each as
    # its own raw-HTML block rather than swallowing the real content
    # between them as literal text.
    def _resolve_exercise_feedback(m):
        ex_id, inner = m.group(1), m.group(2)
        return (
            f'\n\n<div class="exercise" id="exercise-{ex_id}" data-exercise-id="{ex_id}">\n\n'
            f'{inner}\n\n'
            f'<div class="exercise-feedback" data-exercise-id="{ex_id}"></div>\n\n'
            '</div>\n\n'
        )
    md = re.sub(
        r"EXERCISEOPEN([\d.]+)EXERCISEMID(.*?)EXERCISECLOSE",
        _resolve_exercise_feedback,
        md,
        flags=re.DOTALL,
    )

    # \cite{a,b}/\citeyear{x} -> XCITE(YEAR)OPEN...XCITECLOSE sentinels
    # (see preprocess()) -> links into bibliography.md, one per key,
    # "(Surname Year; Surname2 Year2)" -- or just the year for \citeyear.
    def _resolve_cite(m, year_only):
        parts = []
        for key in m.group(1).split(","):
            key = key.strip()
            entry = BIB_ENTRIES.get(key)
            if not entry:
                parts.append(f"[{key}](bibliography.md#{key})")
                continue
            f = entry["fields"]
            year = clean_bib_text(f.get("year", "n.d."))
            if year_only:
                text = year
            else:
                who = f.get("author") or f.get("editor")
                author_text = format_citation_authors(who) if who else key
                text = f"{author_text} {year}"
            parts.append(f"[{text}](bibliography.md#{key})")
        return "(" + "; ".join(parts) + ")"
    md = re.sub(
        r"XCITEYEAROPEN([A-Za-z0-9_,\-]+)XCITECLOSE",
        lambda m: _resolve_cite(m, year_only=True), md,
    )
    md = re.sub(
        r"XCITEOPEN([A-Za-z0-9_,\-]+)XCITECLOSE",
        lambda m: _resolve_cite(m, year_only=False), md,
    )

    # \citeN{a,b} -> XCITENOPEN...XCITECLOSE sentinel (see preprocess())
    # -> "Surname (Year)", textual rather than parenthetical (chicago.sty
    # uses this form when the citation is the subject of a sentence, e.g.
    # "... for which Smith (1990) provides an introduction"), so -- unlike
    # \cite/\citeyear/\shortcite above -- there's no outer pair of parens
    # around the whole thing, just around each citation's own year.
    def _resolve_citeN(m):
        parts = []
        for key in m.group(1).split(","):
            key = key.strip()
            entry = BIB_ENTRIES.get(key)
            if not entry:
                parts.append(f"[{key}](bibliography.md#{key})")
                continue
            f = entry["fields"]
            year = clean_bib_text(f.get("year", "n.d."))
            who = f.get("author") or f.get("editor")
            author_text = format_citation_authors(who) if who else key
            text = f"{author_text} ({year})"
            parts.append(f"[{text}](bibliography.md#{key})")
        return "; ".join(parts)
    md = re.sub(
        r"XCITENOPEN([A-Za-z0-9_,\-]+)XCITECLOSE",
        _resolve_citeN, md,
    )

    # Pandoc's [text]{.underline} bracketed-span syntax isn't plain
    # CommonMark and can trip up MDX-based site generators -> plain HTML.
    md = re.sub(r"\[([^\[\]]*)\]\{\.underline\}", r"<u>\1</u>", md)

    # Pandoc 3.x (not the pinned 2.7.3 -- confirmed by a rendered-HTML
    # diff) tags a markdown link built from \url{...} with a trailing
    # {.uri} attribute (e.g. Chapter 19's footnote,
    # "[wiki.haskell.org/...](wiki.haskell.org/...){.uri}") -- not plain
    # CommonMark, so it leaked as literal text right after the link.
    # The attribute carries no reader-visible meaning here; drop it.
    md = re.sub(r"(\]\([^()\s]+(?:\s+\"[^\"]*\")?\))\{\.uri\}", r"\1", md)

    # Pandoc 2.7.3 (confirmed fixed in 3.11 -- this is 2.7.3-only quirk)
    # renders a *kept* \label{X} (preserved as a real \label by
    # preprocess() -- see _label_replacement) as a redundant empty
    # []{label="X"} span tacked onto the end of whatever caption it's
    # attached to. For an image's caption this duplicates the id pandoc
    # *also* puts on the image itself as a real {#X ...} attribute, e.g.
    # `![A caption[]{label="fig:x"}](img.png){#fig:x width="3in"}` --
    # and left in place, the nested brackets break the alt-text regex
    # just below (which requires bracket-free alt text), silently
    # skipping the caption/thumbnail conversion and leaking this
    # artifact as literal text. Drop it whenever it sits inside an
    # image's own alt text (immediately followed by the alt text's own
    # closing "]").
    md = re.sub(r'\[\]\{label="[^"]*"\}(?=\])', "", md)

    # Anywhere else, this span is the *only* place pandoc puts the id at
    # all -- a table's own caption (convert_table_figures_to_table_env)
    # is the one other case, e.g. `: Principal GHCi commands[]{label=
    # "commands"}`, which has no separate {#X} attribute the way an
    # image gets one. Turn it into a real anchor instead of just
    # deleting it, or \ref{X} elsewhere loses its target entirely.
    md = re.sub(r'\[\]\{label="([^"]*)"\}', r'<a id="\1"></a>', md)

    # convert_table_figures_to_table_env's \begin{table} produces a
    # genuine plain-Markdown table, but pandoc's own "Caption" line
    # under it (": Text", pandoc's table-caption markdown extension)
    # isn't plain CommonMark -- mdBook's renderer would show it as
    # literal text. Convert to this pipeline's usual <figcaption>: the
    # ".content figcaption" CSS rule applies to any figcaption element
    # regardless of a <figure> parent, and wrapping the *table itself*
    # in a <figure> isn't an option -- CommonMark never re-parses
    # markdown inside a raw HTML block, so a <figure> wrapped around the
    # table's own pipe-table markdown would corrupt it into literal
    # text instead of a real <table>. Pandoc 3.x (not the pinned 2.7.3,
    # but harmless to also guard against) puts the id in a trailing
    # `{#X ...}` attribute here instead of the `[]{label="X"}` span
    # already handled above -- extract it the same way _id_attr does
    # for images.
    #
    # A definition list's own body ("Term\n\n:   Definition...", see the
    # hypertarget-anchor handling above) can look identical to this --
    # confirmed directly: under the pinned 2.7.3 the two markers are
    # unambiguous (three spaces after the colon for a definition, one
    # for a table caption), but Pandoc 3.11 uses one space for *both*,
    # so spacing alone can no longer tell them apart, and treating every
    # "``: text``" line as a table caption regenerated a real
    # \begin{description} list (Chapter 6's reading-list) as a stray
    # <figcaption> in a fresh 3.11 test regeneration. Disambiguate
    # structurally instead, independent of either pandoc version's
    # whitespace convention: a table caption is always the line right
    # after the table's own last pipe-delimited row (blank lines
    # allowed in between); a definition list's body never is.
    def _table_caption_to_figcaption(text):
        am = re.search(r'\{#([A-Za-z0-9_:.\-]+)[^{}]*\}\s*$', text)
        anchor = ""
        if am:
            anchor = f'<a id="{am.group(1)}"></a>'
            text = text[:am.start()].rstrip()
        text = re.sub(r"`([^`]*)`", r"<code>\1</code>", text)
        return "<figcaption>" + text + "</figcaption>" + anchor

    def _fix_table_captions(text):
        lines = text.split("\n")
        for i, line in enumerate(lines):
            cm = re.match(r"^: (\S.*)$", line)
            if not cm:
                continue
            j = i - 1
            while j >= 0 and not lines[j].strip():
                j -= 1
            prev = lines[j].strip() if j >= 0 else ""
            if prev.startswith("|") and prev.endswith("|"):
                lines[i] = _table_caption_to_figcaption(cm.group(1))
        return "\n".join(lines)
    md = _fix_table_captions(md)

    # Bare \includegraphics (no \caption) gets pandoc's placeholder alt
    # text "image" -> drop it so html/mdx writers don't turn it into a
    # <figure><figcaption>image</figcaption></figure>.
    md = re.sub(r"!\[image\]\(", "![](", md)

    # Point image references at a web-friendly extension. This script
    # doesn't render the images itself -- convert Pictures/*.pdf to
    # Pictures/*.png separately (e.g. `sips -s format png` on macOS, or
    # `pdftoppm`/`pdftocairo` from poppler elsewhere) before publishing.
    # Some \includegraphics calls in the book omit the extension
    # entirely (LaTeX tries .pdf/.png/... in turn), which needs the same
    # rewrite as an explicit .pdf -- just appending rather than replacing.
    md = re.sub(r"(Pictures/[A-Za-z0-9_.\-]+)(?=[)\s\"])", lambda m: _web_image_ext_path(m.group(1)), md)

    # \includegraphics[width=Xin]/[height=Ycm] becomes pandoc's markdown
    # attribute syntax `{width="Xin"}`, but mdBook's markdown renderer
    # (pulldown-cmark) doesn't support that extension -- it leaks as
    # literal text after the image, and every image renders at full text
    # width regardless of what LaTeX asked for. LaTeX's in/cm/pt units
    # are also valid CSS length units, so the value carries over as-is
    # into a raw <img style="..."> tag, which mdBook passes through
    # untouched.
    def _sized_thumbnail(src, alt_attr, style_attr, label_class=""):
        # Replicate mdBook's own click-to-zoom wrapper (normally added by
        # its markdown renderer for plain `![]()` images) by hand, since
        # writing raw HTML here bypasses that renderer entirely. The sized
        # style only applies to the inline thumbnail; the zoomed overlay
        # copy stays unstyled so the CSS's own max-width/max-height rules
        # size it, same as every other image in the book. label_class
        # (e.g. "wrapfigure-left") is on the outer <label> rather than a
        # style="" attribute, so a stylesheet media query can still
        # override it responsively -- an inline style can't be beaten
        # without !important.
        class_attr = f' class="checkbox-label {label_class}"' if label_class else ' class="checkbox-label"'
        return (
            f'<label{class_attr}><input class="checkbox-img" type="checkbox">'
            f'<img src="{src}" alt="{alt_attr}"{style_attr}>'
            f'<span class="img-wrapper"><img src="{src}" alt="{alt_attr}"></span></label>'
        )

    def _style_attr(attrs, extra=()):
        styles = list(extra)
        if attrs:
            for key in ("width", "height"):
                am = re.search(key + r'="([^"]*)"', attrs)
                if am:
                    styles.append(f"{key}:{am.group(1)}")
        return f' style="{"; ".join(styles)}"' if styles else ""

    # A figure's own primary \label (see preprocess()'s _label_replacement)
    # survives pandoc's LaTeX reader as a genuine {#X ...} attribute on the
    # image, exactly like a heading's id -- carry it onto the <figure> we
    # build below so \ref{X} elsewhere still has an anchor to land on
    # (previously supplied by a separate \hypertarget-derived <a id="X">,
    # see the ":::" handling above; that path no longer fires for a
    # figure's primary label).
    def _id_attr(attrs):
        if not attrs:
            return ""
        m = re.search(r'(?:^|\s)#([A-Za-z0-9_:.\-]+)', attrs)
        return f' id="{m.group(1)}"' if m else ""

    # A \caption{...} becomes the image's alt text (both plain pandoc
    # markdown images and the styled ones above) -- alt text is invisible
    # to sighted readers, so every caption in the book was going unseen.
    # Wrap any image with non-empty alt text in a real <figure>/
    # <figcaption> so the caption actually renders. The optional "fig:"
    # title (pandoc's side-by-side-image marker, e.g. two diagrams
    # sharing one caption) is dropped since it's not meant to be shown.
    #
    # Two things this has to work around:
    # - CommonMark's raw-HTML-block content is never re-parsed as
    #   markdown, so a caption's own backtick-code-span syntax (the only
    #   inline markdown captions ever use, per a book-wide check) needs
    #   converting to a real <code> tag by hand here, or it would show up
    #   as literal backticks.
    # - The whole thing has to stay on one line. A multi-line <figure>
    #   block breaks when the image it replaces sits inside a list item
    #   (e.g. Chapter 6's "Superimposing two Images" figure, indented
    #   under a numbered step): pulldown-cmark's HTML-block indentation
    #   tracking doesn't carry through a raw multi-line replacement the
    #   way it does surrounding markdown, and the closing </figure> ends
    #   up detected as outside the item ("unclosed HTML tag" warning).
    def _caption_html(alt):
        return re.sub(r"`([^`]*)`", r"<code>\1</code>", alt)

    def _captioned_image_to_html(m):
        alt, src, attrs = m.group("alt"), m.group("src"), m.group("attrs")
        style_attr = _style_attr(attrs)
        id_attr = _id_attr(attrs)
        alt_attr = alt.replace('"', "&quot;")
        thumb = _sized_thumbnail(src, alt_attr, style_attr)
        return f"<figure{id_attr}>{thumb}<figcaption>{_caption_html(alt)}</figcaption></figure>"
    md = re.sub(
        r'!\[(?P<alt>[^\[\]]+)\]\((?P<src>[^()\s]+)(?:\s+"[^"]*")?\)(?:\{(?P<attrs>[^{}]*)\})?',
        _captioned_image_to_html, md,
    )

    # N images placed side by side sharing one caption (pandoc's
    # "fig:"-title convention above -- e.g. Chapter 18's before/after
    # trees, or Chapter 16's 3- and 4-image search-tree diagrams) each
    # got their own <figure> from the substitution above, duplicating
    # the caption N times over -- merge each *run* of adjacent figures
    # with identical captions into one <figure> with a single, shared
    # <figcaption>. One pass only merges adjacent pairs, so a run of 3+
    # (Chapter 16) needs repeating until nothing more merges: pass 1
    # joins images 1+2, pass 2 then sees that merged figure sitting next
    # to image 3 and joins those.
    # Each side-by-side image can now carry its own id="X" (see
    # _id_attr above) -- pandoc attaches the *same* {#X ...} to every
    # image in the group, since they all share one \label right after
    # the shared \caption, so the two sides' ids (when present) are
    # always identical; keep whichever side has one rather than
    # dropping it (or emitting it twice).
    pair_re = re.compile(
        r'<figure(?P<id1> id="[^"]*")?>(?P<a>.*?)<figcaption>(?P<cap>[^<]*)</figcaption></figure>'
        r'\s*<figure(?P<id2> id="[^"]*")?>(?P<b>.*?)<figcaption>(?P=cap)</figcaption></figure>'
    )
    def _merge_pair(m):
        id_attr = m.group("id1") or m.group("id2") or ""
        return f'<figure{id_attr}>{m.group("a")} {m.group("b")}<figcaption>{m.group("cap")}</figcaption></figure>'
    while True:
        md, n = pair_re.subn(_merge_pair, md)
        if not n:
            break

    # Images with no caption (empty alt): almost all are still wrapped in
    # \begin{center} in the LaTeX source even without one, so they need
    # the same centered <figure> treatment as captioned images (just
    # without a <figcaption>) -- covers both the sized raw <img> from
    # above (has a width/height attrs block) and a plain ![](...) with
    # neither (attrs is None then). The one exception is \begin{wrapfigure}
    # images (WRAPFIGURE_IMAGES): those are meant to float beside body
    # text with the following paragraphs wrapping around them (that's
    # the whole point of \begin{wrapfigure}[lines]{l or r}{width}), not
    # center on their own line, so instead of the <figure> wrapper they
    # get an actual CSS float on whichever side the LaTeX specified.
    # A few images (e.g. Chapter 7's list-sorting diagrams) sit directly
    # inline mid-paragraph, chained to the surrounding prose by \\ hard
    # breaks, rather than wrapped in \begin{figure}/\begin{center} as
    # their own standalone block -- pandoc's own markdown keeps them
    # inline correctly (a plain ![]()  participates in the paragraph's
    # inline content like any other span), but <figure> is one of
    # CommonMark's block-level HTML tags: opening a *line* with it starts
    # a raw HTML block that swallows every following line verbatim (no
    # bold/code-span processing at all) up to the next blank line --
    # corrupting the rest of the paragraph instead of just losing the
    # image's own styling. Detected here by the telltale trailing "\\\n"
    # a hard break leaves immediately before/after the match (real
    # standalone figures always have a blank line -- or blockquote/list
    # continuation line -- on both sides instead, never a hard break).
    def _is_inline_image(text, start, end):
        return text[:start].endswith("\\\n") or text[end:].startswith("\\\n")

    def _uncaptioned_image_to_html(m):
        src, attrs = m.group("src"), m.group("attrs")
        placement = WRAPFIGURE_IMAGES.get(src)
        if placement:
            label_class = "wrapfigure-left" if placement == "l" else "wrapfigure-right"
            return _sized_thumbnail(src, "", _style_attr(attrs), label_class=label_class)
        thumb = _sized_thumbnail(src, "", _style_attr(attrs))
        if _is_inline_image(m.string, m.start(), m.end()):
            return thumb
        return f"<figure>{thumb}</figure>"
    md = re.sub(
        r'!\[\]\((?P<src>[^()\s]+)(?:\s+"[^"]*")?\)(?:\{(?P<attrs>[^{}]*)\})?',
        _uncaptioned_image_to_html, md,
    )

    # A stray image, still in raw ![...](...){#X ...} pandoc markdown at
    # this point, means both image-conversion passes above skipped it --
    # e.g. Chapter 13's Base-classes diagram, whose caption contains a
    # `[^2]` footnote reference: the nested brackets break the alt-text
    # regex above (a pre-existing, separately-documented wart -- see
    # merge_footnotemark_footnotetext -- not something fixed here) so it
    # never reaches _id_attr above. Its {#X ...} attribute block is then
    # just inert literal text to mdBook's renderer, not a real id -- give
    # it the same fallback anchor a \hypertarget-derived label used to
    # supply before preprocess() started keeping figure labels as real
    # \label (see _label_replacement), so \ref{X} elsewhere still finds
    # somewhere to land.
    md = re.sub(
        r'(!\[[^\n]*?\]\([^()\s]+(?:\s+"[^"]*")?\)\{#(?P<id>[A-Za-z0-9_:.\-]+)[^{}\n]*\})',
        lambda m: m.group(1) + f'\n\n<a id="{m.group("id")}"></a>',
        md,
    )

    # A literal "|" inside an inline code span within a markdown table
    # row (e.g. Chapter 3's Boolean truth table, a cell showing
    # Haskell's `||` operator) breaks pulldown-cmark's table-row parsing
    # even though it's backtick-quoted -- the *whole table* falls back
    # to one raw run-on paragraph of pipe-delimited text instead of a
    # <table>, not just that one cell. Escape any "|" found inside a
    # code span on a table-row line (starts and ends with "|") as "\|",
    # which pulldown-cmark's table parser does correctly treat as a
    # literal pipe rather than a column separator. The delimiter row
    # itself (|:---:|:---:|) has no backticks, so it's untouched.
    def _escape_pipes_in_table_row(line):
        chars = []
        in_code = False
        for c in line:
            if c == "`":
                in_code = not in_code
                chars.append(c)
            elif c == "|" and in_code:
                chars.append(r"\|")
            else:
                chars.append(c)
        return "".join(chars)
    md = "\n".join(
        _escape_pipes_in_table_row(line)
        if (s := line.strip()).startswith("|") and s.endswith("|") and s.count("|") >= 2
        else line
        for line in md.split("\n")
    )

    return md


def build_cited_keys():
    """Every key actually used in a \\cite/\\citeyear/\\citeN/\\shortcite
    somewhere in the book, so the reference list doesn't include
    big.bib's ~5000 unused entries."""
    keys = set()
    pattern = re.compile(r"\\(?:shortcite|cite(?:year|N)?)\{([^{}]+)\}")
    for stem in CHAPTER_STEMS:
        path = BOOK_DIR / f"{stem}.tex"
        if not path.exists():
            continue
        for m in pattern.finditer(path.read_text(encoding="utf-8")):
            keys.update(k.strip() for k in m.group(1).split(","))
    return keys


def build_bibliography_page(out_dir: Path):
    # build_cited_keys() returns a set, whose iteration order isn't
    # guaranteed across runs -- two works by the same authors (e.g. two
    # Claessen & Hughes papers) tie on the primary sort key, so without a
    # deterministic tiebreaker their relative order could vary run to run.
    def sort_key(k):
        fields = BIB_ENTRIES.get(k, {}).get("fields", {})
        who = format_citation_authors(fields.get("author") or fields.get("editor") or k).lower()
        return (who, fields.get("year", ""), k)
    keys = sorted(build_cited_keys(), key=sort_key)
    lines = ["References", "==========", ""]
    for key in keys:
        lines.append(f'<a id="{key}"></a>{format_bib_entry(key)}')
        lines.append("")
    out_path = out_dir / "bibliography.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def build_exercise_manifest(out_dir: Path):
    """exercises.json: every real numbered exercise's id, chapter, and
    cleaned-up text, collected into EXERCISE_MANIFEST by number_exercises()
    as it runs over every chapter. The Cloudflare Worker behind the AI
    feedback widget imports this file directly (see Worker/src/index.js),
    so it's the one place this context is ever assembled."""
    out_path = out_dir / "exercises.json"
    out_path.write_text(
        json.dumps(EXERCISE_MANIFEST, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return out_path


if __name__ == "__main__":
    _check_pandoc_version()
    out_dir = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(".").resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    for chapter in sys.argv[2:]:
        src = BOOK_DIR / chapter
        result = convert_chapter(src, out_dir)
        print(f"{src} -> {result}")
    if len(sys.argv) > 2:
        license_path = build_license_page(out_dir)
        print(f"(license) -> {license_path}")
        bib_path = build_bibliography_page(out_dir)
        print(f"(bibliography) -> {bib_path}")
        index_path = build_index_page(out_dir)
        print(f"(index) -> {index_path}")
        summary_path = build_summary_page(out_dir)
        print(f"(summary) -> {summary_path}")
        manifest_path = build_exercise_manifest(out_dir)
        print(f"(exercise manifest) -> {manifest_path}")
