# Putting the EPUBs on ebook platforms

18 December 2026

**Summary.** It is worth listing the book, and perhaps the Lean companion, on a few platforms, free of charge. The best are the ones that suit a free, openly licensed textbook. The suggested order: the **Open Textbook Library** first, then **Google Play Books**, then **Apple Books and Kobo** (directly or through Draft2Digital) for wider reach. **Amazon KDP** is probably best skipped. A good time to do it is alongside the fourth-edition announcement in the new year.

The files are ready:

| Book | EPUB | Cover |
|---|---|---|
| *Haskell: The Craft of Functional Programming*, fourth edition | <https://simonjohnthompson.github.io/haskellcraft/haskellcraft.epub> | `Website/epub/cover.png` (1600 × 2560) |
| *Mechanical proof for Haskell programs: a companion in Lean* | <https://simonjohnthompson.github.io/haskellcraft/lean/haskell-proof-companion.epub> | `Website/epub/cover-lean.png` (1600 × 2560) |

Both pass `epubcheck` with no errors or warnings (see `Admin/EBOOK-REPORT.md`).

## 1. Platforms worth using

### Open Textbook Library

Run by the University of Minnesota's Open Education Network, this is a catalogue of open textbooks. Lecturers choosing course texts browse it, and libraries draw on it, so for a free textbook it is probably the most useful listing of all.

- It requires an open licence, and it no longer accepts books under a "No Derivatives" licence.
- Books under CC BY-NC-SA, like this one, appear to be accepted: the stated restriction is on ND, and NC-licensed books are listed. Check the current criteria before submitting.
- The book is listed with links to where it can be read and downloaded, so updates on the website reach its readers automatically.

Links: [FAQ](https://open.umn.edu/opentextbooks/faq), [submission](https://open.umn.edu/opentextbooks/textbooks/submit).

### Google Play Books

- You upload EPUB or PDF yourself through the Play Books Partner Center (<https://play.google.com/books/publish/>).
- Google has a help page on making a book available at no charge.
- The official help says a book goes live within 24 hours of publishing. A third-party guide reports a policy review for new accounts before the first book appears, so allow some extra time.

Links: [Partner Center overview](https://support.google.com/books/partner/answer/3244021), [adding a book](https://support.google.com/books/partner/answer/3289675).

### Apple Books and Kobo, directly or through Draft2Digital

- **Directly:** Apple Books for Authors and Kobo Writing Life each take an EPUB upload. Going directly to Kobo is often recommended for control over free pricing.
- **Through Draft2Digital:** one upload reaches Apple Books, Kobo, Barnes & Noble, Tolino, Vivlio, Scribd and library networks. Two points:
  - its free ISBNs show Draft2Digital as the ISBN owner, and can only be used for distribution through Draft2Digital;
  - I could not confirm that it allows a price of zero at every retailer. Check before relying on it.

Links: [Draft2Digital steps](https://www.draft2digital.com/steps), [review](https://kindlepreneur.com/draft2digital-review/).

## 2. Platforms probably best skipped

- **Amazon KDP.** KDP doesn't let you set a price of zero directly. KDP Select (Kindle Unlimited) requires exclusive digital rights, which the free online edition rules out. Kindle readers can already load the free EPUB with Send to Kindle, which takes EPUB and converts it.
- **Paid listings in general.** As copyright holder you may sell copies, since the NonCommercial term binds others, not you. But charging for a book that is free on its own website tends to draw complaints, and some stores restrict content that is freely available elsewhere (KDP's rules on this are in `Admin/EBOOK-REPORT.md`).

## 3. Things to weigh

- **Upkeep.** The EPUBs on the website rebuild on every push, but each store keeps its own copy, which only changes when you upload a new file. The simplest rule is to update the stores only at releases (such as `v4.1`), as Zenodo already works.
- **ISBNs.** Apple, Google and Kobo don't require one for ebooks, and the Open Textbook Library doesn't need one. If you want the same identifier everywhere, buy your own from the UK ISBN agency (Nielsen) rather than using a platform's free ISBN, which belongs to that platform. Each format needs its own: one for the EPUB, and another for the PDF if that is listed too. The DOI (10.5281/zenodo.25380993) already covers academic citation.
- **The Lean companion** could be listed as a short free book of its own. That might reach Lean readers who would never look for a Haskell textbook. In the Open Textbook Library it is better described within the book's entry, since it is now the book's final part.
- **Pearson's statement**, "This book was previously published by Pearson Education Limited.", is already in the book (title page verso, Preface, licence page). It is worth repeating in store descriptions.

## 4. Recommendation

1. Submit the book to the Open Textbook Library.
2. List the book on Google Play Books, free of charge.
3. If wider reach is wanted, add Apple Books and Kobo. Go directly to them if free pricing through Draft2Digital can't be confirmed.
4. Decide whether to list the Lean companion separately on the same platforms.
5. Skip Amazon KDP, and point Kindle readers to Send to Kindle.
6. Update store copies only at releases.

The accounts need your own sign-in. For each platform, the descriptions, keywords and subject categories can be prepared in advance, along with the files to upload.

## Sources

- Open Textbook Library: <https://open.umn.edu/opentextbooks/faq>, <https://open.umn.edu/opentextbooks/textbooks/submit>
- Google Play Books Partner Center: <https://support.google.com/books/partner/answer/3244021>, <https://support.google.com/books/partner/answer/3289675>
- Draft2Digital: <https://www.draft2digital.com/steps>, <https://kindlepreneur.com/draft2digital-review/>
- KDP formats, pricing and KDP Select: see the sources in `Admin/EBOOK-REPORT.md`
