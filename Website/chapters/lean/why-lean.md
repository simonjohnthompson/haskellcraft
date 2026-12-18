# Why Lean works this way

In the last three sections, Lean has behaved differently from Haskell in two ways. It has refused a definition that Haskell accepts, as with `assoc`. And it has dropped the conditions that the book puts on its results, "for all finite lists" and "for all defined values". Both come from the same source: in Lean, a proof is a program. This section explains what that means, and why it forces every Lean function to be total.

## Proofs are programs

In its section on [a little logic](../9.md#assumptions-in-proofs), the book explains implication with an example. If we assume that petrol costs 27p a litre, then we can prove that 4 litres cost £1.08:

```text
1 litre costs 27p  ⇒  4 litres cost £1.08
```

This doesn't tell us what 4 litres cost, only what follows if the assumption holds. To use it, we need evidence for the assumption, such as a receipt showing that petrol was bought at 27p a litre; the arithmetic then turns that evidence into evidence that 4 litres cost £1.08. The book then gives another way to see it: a proof of `A ⇒ B` is a *process* for turning a proof of `A` into a proof of `B`.

In Lean this is meant literally. A proposition is a type, and a proof of it is a value of that type. A proof of `A → B` (Lean writes `→` for both implication and function types) is a function from proofs of `A` to proofs of `B`. So using an implication means applying a function:

```lean
theorem mp (p q : Prop) (hpq : p → q) (hp : p) : q := hpq hp
```

`Prop` is the type of propositions. Given a proof `hpq` of `p → q` and a proof `hp` of `p`, the proof of `q` is `hpq hp`: the function `hpq` applied to `hp`. The name `mp` is short for *modus ponens*, the traditional name for this rule of logic: from `A ⇒ B` and `A`, conclude `B`. Under Curry–Howard, modus ponens is function application.

A proof of a conjunction `p ∧ q` is a pair of proofs, one of `p` and one of `q`. Here is a proof that `∧` is commutative, written directly as a program:

```lean
theorem and_swap' (p q : Prop) : p ∧ q → q ∧ p :=
  fun ⟨hp, hq⟩ => ⟨hq, hp⟩
```

This is the function that swaps the two parts of a pair. (`⟨…⟩` builds a pair, or takes one apart in a pattern.) The same theorem can be proved with tactics:

```lean
theorem and_swap (p q : Prop) : p ∧ q → q ∧ p := by
  intro ⟨hp, hq⟩
  exact ⟨hq, hp⟩
```

`intro` assumes the left-hand side of the implication, taking the pair apart as it does so, and `exact` gives the proof of the right-hand side. The tactics are a recipe for building the program, and `#print and_swap` shows the program they build:

```text
theorem and_swap : ∀ (p q : Prop), p ∧ q → q ∧ p :=
fun p q h =>
  match h with
  | ⟨hp, hq⟩ => ⟨hq, hp⟩
```

This is the same function as before. Every tactic proof in this companion builds a program in this way, though most of those programs are much larger.

The file [`Logic.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/Logic.lean) has more examples like these, covering `∧`, `∨`, `¬`, `↔`, `∀` and `∃`, each proved with tactics and some also as programs. It ends each topic with exercises, for practice with the logic that the other files use without saying so.

This link between logic and programming is called the *Curry–Howard correspondence*, or *propositions as types*:

| Logic | Programming |
|---|---|
| Proposition | Type |
| Proof | Program: a value of the type |
| Implication `A → B` | Function type `A → B` |
| Conjunction `A ∧ B` | Pair type `A × B` |
| Disjunction `A ∨ B` | Sum type, Haskell's `Either A B` |
| For all `∀ x, P x` | Dependent function type `(x : α) → P x` |
| Proof by induction | Definition by recursion |
| Checking a proof | Type checking |

The disjunction row works in the same way as the others. A value of `Either A B` is either `Left a`, with `a` a value of `A`, or `Right b`, with `b` a value of `B`. In the same way, a proof of `A ∨ B` is either a proof of `A` or a proof of `B`, and it records which.

Some rows of the table have come up already:

- **For all.** The theorem `sum_doubleAll` has a parameter `(xs : List Int)`, so its proof is a function. Given any list `xs`, it returns a proof of `mySum (doubleAll xs) = 2 * mySum xs` for that `xs`. This is why a theorem can be applied to arguments, as in `map_comp f g xs` in Chapter 11. The type is *dependent* because the type of the result, the equation, depends on the value of the argument `xs`.
- **Induction.** A proof by induction is a recursive function. The induction hypothesis is the recursive call: in the `cons` case, `hyp` is the proof for the tail `xs`, which the function gets by calling itself on `xs`. That is why the book can say that induction isn't circular: building the proof for `[1,2,3]` calls on the proof for `[2,3]`, which calls on the proof for `[3]`, and so on down to `[]`.
- **Checking.** When Lean checks a proof, it checks that a program has the type it claims to have, just as a Haskell compiler checks a program's types. When the check succeeds, the editor shows a green tick beside the line.

## Every function must be total

What happens if a program loops? In Haskell, a definition like

```haskell
loop :: a
loop = loop
```

is accepted, and `loop` has every type. Evaluating it never finishes. If Lean accepted the same definition, then under Curry–Howard `loop` would be a proof of every proposition, including `False`, the proposition with no proofs. So Lean rejects it:

```lean
theorem loop : False := loop
```

```text
fail to show termination for
  loop
with errors
failed to infer structural recursion:
no parameters suitable for structural recursion

well-founded recursion cannot be used, `loop` does not take any (non-fixed) arguments
```

For proofs to be trustworthy, every function in Lean has to be *total*. That means two things:

- A function must be defined on every input: every case is covered. If a definition by pattern matching misses a case, as `| x :: _ => x` does for a function on lists, Lean reports `Missing cases: []`.
- Every recursion must terminate. Lean accepts structural recursion, on a part of the input, without further argument. Other recursion needs an argument why it terminates, as `termination_by` gave for `assoc` in Chapter 14.

In Haskell, the [definedness and termination](../9.md#definedness-and-termination) section of Chapter 9 gives an example of a function that doesn't terminate on some of its inputs:

```haskell
fact :: Integer -> Integer
fact n
  | n==0        = 1
  | otherwise   = n * fact (n-1)
```

On a negative argument the recursion never stops: `fact (-2)` calls `fact (-3)`, which calls `fact (-4)`, and so on. The book's point is that the value of `fact (-2)` is undefined, so even a law as simple as `0 * e = 0` fails when `e` is `fact (-2)`. This is why the book's results are stated "for all defined values". Under Curry–Howard there is a further problem: `fact (-2)` is not a value of type `Integer` at all, so it can't be read as a proof of anything. Lean rejects the same definition:

```lean
def fact (n : Int) : Int :=
  if n == 0 then 1 else n * fact (n - 1)
```

The error ends with the goal that Lean couldn't prove:

```text
n : Int
h✝ : ¬(n == 0) = true
⊢ sizeOf (n - 1) < sizeOf n
```

No proof is possible here, since `fact` really doesn't terminate on negative numbers. The fix is to change the test from `n == 0` to `n ≤ 0`, so that `fact` gives `1` on every argument that is not positive. That is not enough on its own, because Lean still can't see why the recursion stops. We also say what decreases, as we did for `assoc`:

```lean
def fact (n : Int) : Int :=
  if n ≤ 0 then 1 else n * fact (n - 1)
termination_by n.toNat
```

`n.toNat` is `n` as a natural number, with negative numbers going to `0`. On each recursive call `n` is positive, so `(n - 1).toNat` is smaller than `n.toNat`, and Lean proves this by itself, with no `decreasing_by`. Now `#eval fact (-2)` gives `1`, and `0 * fact n = 0` holds for every `n`, with no condition about definedness: `simp` proves it. (Defining `fact` on `Nat`, the natural numbers, would also work, with structural recursion.)

Lean has one way out. A function declared with `partial def` doesn't have to be shown to terminate:

```lean
partial def pfact (n : Int) : Int :=
  if n == 0 then 1 else n * pfact (n - 1)

#eval pfact 5    -- 120
```

`pfact` runs, but nothing can be proved about it: Lean treats it as a constant whose definition it can't see. `simp [pfact]` makes no progress on `pfact 0 = 1`, and `unfold pfact` fails. Nor can `partial def` be used to prove `False`. Lean only accepts a `partial def` when it can show that the result type has a value, which `False` doesn't.

This is the price of totality. Some definitions need an argument for why they terminate, and a function Lean can't see to terminate can be run but not reasoned about. In return, every Lean value is defined, and every value of an `inductive` type is finite. This is why the conditions "for all finite" and "for all defined" disappeared from the theorems in the last three sections. Those theorems are about finite, defined values in the book too, so they carry over to Lean directly. The next section looks at Chapter 17, where the book's proofs are about lazy evaluation and about lists that are partial or infinite, and these have to be modelled explicitly in Lean.

## What's new: proofs as programs and totality

- **Propositions are types, and proofs are programs**: the Curry–Howard correspondence.
- **`Prop`** is the type of propositions. **`→`** is both implication and the function type, and **`⟨…⟩`** builds or takes apart a pair, such as a proof of `p ∧ q`.
- **`intro`** assumes the left-hand side of an implication.
- **`#print`** shows a definition, including the program that a tactic proof builds.
- **Totality**: Lean rejects a definition that misses a case or that it can't see to terminate.
- **`partial def`** defines a function that can be run with `#eval`, but not reasoned about.

