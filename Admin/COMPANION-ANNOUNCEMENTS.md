# Announcing the Lean proof companion

Draft posts announcing *Mechanical proof for Haskell programs: a companion in Lean*, written 18 December 2026.

- Pages: <https://simonjohnthompson.github.io/haskellcraft/lean/>
- PDF: <https://simonjohnthompson.github.io/haskellcraft/lean/haskell-proof-companion.pdf>
- Lean files: <https://github.com/simonjohnthompson/haskellcraft/tree/main/Lean>

## Where to post

| Channel | Audience | Draft to use |
|---|---|---|
| X, Bluesky | General, Haskell | Short |
| Mastodon (types.pl, fosstodon.org) | FP and type theory | Mastodon |
| Haskell Discourse (Announcements) | Haskell | Discourse / haskell-cafe |
| haskell-cafe mailing list | Haskell | Discourse / haskell-cafe |
| Facebook, LinkedIn | General, educators | Discourse / haskell-cafe, or short |
| r/haskell | Haskell | Discourse text, own title |
| Haskell Weekly | Haskell newsletter readers | Submit the link |
| Lean Zulip (check which channel suits) | Lean | Lean Zulip / r/leanprover |
| r/leanprover | Lean | Lean Zulip / r/leanprover |
| TYPES announce | Type theory, research and teaching | Discourse text, Lean and education first |
| TFPIE | FP educators | A talk or short paper, not an announcement |

The angle differs by audience: for Haskell readers, the book's proofs now checked by machine; for Lean readers, a gentle way into Lean from familiar functional programs; for educators, material for teaching proof alongside programming, including working with an AI assistant.

## Short (X, Bluesky; under 280 characters)

> New: a Lean companion to *Haskell: the Craft of Functional Programming*. It takes the book's proofs, about lists, higher-order functions, algebraic types and lazy programs, and checks them in the Lean proof assistant. Free online and as a PDF:
> https://simonjohnthompson.github.io/haskellcraft/lean/

## Mastodon (under 500 characters)

> New: a Lean companion to *Haskell: the Craft of Functional Programming*.
>
> The book proves properties of Haskell programs on paper. The companion shows how to take those definitions into Lean and check the proofs by machine, for Chapters 9, 11, 14 and 17 (lists, higher-order functions, algebraic types, lazy programs). It also covers what Lean checks, and what it doesn't, when an AI assistant writes the proofs.
>
> https://simonjohnthompson.github.io/haskellcraft/lean/
>
> #Haskell #LeanProver #FunctionalProgramming

## Haskell Discourse (Announcements) and haskell-cafe

**Subject:** [ANN] Mechanical proof for Haskell programs: a Lean companion to the Craft of Functional Programming

> I'm pleased to announce a companion to the online edition of *Haskell: the Craft of Functional Programming*:
>
> **Mechanical proof for Haskell programs: a companion in Lean**
> https://simonjohnthompson.github.io/haskellcraft/lean/
> PDF: https://simonjohnthompson.github.io/haskellcraft/lean/haskell-proof-companion.pdf
>
> The book takes an informal but mathematical approach to proving properties of Haskell programs, in Chapter 9 (lists), Chapter 11 (higher-order functions), Chapter 14 (algebraic types) and Chapter 17 (lazy programs). The companion shows how to take the definitions into the Lean proof assistant and check the proofs by machine. It puts the book's proof beside the Lean version, and says what is new each time.
>
> It also covers:
> - why Lean works the way it does: totality, termination, and proofs as programs;
> - how to model laziness, partial lists and infinite lists in Lean;
> - working with an AI assistant: what Lean checks, and what it doesn't;
> - getting started with Lean and writing your own proofs;
> - appendices on translating Haskell to Lean, a guide to the tactics, and further examples.
>
> No previous experience of Lean is assumed. All the Lean code is in the book's GitHub repository:
> https://github.com/simonjohnthompson/haskellcraft/tree/main/Lean
>
> Like the online edition of the book, the companion and its Lean files are free to use under a Creative Commons licence (CC BY-NC-SA 4.0).
>
> Comments and corrections are very welcome.
>
> Simon Thompson

For r/haskell, use this text with the title *"A Lean companion to the Craft of Functional Programming: checking the book's proofs by machine"*. For TYPES announce, put the Lean and education angle first, for example: *"A free online companion introducing mechanised proof in Lean through the proofs of a Haskell textbook."*

## Lean Zulip and r/leanprover

**Title:** A Lean companion for Haskell programmers: proving the Craft of Functional Programming

> I've written a companion to my Haskell textbook, *Haskell: the Craft of Functional Programming*. It takes the book's pen-and-paper proofs about Haskell programs and does them in Lean 4:
> https://simonjohnthompson.github.io/haskellcraft/lean/ (also as a [PDF](https://simonjohnthompson.github.io/haskellcraft/lean/haskell-proof-companion.pdf))
>
> It's aimed at people who know some functional programming but haven't used a proof assistant. It starts from familiar ground: structural induction over lists, `map` and composition, trees and `Maybe`, an expression evaluator. Then it moves on to things that are new to Haskell programmers, such as totality, `termination_by`, Curry–Howard, and modelling lazy and infinite lists. Each proof is set beside the book's paper version, and there is a section on checking AI-written Lean. The Lean files are in the [repository](https://github.com/simonjohnthompson/haskellcraft/tree/main/Lean), and everything is under CC BY-NC-SA 4.0.
>
> I'd be glad of comments from the Lean community, especially on whether the Lean is idiomatic and on anything that will trip up newcomers.

The last paragraph invites comment on whether the Lean is idiomatic. That's a good way to get engagement on Zulip; leave it out if you'd rather not invite it.
