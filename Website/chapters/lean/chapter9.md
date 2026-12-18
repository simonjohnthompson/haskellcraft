# Proofs about lists: Chapter 9

The rest of Chapter 9 of the book contains three more proofs by structural induction. Each one adds something new. The first is a straightforward induction about `length` and `++`. The second, about `reverse`, can't be finished without two lemmas. The third, about an efficient `reverse`, can't be done at all until the statement is generalised. We take them in turn: first the proof as the book gives it, then the Lean version, and then what is new in it. The Lean code is in [`Chapter9.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/Chapter9.lean).

## `length` and `++`

The book [proves](../9.md#furtherIndPrfs) that the length of a join is the sum of the lengths:

```haskell
length (xs ++ ys) = length xs + length ys  -- (length.4)
```

by induction over `xs`, the argument that `++` recurses on, leaving `ys` arbitrary throughout. The induction step is proved using the definitions, specifically `(++.2)` and then `(length.2)`, the induction hypothesis and some simple arithmetic.

In Lean we first need the two functions. Lean has its own `length` and `++`, but we define our own, so that the proofs use the book's equations and not lemmas from Lean's library:

```lean
def myLength : List α → Nat
  | []      => 0                 -- (length.1)
  | _ :: zs => 1 + myLength zs   -- (length.2)

def myAppend : List α → List α → List α
  | [],      zs => zs                  -- (++.1)
  | w :: ws, zs => w :: myAppend ws zs -- (++.2)

infixr:65 " +++ " => myAppend
```

There are three new things here:

- `α` is a type variable, like `a` in Haskell. These functions work over lists of any type. Typing `\a` in the editor gives `α`.
- `myAppend` pattern matches on two arguments at once, and the patterns for the two arguments are separated by a comma. The `_` in `myLength` is a wildcard, as in Haskell.
- The `infixr` line makes `+++` an infix operator standing for `myAppend`, associating to the right, with precedence 65. We can then write `xs +++ ys`, much as the book writes `xs ++ ys`.

The theorem and its proof follow exactly the pattern of `sum_doubleAll`:

```lean
theorem length_append (xs ys : List α) :
    myLength (xs +++ ys) = myLength xs + myLength ys := by
  induction xs with
  | nil => simp [myLength, myAppend]
  | cons x xs hyp =>
      simp only [myLength, myAppend]
      omega
```

`induction xs` makes the same choice as the book: the induction is over `xs`, and `ys` stays fixed. After `simp only [myLength, myAppend]` in the `cons` case, the InfoView shows

```text
hyp : myLength (xs +++ ys) = myLength xs + myLength ys
⊢ 1 + myLength (xs +++ ys) = 1 + myLength xs + myLength ys
```

which is the point the book reaches just before it uses `(hyp)`. `omega` finishes the proof, using `hyp` as one of its facts.

The one new tactic is `simp only`. Plain `simp` uses the equations it is given *and* a large collection of lemmas from Lean's library; `simp only` uses just the equations listed. Here that is all we need, and it makes the step match the book's more closely: the goal above comes from `(++.2)` and `(length.2)`, and from nothing else.

## `reverse` and `++`: using lemmas

The [second example](../9.md#furtherIndPrfs) is

```haskell
reverse (xs ++ ys) = reverse ys ++ reverse xs  -- (reverse++)
```

with `reverse` defined by

```haskell
reverse []     = []                 -- (reverse.1)
reverse (z:zs) = reverse zs ++ [z]  -- (reverse.2)
```

In the book, both parts of the proof get stuck. In the base case, the two sides simplify to `reverse ys` and `reverse ys ++ []`, and these can only be shown equal using

```haskell
xs ++ [] = xs                         -- (++.3)
```

In the induction step, the two sides become `(reverse ys ++ reverse xs) ++ [x]` and `reverse ys ++ (reverse xs ++ [x])`, which are equal only because `++` is associative:

```haskell
xs ++ (ys ++ zs) = (xs ++ ys) ++ zs  -- (++.4)
```

Lean gets stuck in the same places. If we try the proof using only the definitions,

```lean
theorem reverse_append (xs ys : List α) :
    myReverse (xs +++ ys) = myReverse ys +++ myReverse xs := by
  induction xs with
  | nil => simp [myAppend, myReverse]
  | cons x xs hyp => simp [myAppend, myReverse, hyp]
```

then Lean reports an error on each case, "unsolved goals", together with the goal that `simp` couldn't finish. In the `nil` case it is

```text
⊢ myReverse ys = myReverse ys +++ []
```

and in the `cons` case it is

```text
⊢ (myReverse ys +++ myReverse xs) +++ [x] =
  myReverse ys +++ myReverse xs +++ [x]
```

These are exactly the book's two sticking points. Because `+++` was declared with `infixr`, Lean prints `a +++ b +++ c` for `a +++ (b +++ c)`, so the brackets are only shown on the left-hand side, where they are needed. Reading "unsolved goals" this way is a skill worth practising: the message is not just a failure, but a statement of what remains to be proved.

The book leaves `(++.3)` and `(++.4)` as exercises. In Lean we have to prove them before we can use them, and both are simple inductions:

```lean
-- (++.3)
theorem append_nil (xs : List α) : xs +++ ([] : List α) = xs := by
  induction xs with
  | nil => rfl
  | cons x xs hyp => simp [myAppend, hyp]

-- (++.4)
theorem append_assoc (xs ys zs : List α) :
    xs +++ (ys +++ zs) = (xs +++ ys) +++ zs := by
  induction xs with
  | nil => rfl
  | cons x xs hyp => simp [myAppend, hyp]
```

Two things are new here:

- `rfl` (for *reflexivity*) proves an equation whose two sides compute to the same value. In the base case of `append_nil`, `[] +++ []` computes to `[]` by `(++.1)`, so there is nothing left to do.
- `hyp` appears in the list given to `simp`. The induction hypothesis is an equation, just like a defining equation, so `simp` can rewrite with it. In `sum_doubleAll` and `length_append` it was `omega` that used the hypothesis; here `simp` does, because no arithmetic is involved.

(The type annotation in `([] : List α)` says which type of empty list is meant. Lean could work this out from `xs`, so here the annotation only makes the statement explicit.)

With the two lemmas proved, the main proof goes through. Theorems already proved can be given to `simp` in just the same way as definitions:

```lean
theorem reverse_append (xs ys : List α) :
    myReverse (xs +++ ys) = myReverse ys +++ myReverse xs := by
  induction xs with
  | nil => simp [myAppend, myReverse, append_nil]
  | cons x xs hyp => simp [myAppend, myReverse, hyp, ← append_assoc]
```

The arrow `←` (typed `\l`) in `← append_assoc` tells `simp` to use the equation from right to left, rewriting `(xs +++ ys) +++ zs` into `xs +++ (ys +++ zs)`. That is the direction needed to make the left-hand side of the stuck goal above match its right-hand side.

As the book says, this is how larger proofs are built: we prove lemmas, just as we write auxiliary functions when programming, and then use them. In Lean, the lemmas become part of a library that any later proof can name.

## Generalizing the proof goal

The [last section of the chapter](../9.md#genPrf) looks at a more efficient way of reversing a list, by moving the elements of one list onto another one at a time:

```lean
def shunt : List α → List α → List α
  | [],      ys => ys                 -- (shunt.1)
  | x :: xs, ys => shunt xs (x :: ys) -- (shunt.2)

def rev (xs : List α) : List α := shunt xs []  -- (rev.1)
```

The second argument of `shunt` is an *accumulator*: it collects the result as the recursion goes along. `rev` is not recursive itself; it just calls `shunt` with an empty accumulator. Note that the definition of `rev` uses `:=`, since it doesn't pattern match.

We would like to prove that reversing twice gives back the original list, `rev (rev xs) = xs`. Following the book, the proof is developed through a sequence of attempts, and Lean shows why each of the first two fails.

**First attempt.** A direct induction on `xs`:

```lean
theorem rev_rev (xs : List α) : rev (rev xs) = xs := by
  induction xs with
  | nil => rfl
  | cons x xs hyp => simp [rev, shunt]
```

The base case is fine, but the induction step is left as

```text
hyp : rev (rev xs) = xs
⊢ shunt (shunt xs [x]) [] = x :: xs
```

which is where the book gets to as well. The hypothesis is about `rev`, while the goal is about `shunt` with an accumulator `[x]`, so the hypothesis is no help. The problem is that `rev` is not the function defined by recursion; `shunt` is. So, as the book does, we generalise the statement to one about `shunt`:

```haskell
shunt (shunt xs ys) [] = shunt ys xs
```

Taking `ys` to be `[]` gives `rev (rev xs) = xs` back again.

**Second attempt.** Induction on `xs` for the generalised statement:

```lean
theorem shunt_shunt_nil (xs zs : List α) :
    shunt (shunt xs zs) [] = shunt zs xs := by
  induction xs with
  | nil => simp [shunt]
  | cons x xs hyp => simp [shunt, hyp]
```

Again the base case works, and the induction step is left as

```text
zs : List α
hyp : shunt (shunt xs zs) [] = shunt zs xs
⊢ shunt (shunt xs (x :: zs)) [] = shunt zs (x :: xs)
```

The goal is about the accumulator `x :: zs`, but the hypothesis is only about `zs`. Lean adds a warning that `hyp` was not used, which is another sign that the hypothesis is the wrong one.

**The successful proof.** What we need, as the book explains, is a hypothesis that holds for *every* value of the accumulator, so that it can be used with `x :: zs`. In the book, this means proving

```haskell
∀zs (shunt (shunt xs zs) [] = shunt zs xs)
```

by induction on `xs`. In Lean it takes just two words, `generalizing zs`:

```lean
theorem shunt_shunt_nil (xs zs : List α) :
    shunt (shunt xs zs) [] = shunt zs xs := by
  induction xs generalizing zs with
  | nil => simp [shunt]
  | cons x xs hyp => simp [shunt, hyp]
```

The InfoView shows the difference. At the start of the `cons` case we now have

```text
hyp : ∀ (zs : List α),
  shunt (shunt xs zs) [] = shunt zs xs
zs : List α
⊢ shunt (shunt (x :: xs) zs) [] = shunt zs (x :: xs)
```

The hypothesis begins with `∀ (zs : List α)`, so it holds for every `zs`, just like the book's `(hyp)`. When `simp` has used `(shunt.2)` to rewrite the goal to `shunt (shunt xs (x :: zs)) [] = …`, it can use `hyp` with `x :: zs` in place of `zs`, and then `(shunt.2)` once more finishes the proof.

The theorem we wanted now needs no induction at all. It is the lemma with `[]` for the accumulator:

```lean
theorem rev_rev (xs : List α) : rev (rev xs) = xs := by
  simp [rev, shunt_shunt_nil, shunt]
```

This example shows something about tactic proofs that is easy to miss. The final proof of `shunt_shunt_nil` is shorter than the proof of `sum_doubleAll`, but it is the harder of the two: the difficulty is hidden in `generalizing zs`, which strengthens the induction hypothesis just as the book's `∀zs (…)` does. A short recipe can stand for a substantial proof.

## What's new in Chapter 9

- **`simp only [...]`** simplifies using just the equations listed.
- **`rfl`** proves an equation whose two sides compute to the same value.
- **Rewriting with the hypothesis:** `simp [..., hyp]` uses the induction hypothesis as an equation.
- **Lemmas:** a theorem already proved can be given to `simp`, and `← name` uses it from right to left.
- **`induction xs generalizing zs`** gives an induction hypothesis that holds for every `zs`.
- **Reading "unsolved goals":** when a proof fails, the error shows what is left to prove.

More results about lists, including proofs of some of the book's exercises, are in [`AdditionalChapter9.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/AdditionalChapter9.lean).

