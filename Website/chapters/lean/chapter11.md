# Proofs about higher-order functions: Chapter 11

Section 11.6 of the book, [Verification and general functions](../11.md#verifGen), brings in two new ideas. The first is that functions themselves can be proved equal, and not just their values at particular arguments. The second is that theorems about general functions such as `map`, `filter` and `foldr` hold for every function they are applied to, so that one proof covers a whole family of special cases. The Lean code is in [`Chapter11.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/Chapter11.lean), which builds on `Chapter9.lean`.

## Composition and extensionality

As before, we define our own versions of the functions involved, rather than using Lean's, so that the proofs use the book's equations:

```lean
def myId (x : α) : α := x

def comp (f : β → γ) (g : α → β) : α → γ :=
  fun x => f (g x)                         -- (comp.1)

infixr:90 " ∘' " => comp
```

`fun x => f (g x)` is a lambda expression, Haskell's `\x -> f (g x)`. The infix operator `∘'` stands for our composition; Lean's own is written `∘` (typed `\circ`), so we add a prime to tell them apart.

The book's first [function-level proof](../11.md#function-level-verification) shows that composing with the identity function changes nothing:

```haskell
f . id = f   -- (compId)
```

The two sides are functions, and the book shows they are equal by the *principle of extensionality*: two functions are equal if they have the same value at every argument. So it is enough to show that `(f . id) x = f x` for an arbitrary `x`. Lean's logic includes extensionality, and the tactic `funext x` applies it:

```lean
theorem comp_id (f : α → β) : f ∘' myId = f := by
  funext x
  simp [comp, myId]
```

After `funext x`, the goal is no longer an equation between functions, but between their values at `x`:

```text
x : α
⊢ (f ∘' myId) x = f x
```

and `simp` finishes it using the definitions, just as the book does in two steps.

With `comp_id` proved, the book's calculation that `iter 2 f` is `twice f` becomes a single line, which unfolds `iter` and `twice` and then uses `comp_id`:

```lean
theorem iter_two (f : α → α) : iter 2 f = twice f := by
  simp [iter, twice, comp_id]
```

(In `Chapter11.lean`, `iter` is defined over `Nat`, with the patterns `0` and `n + 1` in place of the book's guards on an `Integer`.)

## `map` and composition

Here is `map`:

```lean
def myMap (f : α → β) : List α → List β
  | []      => []                          -- (map.1)
  | x :: xs => f x :: myMap f xs           -- (map.2)
```

The function `f` is named before the colon, so it is a fixed parameter: the pattern matching after the colon is only on the list. The book [proves](../11.md#map-and-composition) that mapping a composition is the same as composing two maps,

```haskell
map (f . g) xs = (map f . map g) xs   -- (map.3)
```

by induction over `xs`, using the definitions of `map` and composition. In Lean:

```lean
theorem map_comp (f : β → γ) (g : α → β) (xs : List α) :
    myMap (f ∘' g) xs = (myMap f ∘' myMap g) xs := by
  induction xs with
  | nil => simp [myMap, comp]
  | cons x xs hyp => simp [myMap, comp, hyp]
```

This follows the pattern of the Chapter 9 proofs: `simp` uses the definitions of `map` and composition, and the induction hypothesis.

The book proves `(map.3)` for all finite lists, and leaves the equation between functions, `map (f . g) = map f . map g`, to Chapter 17, where infinite and partial lists are covered too. Every list in Lean is finite, so the equation between functions follows at once by extensionality:

```lean
theorem map_comp_fun (f : β → γ) (g : α → β) :
    myMap (f ∘' g) = myMap f ∘' myMap g := by
  funext xs
  exact map_comp f g xs
```

After `funext xs` the goal is exactly the statement of `map_comp` for `f`, `g` and `xs`. The tactic `exact` gives a proof of the goal directly, and the proof here is `map_comp f g xs`: the theorem `map_comp` *applied to* the arguments `f`, `g` and `xs`, just as a function is applied to arguments. That is no accident. A theorem with parameters, like `map_comp`, is a function that takes values for its parameters to a proof of the statement for those values.

## `map` and `filter`

The definition of `filter` uses `if … then … else` in place of the book's guards:

```lean
def myFilter (p : α → Bool) : List α → List α
  | []      => []                          -- (filter.1)
  | x :: xs =>
      if p x then x :: myFilter p xs       -- (filter.2)
      else myFilter p xs                   -- (filter.3)
```

The book [proves](../11.md#map-and-filter) that a `map` followed by a `filter` can be replaced by a `filter` followed by a `map`, which can be more efficient:

```haskell
(filter p . map f) xs = (map f . filter (p . f)) xs
```

The induction step needs two cases, depending on whether `p (f x)` is `True` or `False`, since `filter` behaves differently in each. Lean's proof makes the same split:

```lean
theorem filter_map (p : β → Bool) (f : α → β) (xs : List α) :
    (myFilter p ∘' myMap f) xs =
      (myMap f ∘' myFilter (p ∘' f)) xs := by
  induction xs with
  | nil => simp [myMap, myFilter, comp]
  | cons x xs hyp =>
      simp only [comp] at hyp
      cases h : p (f x) with
      | true  => simp [myMap, myFilter, comp, h, hyp]
      | false => simp [myMap, myFilter, comp, h, hyp]
```

`cases h : p (f x) with` splits the proof into the two possible values of `p (f x)`, `true` and `false`, and names the fact about which case we are in `h`. At the start of the `true` case the InfoView shows

```text
hyp : myFilter p (myMap f xs) =
  myMap f (myFilter (p ∘' f) xs)
h : p (f x) = true
⊢ (myFilter p ∘' myMap f) (x :: xs) =
  (myMap f ∘' myFilter (p ∘' f)) (x :: xs)
```

Giving `h` to `simp` lets it decide the `if` in `(filter.2)` and `(filter.3)`: with `h`, `simp` knows which branch to take.

The other new step is `simp only [comp] at hyp`. Adding `at hyp` makes `simp` work on the hypothesis `hyp`, not on the goal; here it unfolds the compositions in `hyp`, which is why the InfoView above shows `hyp` without any `∘'`. To see why this is needed, leave it out. `simp` then leaves this goal in each case:

```text
hyp : (myFilter p ∘' myMap f) xs =
  (myMap f ∘' myFilter (p ∘' f)) xs
⊢ myFilter p (myMap f xs) =
  myMap f (myFilter (p ∘' f) xs)
```

The goal is exactly `hyp` with the compositions unfolded. `simp` can't see this, because it rewrites with `hyp` only where the left-hand side of `hyp`, with its `∘'`, appears in the goal, and once `comp` has been unfolded it no longer does. Lean also warns that `hyp` was not used. Unfolding `comp` in `hyp` as well puts the two in the same form.

The two cases are proved by the same `simp`, so they can be combined:

```lean
      cases h : p (f x) <;> simp [myMap, myFilter, comp, h, hyp]
```

`t1 <;> t2` runs the tactic `t2` on every goal that `t1` produces.

## `map`, `reverse` and the `Picture` case study

In [this example](../11.md#map-reverse-and-the-picture-case-study) the book proves

```haskell
map f (reverse xs) = reverse (map f xs)  -- (map/reverse)
```

and uses it to show that flipping a picture horizontally and vertically, in either order, gives the same result. The book's proof uses another general property of `map`, which it says is "not hard to prove":

```haskell
map f (ys++zs) = map f ys ++ map f zs  -- (map++)
```

In Lean we prove it, by the usual induction, and then name it in `simp` in the proof of `(map/reverse)`:

```lean
theorem map_append (f : α → β) (ys zs : List α) :
    myMap f (ys +++ zs) = myMap f ys +++ myMap f zs := by
  induction ys with
  | nil => simp [myMap, myAppend]
  | cons w ws hyp => simp [myMap, myAppend, hyp]

theorem map_reverse (f : α → β) (xs : List α) :
    myMap f (myReverse xs) = myReverse (myMap f xs) := by
  induction xs with
  | nil => simp [myMap, myReverse]
  | cons x xs hyp => simp [myMap, myReverse, map_append, hyp]
```

The law about pictures is then a special case, with `myReverse` for `f`, and needs no induction of its own:

```lean
def flipH : List (List α) → List (List α) := myReverse

def flipV : List (List α) → List (List α) := myMap myReverse

theorem flipV_flipH (xs : List (List α)) :
    flipV (flipH xs) = flipH (flipV xs) := by
  simp [flipV, flipH, map_reverse]
```

As with `map_comp_fun`, `funext` turns this into the equation between functions, `flipV ∘' flipH = flipH ∘' flipV`.

## Libraries of theorems

The [last part of the section](../11.md#libraries-of-theorems) makes the point that these theorems form a library. Once we have proved results about `map`, `filter` and `foldr`, they can be used in proofs about any function defined with them, just as the functions themselves save us writing recursion. In Lean, this is literally what happens: `map_reverse` names `map_append`, and `flipV_flipH` names `map_reverse`.

The book's most general example is about `foldr`. If `f` is associative and `st` is an identity for `f`, then

```haskell
foldr f st (xs++ys) = f (foldr f st xs) (foldr f st ys)  -- (foldr.3)
```

Folding over a joined list can be done by folding over each half separately and combining the results, which is the idea behind splitting a computation between processors, as in MapReduce. In Lean the side conditions become hypotheses of the theorem, named `assoc` and `idl`:

```lean
theorem foldr_append (f : α → α → α) (st : α)
    (assoc : ∀ x y z, f x (f y z) = f (f x y) z)
    (idl : ∀ x, f st x = x)
    (xs ys : List α) :
    myFoldr f st (xs +++ ys) = f (myFoldr f st xs) (myFoldr f st ys)
```

Writing the proof in Lean showed that only half of the identity condition is needed: `st` has to be an identity on the left, `f st x = x`, but not on the right.

To use the theorem, we apply it to a particular function and starting value, and to proofs that they satisfy the conditions. For example, `sum (xs ++ ys) = sum xs + sum ys` follows by applying `foldr_append` to `(· + ·)`, `0`, and the library facts that integer addition is associative and that `0 + x = x`. The proofs are in [`AdditionalChapter11.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/AdditionalChapter11.lean), with the section's other exercises.

## What's new in Chapter 11

- **`fun x => …`** is a lambda expression, Haskell's `\x -> …`.
- **`funext x`** turns an equation between functions, `f = g`, into `f x = g x` for an arbitrary `x`: the principle of extensionality.
- **`simp … at hyp`** simplifies a hypothesis, rather than the goal.
- **`cases h : e with`** splits the proof on the possible values of `e`, naming the fact `h` in each case.
- **`t1 <;> t2`** runs `t2` on every goal that `t1` produces.
- **`exact`** gives the proof of the goal directly.
- **Theorems as functions:** a theorem can be applied to arguments, as in `map_comp f g xs`, to give the statement for those arguments.
- **Hypotheses of theorems:** conditions such as associativity become extra parameters of a theorem.

