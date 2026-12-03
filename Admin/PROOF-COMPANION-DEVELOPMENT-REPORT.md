# Developing the Lean proof companion

A high-level plan for taking `Lean/haskell-proof-companion.md` forward. It draws on three sources: the recording of the two-part lecture (`~/Downloads/Meeting in _General_ .vtt`); the two decks as revised after delivery, especially Lecture 2 ("Mechanical proof for Haskell programs"); and the companion as it stands, including its NOTES section.

## 1. What the delivery showed

The lecture did not run as two separate halves. After the first informal proof (`sum (doubleAll xs) = 2 * sum xs`), Simon moved into VS Code and stepped through the same proof in Lean. He then went back to the Haskell slides and returned to Lean after each of the main later examples. In practice, then, it worked as one argument told in parallel, with each idea shown informally first and then mechanically. Six things from the recording bear on the companion.

- **Pairing works better than two passes.** The pattern that landed was: the informal proof, then the same proof in Lean, then what is new in the Lean version. The companion should be organised the same way, example by example, and not as an introduction to Lean followed by examples.
- **The InfoView is the way in.** The most effective moment was moving the cursor through `sum_doubleAll` and reading the goal and hypotheses at each step. The companion already does this for one proof (positions 1–6). It should become the standard way each new kind of proof is introduced.
- **Showing failure teaches more than showing success.** For `shunt`, Simon removed `generalizing zs`, showed Lean rejecting the proof, put it back, and pointed at the induction hypothesis now holding "for every `zs`". The informal version of that proof is also built around failed attempts. The companion should show each failure in Lean as well: the stuck goal, the unsolved-goals message, the fix.
- **The tactic recipe hides how much is going on.** Simon said that the `shunt` proof "seems shorter … but underneath the hood, mathematically, it's substantially more complicated." This tension between a short recipe and the book's chains of equations is central and runs through the whole talk. At the moment the companion only mentions it, in the introduction and in the Automation note.
- **Explanations given live that the companion lacks:**
  - The petrol-price example as a way into implication, which then carries over to Curry–Howard.
  - Why totality matters: `fact (-2)` cannot be read as a proof of anything.
  - Why `omega` is needed: `simp` stops short of the arithmetic step `2 * (a + b) = 2 * a + 2 * b`.
  - `rfl` as reflexivity.
  - The green ticks in the editor meaning "checked".
  - Lemmas as the proof counterpart of auxiliary functions, and generalisation as the counterpart of generalising a recursive function.
  - The `foldr`/append theorem as the basis of MapReduce.
  - What `termination_by` is for, using `assoc`.
- **The audience and the place of AI.** Some students had done formal semantics in Rocq; none had met QuickCheck. Simon also spoke about Claude producing the Lean proofs from the book chapters, and added a caution: "if it tells you everything, you don't learn anything". Neither theme is in the companion yet. A reader of the companion will very likely be working with an AI assistant, so this deserves a short section of its own. Check any public claims about AI and major theorems before they go into print.

## 2. What the revised Lecture 2 deck provides

The revised deck is close to a ready-made skeleton for the main body.

| Deck slides | Content | Role in the companion |
|---|---|---|
| 2–3 | Mechanisation; Lean as language and prover; term vs tactic proofs; Agda/Rocq/Lean | Introduction (mostly already written) |
| 4–5 | `#eval`; stating a theorem: name, parameter, `:=` | "A first example" (already written) |
| 6–13 | `sum_doubleAll` and the six InfoView stages | "A first example" (already written, with screenshots) |
| 14–18 | `length`/`++`, the lemmas (++.3)/(++.4), `reverse_append`, `rev_rev` with `generalizing` | Chapter 9 section: new |
| 19–23 | Extensionality, `map_comp`, `filter_map`, `map_reverse` | Chapter 11 section: new |
| 24–29 | Trees, `Maybe`, `assoc` with `termination_by`, `eval_assoc` with `assoc.induct` | Chapter 14 section: new |
| 30–31 | Curry–Howard; total and general functions | "Why Lean works this way": placed late, as in the revised deck |
| 32–33 | Strict vs lazy; partial and infinite values | Laziness section, built from the NOTES |
| 34–35 | Summary; Try it yourself | Closing section and "Getting started" |

Each example slide already has a "New in this proof" panel. Together, those panels are the introduce-each-tactic-where-it-first-appears list that the NOTES section ("First steps") plans. The deck also settles the order: the order of the book's chapters, with the conceptual material on Curry–Howard and totality after the examples, not before them.

## 3. Proposed shape of the document

