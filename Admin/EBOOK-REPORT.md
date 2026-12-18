# Making the book into an ebook

18 December 2026

**Short answer: yes, and fairly easily.** The format to make is **EPUB 3**. It is the one format that every major ebook platform takes, including Amazon's Kindle, and it can be built from the Markdown that `tex2md.py` already makes for the website. A test conversion built a complete EPUB of the book in about four seconds. All 7,978 internal links worked except one, which is a broken link already in the book (see section 4). The remaining work is mostly polish: a cover, a licence page, styling for code on small screens, checking with `epubcheck`, and trying it on a few readers. That is about a day's work. The Lean companion converts even more easily.

## Outcome, 18 December 2026

Route A was carried out the same day, and the EPUB is published at <https://simonjohnthompson.github.io/haskellcraft/haskellcraft.epub>, linked from the Preface and the README.

- `Website/convert/md2epub.py` builds it from the website's Markdown. The cover is `Website/epub/cover.png`, made from `Website/epub/cover.tex` (instructions at the top of that file), and the stylesheet is `Website/epub/epub.css` (pandoc's default with additions for code, figures, exercises and boxes).
- The website deploy (`.github/workflows/deploy-book.yml`) installs pandoc 3.11 and builds the EPUB beside the site, so it is never committed and always matches the website.
- `epubcheck` 5.4.0 reports no errors or warnings, and all 7,977 internal links resolve. Making it pass needed two more fixes: code-listing captions, which come from `tex2md.py` as a bare `<figcaption>` outside any figure, became caption paragraphs; and an image whose id was repeated by an anchor lost the duplicate anchor.
- Long code lines wrap. That is unavoidable on small screens, and was accepted.
- The broken Chapter 19 link to the Haskell wiki is fixed.
- To check locally: `python3 Website/convert/md2epub.py /tmp/book.epub && epubcheck /tmp/book.epub`.

Not done: an EPUB of the Lean companion, and any store listing.

## 1. What "ebook" means here

There are two kinds of ebook.

- **Reflowable** ebooks have text that reflows to fit the screen, with the reader choosing the font and size. They are what e-readers and phone apps expect, and what people usually mean by an ebook.
- **Fixed-layout** ebooks keep each page exactly as typeset. The book's PDF is one already.

The PDF (`Book/root.pdf`, 663 pages) is fine on a tablet or a laptop, but hard to read on a phone or a 6-inch e-reader, where each page has to be zoomed and panned. A reflowable EPUB fills that gap.

## 2. Formats

| Format | What it is for | Recommendation |
|---|---|---|
| **EPUB 3** | The standard reflowable format. Read natively by Apple Books, Kobo, Google Play Books and most reader apps. Amazon accepts it too (below). | **Make this.** |
| Kindle formats (MOBI, AZW3, KFX) | Amazon's own formats. | **Not needed.** KDP no longer accepts MOBI: reflowable MOBI ended in August 2021, and all MOBI uploads ended on 18 March 2025. KDP takes EPUB and converts it. Send to Kindle also accepts EPUB, by web, email or app, and converts it on delivery. |
| PDF | Fixed layout. | **Already have it.** Keep offering it for tablets and print. A smaller-page "e-reader PDF" could be made from the same LaTeX by changing the page geometry, but EPUB serves small screens better. |
| Fixed-layout EPUB | Page-exact EPUB, for picture books. | **No.** It has the PDF's drawbacks without its quality. |

So one file, an EPUB, covers every e-reader, with the existing PDF beside it.

## 3. Routes to an EPUB

### A. pandoc, from the website's Markdown (recommended; tested)

`tex2md.py` already does the hard part, turning the book's LaTeX macros into clean Markdown. pandoc (the pinned 3.11 in `/opt/homebrew/bin`) writes EPUB 3 directly. A short preprocessor (about 120 lines of Python) is needed to remove what only makes sense on the web:

- the AI feedback widget on each of the 612 exercises: removed;
- the 100 embedded YouTube videos: replaced by a list of links under "Related videos online";
- the click-to-zoom figures: turned into ordinary figures with their captions;
- links between chapter files, such as `9.md#genPrf`: turned into links that pandoc resolves across its own files. Ids used in more than one chapter (18 of them, such as `summary`) and footnote numbers are made unique per chapter.

The test EPUB has 33 chapter files and 146 images, and is 14 MB. Every page is well-formed XHTML; there are no iframes, form controls or scripts left; and all internal links, figure references and index entries resolve, except the one noted in section 4. The prototype script is at `/private/tmp/claude-503/s/577460263019/scratchpad/epub/build.py`. That folder is temporary, so the script would move to `Website/convert/md2epub.py` if this goes ahead.

This route also stays in step with the website automatically, since both come from the same Markdown.

### B. tex4ebook, straight from the LaTeX (not recommended)

