# Writing proofs in Lean

The earlier sections followed the book's proofs, one at a time. This section is about writing proofs of your own: how a Lean proof proceeds, how to find one, what the automatic tactics do and don't do, and some facts about propositions, Booleans and equality that come up again and again. Many of the points have appeared already, and the section brings them together.

## Goals and hypotheses

At every point in a proof there is a list of hypotheses, the facts that can be used, and a goal, the fact to be proved: in the InfoView, the hypotheses come first and the goal follows `⊢`. Most tactics work *backwards*, from the goal: they replace it by one or more goals that are simpler to prove. `induction` and `cases` replace a goal by one goal for each case, `funext` replaces an equation between functions by an equation between their values, and `intro` turns a goal `p → q` into the goal `q` with `p` as a new hypothesis. Other tactics work *forwards*, from the hypotheses: `have` proves a new fact and adds it to the hypotheses, and `simp … at h` simplifies the hypothesis `h`. [`Logic.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/Logic.lean) proves that implication is transitive by working backwards with `apply`. This version uses both directions:

```lean
theorem imp_trans (p q r : Prop) : (p → q) → (q → r) → (p → r) := by
  intro hpq hqr hp
  have hq : q := hpq hp
  exact hqr hq
```

`intro` works backwards, taking the three assumptions as hypotheses and leaving the goal `r`. `have` works forwards, applying `hpq` to `hp` to get a proof of `q`, and `exact` finishes, applying `hqr` to it.

**Reading the InfoView.** When there is more than one goal, the InfoView lists them all, each with a *case tag* that names it: `case nil` and `case cons` after `induction` on a list, `case isTrue` and `case isFalse` after `split` on an `if`. The first goal is the one that the next tactic works on. Some names in the hypotheses may be marked with `✝`. These are *inaccessible* names, which Lean made up because the proof didn't give names of its own, and the proof can't refer to them. After plain `induction xs`, without `with`, the step case is

```text
case cons
head✝ : Int
tail✝ : List Int
tail_ih✝ : mySum (doubleAll tail✝) = 2 * mySum tail✝
⊢ mySum (doubleAll (head✝ :: tail✝)) = 2 * mySum (head✝ :: tail✝)
```

To use them, give them names: in the `with` form, `| cons x xs hyp =>`, as everywhere in this companion, or with the tactic `rename_i x xs hyp`, which names the inaccessible variables in the order in which they appear.

**Working top-down.** It is rarely possible to write a proof from start to finish. Instead, set out its structure and leave the gaps as `sorry`, then fill them in one at a time, checking the goal of each gap in the InfoView, as in [Developing proofs step by step](step-by-step.md). For a proof with many cases, a final alternative `| _ => sorry` covers every case not yet written, so the cases can be done one by one:

```lean
example (xs : List Int) : mySum (doubleAll xs) = 2 * mySum xs := by
  induction xs with
  | nil => simp [mySum, doubleAll]
  | _ => sorry
```

A `sorry` on its own line after the alternatives does not work: Lean reports that the alternative `cons` has not been provided.

**Reading "unsolved goals".** When the tactics run out before the proof is finished, Lean reports the goals that are left, with their hypotheses. Leave `omega` out of `sum_doubleAll` and the error is

```text
error: unsolved goals
case cons
x : Int
xs : List Int
hyp : mySum (doubleAll xs) = 2 * mySum xs
⊢ 2 * x + mySum (doubleAll xs) = 2 * (x + mySum xs)
```

This is often the most useful message Lean gives. It shows exactly what is still to be proved, here a fact of arithmetic that follows from `hyp`, and so suggests what the next step should be.

## Finding a proof

The advice the book gives about finding proofs applies just as well in Lean.

- **Test before proving.** The book uses QuickCheck to check a property before trying to prove it (see [Testing and proof](../9.md#testing-and-proof) in Chapter 9), since there is no point trying to prove something false. In Lean, `#eval` can test a property on as many examples as you care to write:

  ```lean
  #eval [[], [1], [1, 2, 3], [-4, 5, 0]].all
    (fun xs => mySum (doubleAll xs) == 2 * mySum xs)   -- true
  ```

  There are also property-testing libraries for Lean that work like QuickCheck, such as Plausible.
- **Find the proof on paper first**, in the book's style: write out `(base)`, `(ind)` and `(hyp)`, and simplify each side. Then translate it into Lean. If you know which definitions and which facts each step needs, you know what to give to `simp`.
- **Use lemmas.** When a proof gets stuck on a fact that is true but not obvious, prove the fact separately, as a lemma, and use it. This is how `reverse_append` used `append_nil` and `append_assoc` in [Chapter 9](chapter9.md#reverse-and--using-lemmas). Lemmas are to proofs what auxiliary functions are to programs.
- **Generalise.** When the induction hypothesis is too weak to finish the proof, prove a more general statement, as `shunt_shunt_nil` did for `rev_rev` in [Chapter 9](chapter9.md#generalizing-the-proof-goal). This is the proof counterpart of generalising a function, as when `rev` is defined using `shunt`, which has an extra argument, the accumulator.
- **Look in the library.** Lean's library contains a great many facts about its own types and functions. The functions in this project are its own, `myMap` and the rest, so library facts about `List.map` don't apply to them. But facts about numbers, and about Lean's own types such as `Option`, do, as `Int.mul_zero` did for `sum_doubleAll` and `Functor.map_map` did in Chapter 17. `exact?` searches the library for a fact that closes the goal: on the goal `(xs.filter p).length ≤ xs.length` it suggests `exact List.length_filter_le p xs`. Library names follow conventions that make them possible to guess: a name starts with the namespace of the main type or function, and then describes the statement, so `List.length_filter_le` says that the length of a filtered list is less than or equal to the length of the list, and `Nat.lt_succ_iff` that `a < b + 1` if and only if `a ≤ b`.

## Automation

Most of the proofs in this companion are finished by a few automatic tactics. It helps to know what each one does, and what it doesn't.

- **`simp`** rewrites the goal with equations, left to right, again and again, until none of them applies. `simp [f]` uses the defining equations of `f`, which Lean names `f.eq_1`, `f.eq_2` and so on: these are the book's `(f.1)`, `(f.2)`, and they are the main link between the book's proofs and the Lean ones. Plain `simp` also uses a large collection of library lemmas, marked for its use, while `simp only [f]` uses only the equations given. To see what `simp` actually used, write `simp?`, and it suggests the equivalent `simp only`. In the base case of `sum_doubleAll`, it suggests

  ```text
  simp only [doubleAll, mySum, Int.mul_zero]
  ```

  where `Int.mul_zero`, the fact that `a * 0 = 0`, comes from the library.
- **`omega`** proves facts of *linear* arithmetic over `Int` and `Nat`: equations and inequalities built from variables, constants, `+`, `-` and multiplication by constants. It uses the hypotheses as well as the goal, and it treats anything else, such as `mySum xs`, as an unknown number. This is how it can finish the goal above using `hyp`. It is needed because `simp` doesn't do this kind of arithmetic: on `2 * (a + b) = 2 * a + 2 * b`, `simp` makes no progress. But `omega` can't do non-linear arithmetic, such as `(a + b) * (a + b) = a * a + 2 * a * b + b * b`.
- **`decide`** proves a proposition by computing whether it is true, as in `2 + 2 ≠ 5` or `myLength [1, 2, 3] = 3`. It works only when there are no variables, so that there is something to compute.
- **`grind`** combines many kinds of reasoning, in the style of the automatic provers called SMT solvers: it assumes that the goal is false and looks for a contradiction. It can prove equations in arithmetic, including non-linear ones such as the one `omega` can't do, though its reasoning about inequalities is linear only. It can also use definitions it is given, so `grind [mySum, doubleAll]` proves both cases of `sum_doubleAll`. It is powerful, but when it fails, it is harder to see why than with `simp`. It is used in [`AdditionalChapter14.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/AdditionalChapter14.lean).

### Recipes and chains of equations

Automation makes proofs short, but it hides the steps. The book's proof of `sum_doubleAll` simplifies each side of the induction step in a chain of equations, each justified by a definition or the hypothesis, until the two sides meet. The Lean proof is `simp` and `omega`. Both are correct, but only the book's shows *why* the result holds.

Lean can also write proofs the book's way, using `calc` for chains of equations. This version is `sum_doubleAll_book` in [`Chapter9.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/Chapter9.lean):

```lean
theorem sum_doubleAll_book (xs : List Int) :
    mySum (doubleAll xs) = 2 * mySum xs := by
  induction xs with
  | nil =>
    have lhs : mySum (doubleAll []) = 0 :=
      calc mySum (doubleAll [])
          = mySum [] := by rw [doubleAll.eq_1]
        _ = 0        := by rw [mySum.eq_1]
    have rhs : 2 * mySum [] = 0 :=
      calc 2 * mySum []
          = 2 * 0 := by rw [mySum.eq_1]
        _ = 0     := by omega
    rw [lhs, rhs]
  | cons x xs hyp =>
    have lhs : mySum (doubleAll (x :: xs)) = 2 * x + 2 * mySum xs :=
      calc mySum (doubleAll (x :: xs))
          = mySum (2 * x :: doubleAll xs) := by rw [doubleAll.eq_2]
        _ = 2 * x + mySum (doubleAll xs)  := by rw [mySum.eq_2]
        _ = 2 * x + 2 * mySum xs          := by rw [hyp]
    have rhs : 2 * mySum (x :: xs) = 2 * x + 2 * mySum xs :=
      calc 2 * mySum (x :: xs)
          = 2 * (x + mySum xs)   := by rw [mySum.eq_2]
        _ = 2 * x + 2 * mySum xs := by omega
    rw [lhs, rhs]
```

A `calc` block starts with an expression, and each line after it gives the next expression in the chain, after `_ =`, and a proof that it equals the one before, after `:=`. Here each step is a single rewrite: with a defining equation, so that `rw [mySum.eq_2]` is the book's "by (sum.2)"; with the hypothesis `hyp`; or by `omega`, the book's "by arithmetic". In each case, `have` names the chain for each side, `lhs` and `rhs`, and `rw [lhs, rhs]` brings the two sides together, as the book does when it observes that the two chains end at the same expression. Lean checks every step, and every expression in the chain.

The `calc` proof is several times longer than the `simp` one, and every expression in it has to be typed out. It is worth writing a proof this way when it is the steps that matter: to understand a proof that `simp` finishes without explanation, or to present a proof to a reader. For getting proofs done, the short recipe is the practical choice.

## Propositions, Booleans and equality

Lean distinguishes between two kinds of truth value, and the difference shows up in goals.

- **`Prop` and `Bool`.** `x = y` is a proposition, of type `Prop`, the kind of thing that theorems state and proofs prove. `x == y` is a Boolean, of type `Bool`, computed by the type's equality test, as in Haskell. When a `Bool` `b` is used where a proposition is expected, as in a theorem or an `if`, Lean reads it as `b = true`. `simp` turns `(x == y) = true` into `x = y`, so after simplification, tests written with `==` usually appear in goals as `=`:

  ```lean
  example (x y : Nat) (h : (x == y) = true) : x = y := by
    simp at h
    exact h
  ```

  This depends on `==` agreeing with `=`, which is true for the standard types. For a type of your own, `deriving DecidableEq` gives an equality test that agrees with `=`.
- **`rfl`** proves an equation whose two sides are the same, and also one whose two sides compute to the same value. `myLength [1, 2, 3] = 3` is proved by `rfl`, since the left-hand side computes to `3`. So was the base case of `append_nil`, in [Chapter 9](chapter9.md#reverse-and--using-lemmas): `[] +++ []` computes to `[]` by the first equation of `+++`.
- **Constructors.** Values built with different constructors of an `inductive` type are never equal: `[]` is never `x :: xs`, and `undef` is never `cons x xs`. And a constructor is *injective*: if `x :: xs = y :: ys`, then `x = y` and `xs = ys`. `simp` knows both facts. On a hypothesis `h : x :: xs = y :: ys`, `simp at h` gives `h : x = y ∧ xs = ys`, and on an equation between different constructors it gives `False`, which is how `reverse_append_fails` was finished in [Chapter 17](chapter17.md#reverse-and--a-result-that-fails).

## What's new: writing proofs

- **`have`** works forwards, adding a new fact to the hypotheses.
- **`| _ => sorry`** covers all the cases not yet written in an `induction` or `cases`.
- **`simp?`** shows which equations and lemmas `simp` used.
- **`decide`** proves a proposition with no variables by computing it.
- **`grind`** combines many kinds of automatic reasoning.
- **`calc`** writes a proof as a chain of equations, like the book's, and **`f.eq_1`, `f.eq_2`, …** are the defining equations of `f`.