**Main body** (read in order, about the length of one long chapter):

1. *Introduction*: largely as now. Fill the "ADD AN OVERVIEW HERE" placeholder with a one-paragraph map of the document and a note on the files.
2. *Translating definitions* and *Formalising proofs*: as now, tightened.
3. *A first example*: as now, with the InfoView walk-through.
4. *Developing proofs step by step*: as now (`sorry`, the InfoView), plus how to read "unsolved goals".
5. *Lists (Chapter 9)*: `length`/`++`, then lemmas, then `reverse_append`, then `rev_rev`. Use the pattern informal → Lean → what's new, and include the failing attempt without `generalizing`.
6. *Higher-order functions (Chapter 11)*: extensionality with `funext`, `map_comp`, `filter_map` with `cases … <;>`, and libraries of theorems (with the MapReduce remark).
7. *Algebraic types (Chapter 14)*: trees with two hypotheses, `Maybe` by `cases`, and `assoc` (termination, then functional induction).
8. *Why Lean works this way*: Curry–Howard, totality and `partial def`, with the petrol and `fact (-2)` examples carried over from Lecture 1.
9. *Laziness and Chapter 17*: strict vs lazy, confluence, partial and infinite values, `PList`, and streams, mentioned only.
10. *Working with an AI assistant*: how the Lean files were produced, how to check the output, and how to use it without giving up the learning.
11. *Getting started*: the "Try it yourself" slide expanded, covering live.lean-lang.org, VS Code, `lake build`, and the editor glitch from the lecture (restart the Lean server when red underlines persist).

**Appendices** (reference, read on demand), built from the NOTES section:

- **A. From Haskell to Lean**: a syntax correspondence table, the definition rules (`:=`, commas in patterns, fixed parameters, `infixr`, precedence of `::` vs `+++`), symbol input (`\a`, `\to`, …), and `inductive`/`open`/`namespace`. Built from the NOTES headings "Syntax in Lean" and "Definitions in Lean".
- **B. Termination**: the three levels (structural, measure, nested), quicksort, fuel, and subtypes. Built from "Definitions in Lean / Termination".
- **C. Propositions, Booleans and equality**: `Prop`/`Bool`, `decide`, `rfl`, and constructor facts.
- **D. Tactic reference**: one table giving each tactic, what it does, and where it first appears (main-body section or Lean file). Built from "First steps"; the main body introduces only the tactics its examples use.
- **E. The logical model**: goals and hypotheses, how `sorry` spreads and `#print axioms`, theorems as functions, and refutation by counterexample.
- **F. Using Lean in practice**: `lake`, project files, `#eval` and scratch files, `#check`/`#print`, `simp?`/`exact?`, and library naming and deprecations.
- **G. Automation and proof style**: what `simp`, `omega`, `decide` and `grind` each do. Also cover the recipe-vs-chain tension, with one proof (`sum_doubleAll`) written step by step in `calc` style next to the tactic version, drawing on `Admin/LEAN-PROOF-VISUALIZATION-REPORT.md`.
- **H. Further examples**: the material on `Expr.lean` and the Additional files (`fun_induction`, strong induction, `obtain`/`refine`, "motive is not type correct"). It is too advanced for the main body but worth keeping.

"Finding and structuring proofs" (test first, generalise, use lemmas) works best spread across sections 5–7, with each point made where it first arises. Its `Expr.lean` examples go in Appendix H.

## 4. Smaller issues to fix along the way

- Line 54 states the theorem as `2 * mySum x`; it should be `xs`.
- Line 59 has `my Sum`; it should be `mySum`.
- Line 48 links to "Appendix LINK", which should point to Appendix A once it exists.
- `Lean/lean-step-by-step.md` is an earlier copy of most of the NOTES. Retire it, or merge anything unique into the appendices, so there is one source.
- Lecture 2's examples rely on screenshots that the companion doesn't have yet. Add the failing `rev_rev` without `generalizing`, the `assoc` termination error, and the editor's "checked" ticks.
- QuickCheck is assumed in places; point readers to the book's Chapter 9 treatment.

## 5. Suggested order of work

1. Fix the small issues and write the overview paragraph.
2. Write sections 5–7 from the Lecture 2 slides and the transcript. These are the core, and the material already exists.
3. Write sections 8–9, moving the NOTES content on Curry–Howard, totality and laziness into prose.
4. Build Appendices A and D (the most-needed reference material), then the rest.
5. Write sections 10–11, delete the NOTES section and `lean-step-by-step.md`, and regenerate the PDF.