`tex4ebook` (TeX4ht) is installed with TeX Live and converts LaTeX to EPUB. I didn't try it, because the book's own macros are the problem: `alltt` listings with embedded commands, `\beware` boxes, `\minx`, the index and exercise environments. `tex2md.py` is over 4,000 lines precisely because these need special handling. TeX4ht would need that work repeated in its own configuration language, for a worse result.

### C. An mdBook EPUB backend (not recommended)

`mdbook-epub` is a third-party plugin that adds EPUB output to mdBook. It would see the same web-only HTML (widgets, videos, zoom figures) that route A removes, and it may lag behind mdBook releases (the site uses mdBook 0.5.4). I didn't test it.

### D. Converting the website or the PDF with Calibre (not recommended)

Calibre can convert HTML or PDF to EPUB, but converting from PDF loses the structure, and converting the site loses control over the result. Route A is better on both counts.

## 4. What is left to do for route A

1. **Cover.** There is no usable cover. `Book/Pictures/cover.pdf` is an old draft title page, with "DRAFT" across it and the Addison-Wesley imprint. A simple typographic cover is easy to make, and stores need one (Kindle recommends 1600 × 2560 pixels).
2. **Front matter.** A title page, and a licence page with the CC BY-NC-SA 4.0 statement, a link to the online edition, and the date or version. Metadata (title, author, language, rights, date) is set already. An ISBN is needed only for some stores.
3. **Code on small screens.** This is the main question of reading quality for a programming book. Of the 6,123 lines of code, 391 are longer than 60 characters and will wrap or scroll on a phone. The fix is CSS: a slightly smaller monospace font and `white-space: pre-wrap` for code blocks. Also, figure widths are given in inches (`width=2.5in`); they would do better as percentages of the screen width.
4. **Styling.** Give exercises and "beware" boxes a light style of their own, as on the website, so that they stand out.
5. **Validation.** Run `epubcheck`, the standard validator, which Apple and Kobo also use (`brew install epubcheck`). The checks so far were my own: XHTML well-formedness and link resolution.
6. **Reading tests.** Try it in Apple Books, on a Kindle (by Send to Kindle) and in Kindle Previewer, and on a phone.
7. **A bug found along the way.** Footnote 2 of Chapter 19 links to `wiki.haskell.org/Foldable_and_Traversable` without `https://`, so it is broken on the website too. It is a one-line fix in `19.tex`.
8. **Automation.** Build the EPUB with the website, perhaps in the GitHub Action, and attach it to a GitHub release or put it on the site. Link it from the Preface beside the PDF.

## 5. The Lean companion

pandoc converts `Lean/haskell-proof-companion.md` to an EPUB directly (19 files, 0.9 MB). The only broken links are the 21 relative links to `.lean` files and the README, which need the same rewrite to GitHub that the PDF build already does. It could be a separate EPUB, matching its separate PDF, or a final part of the book's EPUB. Keeping it separate suits the way it was announced.

## 6. Distribution

- **Free download (simplest).** Put the EPUB beside the PDF: on the website and as a GitHub release asset. This fits the CC BY-NC-SA licence and the free online edition. Under the licence, others may share copies non-commercially anyway, so it is worth offering the canonical one.
- **Stores.** Apple Books, Google Play Books and Kobo take EPUB uploads, and list free books. Amazon KDP takes EPUB, but KDP doesn't let you set a price of zero directly. KDP Select (Kindle Unlimited) requires exclusive digital rights, which the free online edition rules out. KDP's rules on content that is freely available on the web, and on the royalty options for it, are worth reading before uploading. As the copyright holder, you can sell copies, since the NonCommercial term binds others, not you. Whether to sell is a separate decision.
- **Readers with Kindles** can use Send to Kindle with the free EPUB, with no store involved.

## 7. Recommendation

Make an EPUB 3 by route A, as a script beside `tex2md.py` (`Website/convert/md2epub.py`), with a new cover and a licence page. Validate it with `epubcheck` and try it on Apple Books and a Kindle. Offer it as a free download beside the PDF, on the website and in a GitHub release. Make a separate EPUB of the Lean companion the same way. Leave stores until the free version has been tried by readers.

## Sources

- KDP supported ebook formats, including the end of MOBI: <https://kdp.amazon.com/help/topic/G200634390>
- KDP Select exclusivity and eligibility: <https://kdp.amazon.com/self-publishing/help?topicId=200798990>
- KDP on public-domain and freely available content: <https://kdp.amazon.com/help/topic/G200743940>
- Send to Kindle accepting EPUB: <https://www.pcworld.com/article/697099/your-kindle-can-finally-read-epub-books.html>, <https://blog.the-ebook-reader.com/2022/12/20/send-to-kindle-apps-for-pc-and-mac-now-support-epub/>
