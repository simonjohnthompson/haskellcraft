# Laziness and proof: Chapter 17

Lean evaluates strictly: the arguments of a function are evaluated before its body. Haskell is lazy: an argument is evaluated only when, and as far as, it is needed. For the proofs of Chapters 9, 11 and 14 this difference doesn't matter. All the functions are pure, so if two orders of evaluation both give a value, it is the same value, and every Lean function is total, so every order gives a value. That is why `simp` and `rw` can replace equals by equals anywhere in a term, without asking when that part of the term would be evaluated.

Laziness does matter in one way. Because Haskell evaluates only what it needs, its types contain values that Lean's types don't: partial lists such as `2:3:undef`, whose tail is undefined, and infinite lists such as `[1 ..]`. The section [Proof revisited](../17.md#lazyProof) of Chapter 17 looks at proofs about these lists. In Lean, every value of an `inductive` type is finite and defined, so these lists have to be *modelled*: we define new types to represent them. This section does that in detail for the finite and partial lists, and then gives an overview of the ways that infinite lists can be modelled. The Lean code for the first part is in [`Chapter17.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/Chapter17.lean).

## Finite and partial lists

The book calls the lists that are finite or partial *fp-lists*. To represent them in Lean, we add a third constructor to the type of lists, standing for a list whose remainder is undefined:

```lean
inductive PList (α : Type) where
  | nil   : PList α
  | undef : PList α
  | cons  : α → PList α → PList α
```

The book's partial list `2:3:undef` is `cons 2 (cons 3 undef)`. There is one simplification: the book's lists can also have undefined *elements*, as in `undef:[2,3]`, but the elements of a `PList` are always defined.

Because `PList` is an `inductive` type, Lean derives an induction principle for it, and it is just the one that the [book gives for fp-lists](../17.md#proof-by-structural-induction-fp-lists). There are two base cases, `P(nil)` and `P(undef)`, and the usual induction step, proving `P(cons x xs)` assuming `P(xs)`. So `induction xs` gives three cases instead of two.

The book's functions need one more equation each, saying what happens on `undef`. A function that pattern matches on its argument can't get any further when the argument is undefined, so its result is undefined too: these are the book's equations `(sum.u)`, `(doubleAll.u)` and so on. For `doubleAll` the result is a list, so the extra equation is `doubleAll undef = undef`:

```lean
def doubleAll : PList Int → PList Int
  | nil       => nil                      -- (doubleAll.1)
  | undef     => undef                    -- (doubleAll.u)
  | cons z zs => cons (2 * z) (doubleAll zs) -- (doubleAll.2)
```

For `sum`, the result is an integer, and `sum undef` is an undefined integer, which `Int` doesn't have. So we use `Option Int`, Lean's version of Haskell's `Maybe Int`, with `none` for the undefined integer and `some n` for the defined integer `n`:

```lean
def psum : PList Int → Option Int
  | nil       => some 0                   -- (sum.1)
  | undef     => none                     -- (sum.u)
  | cons x xs => (x + ·) <$> psum xs      -- (sum.2)
```

`<$>` is Haskell's `fmap` on `Maybe`: it applies a function to the value inside a `some`, and leaves `none` as it is. `(x + ·)` is the function that adds `x`, Haskell's section `(x +)`. Addition is strict, so if the sum of the tail is undefined, so is the whole sum. `#eval psum (cons 2 (cons 3 undef))` gives `none`, and `#eval psum (cons 2 (cons 3 nil))` gives `some 5`.

### `sum` and `doubleAll` for fp-lists

The book shows that `(sum-double)`, the first theorem of Chapter 9, holds for all fp-lists, not just finite ones. In Lean, `2 * sum xs` becomes `(2 * ·) <$> psum xs`, since multiplication is strict too:

```lean
theorem sum_doubleAll (xs : PList Int) :
    psum (doubleAll xs) = (2 * ·) <$> psum xs := by
  induction xs with
  | nil => simp [psum, doubleAll]
  | undef => simp [psum, doubleAll]
  | cons x xs hyp =>
      simp only [psum, doubleAll, hyp, Functor.map_map]
      congr 1
      funext y
      omega
```

The new case is `undef`, the book's `(sum-double.u)`:

```text
⊢ psum (doubleAll undef) = (fun x => 2 * x) <$> psum undef
```

Both sides are undefined, by `(doubleAll.u)` and `(sum.u)`, and `simp` finishes, since a function mapped over `none` gives `none`.

The `cons` case is the induction step from Chapter 9, but now the arithmetic is inside `<$>`. After `simp only`, which uses the definitions, the hypothesis, and the library fact `Functor.map_map` that mapping twice is mapping the composition, the goal is

```text
⊢ (fun a => 2 * x + 2 * a) <$> psum xs =
  (fun a => 2 * (x + a)) <$> psum xs
```

The two sides map different functions over the same `psum xs`, so it is enough to show that the functions are equal. `congr 1` does this: it reduces an equation between two applications of the same function to equations between their arguments, here between the two mapped functions. `funext y` then turns the equation between functions into an equation between their values at `y`, which `omega` proves:

```text
⊢ 2 * x + 2 * y = 2 * (x + y)
```

### `reverse` and `++`: a result that fails

Not every result about finite lists holds for fp-lists. The definitions of `++` and `reverse` get an `undef` equation each, and `++` pattern matches on its first argument, so `undef ++ ys` is `undef` whatever `ys` is:

```lean
def app : PList α → PList α → PList α
  | nil,       ys => ys                   -- (++.1)
  | undef,     _  => undef                -- (++.u)
  | cons x xs, ys => cons x (app xs ys)   -- (++.2)

def rev : PList α → PList α
  | nil       => nil                      -- (reverse.1)
  | undef     => undef                    -- (reverse.u)
  | cons x xs => app (rev xs) (single x)  -- (reverse.2)
```

Here `single x` is `cons x nil`, the list `[x]`. The book takes `xs` to be `undef` and `ys` to be `[2,3]` in `(reverse++)`. The left-hand side is undefined, but the right-hand side is the partial list `3:2:undef`. In Lean, each calculation is an `example`, a theorem without a name:

```lean
example : rev (app undef (cons 2 (cons 3 nil))) = undef := by
  simp [app, rev]

example : app (rev (cons 2 (cons 3 nil))) (rev undef) =
    cons 3 (cons 2 undef) := by
  simp [app, rev, single]
```

Then we can prove that `(reverse++)` does *not* hold for all fp-lists:

```lean
theorem reverse_append_fails :
    ¬ ∀ xs ys : PList Int, rev (app xs ys) = app (rev ys) (rev xs) := by
  intro h
  have := h undef (cons 2 (cons 3 nil))
  simp [app, rev, single] at this
```

`¬ P` means `P → False`, so `intro h` assumes the statement, as `h`, and leaves `False` to prove. `h` is a theorem with parameters `xs` and `ys`, so it can be applied to the counterexample, and `have` names the result `this`:

```text
h : ∀ (xs ys : PList Int), rev (app xs ys) = app (rev ys) (rev xs)
this : rev (app undef (cons 2 (cons 3 nil))) =
  app (rev (cons 2 (cons 3 nil))) (rev undef)
⊢ False
```

`simp … at this` works out both sides of `this`, which gives `undef = cons 3 (cons 2 undef)`. Different constructors of an `inductive` type are never equal, and `simp` knows this, so `this` becomes `False`, which proves the goal.

### `map` and composition for fp-lists

Chapter 11's `map_comp` does hold for fp-lists. The proof is the one from Chapter 11, with one more base case, which holds because `pmap f undef` is `undef`:

```lean
theorem map_comp (f : β → γ) (g : α → β) (xs : PList α) :
    (pmap f ∘' pmap g) xs = pmap (f ∘' g) xs := by
  induction xs with
  | nil => simp [pmap, comp]
  | undef => simp [pmap, comp]
  | cons x xs hyp =>
      simp only [comp] at hyp
      simp [pmap, comp, hyp]
```

The statement has its two sides the other way round from Chapter 11's, with the composition `pmap f ∘' pmap g` on the left. As for `filter_map` in Chapter 11, `simp only [comp] at hyp` unfolds the composition in the hypothesis so that `simp` can use it. Extensionality then gives the equation between functions, `pmap f ∘' pmap g = pmap (f ∘' g)`, as `map_comp_fun`.

The book [goes further](../17.md#proofs-for-infinite-lists): an equation that holds for all fp-lists holds for all their approximations to infinite lists, and so for infinite lists too. That step needs infinite lists, which `PList` doesn't contain, so in Lean the result is about fp-lists only.

## Infinite lists: an overview

The book's treatment of [infinite lists](../17.md#infinite-lists) rests on approximation. The partial lists `undef`, `a0:undef`, `a0:a1:undef`, … approximate the infinite list `[a0,a1,a2,…]`, and two lists are equal if all their approximations are equal. For infinite lists this becomes a simpler principle: two infinite lists `xs` and `ys` are equal if `xs!!n = ys!!n` for every `n`. The book uses it to prove that two definitions of the list of factorials give the same list:

```haskell
facMap = map fac [0 .. ]
facs   = 1 : zipWith (*) [1 .. ] facs
```

There are two separate problems in carrying this over to Lean. The first is that no `inductive` type contains an infinite list, so infinite lists need a type of their own. The second is that Lean doesn't accept a definition like `facs`, which refers to itself without any argument getting smaller: it can't show that the definition terminates, and indeed, evaluated strictly, it wouldn't. There are several ways of addressing these problems, which differ in how faithfully they model Haskell, and in how much work they take.

### Streams

The simplest approach models only the infinite lists. A *stream* has a head and a tail, but no `[]` and no `undef`. The tail of a stream is always another stream, so every stream is infinite. One way to build streams is as functions from `Nat`, so that a stream `s` is given by its elements `s 0`, `s 1`, `s 2`, … . This is how the project's own [`Streams.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/Streams.lean) works, and Mathlib, Lean's mathematical library, has a type `Stream'` built in the same way.

Streams come with two principles that take the place of recursion and induction:

- **Corecursion** defines a stream by saying how to produce its head, and the seed from which to produce its tail, as `unfoldr` does for Haskell lists. This is how `facs` is defined in `Streams.lean`. The book's equation `facs = 1 : zipWith (*) [1 ..] facs` is not the definition, but a theorem about it, `facs_eq`.
- **Coinduction** proves that two streams are equal by showing that they are *bisimilar*: their heads are equal, and their tails are bisimilar. This plays the part of the book's approximation principle. The book's principle of infinite list equality, `xs!!n = ys!!n` for every `n`, is then a theorem, proved by coinduction.

With these, the book's proof that `facMap!!n = facs!!n` carries over step by step, as an induction on `n` (`facMap_nth` in `Streams.lean`), and so `facMap = facs`. Streams are simple and need no library, but they model only one kind of list. Finite and partial lists are in a different type, `PList`, so a theorem about all lists, as the book proves in the end, can't even be stated.

### Lazy sequences

Mathlib also has types that combine the finite and the infinite. A value of `Seq α` is a sequence that may be finite or infinite. `WSeq α`, for "weak sequence", also allows a sequence to take an unbounded time to produce its next element, or never produce it at all. A `WSeq` can therefore be finite, partial, or infinite, as a Haskell list can, and it is the closest of Mathlib's types to Haskell's lazy lists. A companion type, `Computation α`, models a single computation that may or may not finish with a value, which is the role of `undef` at other types. Equality of these sequences is again a matter of coinduction, and `WSeq.take` gives the finite approximations that the book uses.

The cost is complexity. These types are built on streams, with extra machinery to keep track of which positions have produced an element, and proofs about them are harder to follow than the book's. Using them would also bring in Mathlib, which this project avoids so as to stay small and self-contained.

### Domain theory

The most faithful approach is the one behind the book's own explanation: *domain theory*. Here every type is ordered by how much it is defined, with the undefined value at the bottom: `undef` is less defined than `2:undef`, which is less defined than `2:3:undef`, and so on. An infinite list is the limit of its approximations. A recursive definition such as `facs` means the *least fixed point* of its defining equation: the limit of the approximations `undef`, `1:undef`, `1:1:undef`, … that unfolding the equation produces. This gives a meaning to every Haskell definition, terminating or not, and explains why a result proved for all approximations holds for the limit.

Mathlib contains the basic theory: `OmegaCompletePartialOrder` for ordered types in which increasing sequences of approximations have limits, and `LawfulFix` for least fixed points. `Part α` models a single value that may be undefined. But building a model of Haskell from these is a substantial project. The most complete example of it is in another proof assistant: HOLCF, in Isabelle, which develops domain theory far enough to verify Haskell-like programs, including lazy lists. It descends from the LCF system of Paulson's [*Logic and Computation*](../bibliography.md#logicandcomp), which the book recommends for further reading.

### Avoiding the problem

At the other extreme, a tool can avoid modelling laziness altogether. The hs-to-coq project translates Haskell programs into the Rocq proof assistant. It takes the part of a program that is total and finite, and treats anything else, such as `error` or recursion it can't show to terminate, as an assumption to be checked by hand. This is close to what Chapters 9, 11 and 14 do here, where only finite, defined values are considered.

### Comparing the approaches

| Approach | What it models | In Lean | Cost |
|---|---|---|---|
| `PList` | Finite and partial lists | `Chapter17.lean` | Low; no infinite lists |
| Streams | Infinite lists | `Streams.lean`, Mathlib's `Stream'` | Low; no finite or partial lists |
| Lazy sequences | Finite, partial and infinite lists | Mathlib's `Seq`, `WSeq`, `Computation` | Medium; needs Mathlib |
| Domain theory | Every type, with undefined values and limits | Mathlib's `OmegaCompletePartialOrder`, `LawfulFix`, `Part` | High; a project in itself |

This companion takes the first two routes, one for each half of the book's section. What it doesn't do is combine them, treating an infinite list as the limit of its partial approximations, so that a result proved for fp-lists carries over to infinite lists. That is the step that needs lazy sequences or domain theory.

## What's new in Chapter 17

- **Modelling**: a new `inductive` type, `PList`, represents values that Lean's own types don't have. Its extra constructor `undef` gives the extra base case in induction.
- **`Option`** represents a value that may be undefined, with `none` for undefined, and **`<$>`** applies a function inside it, like Haskell's `fmap`.
- **`congr 1`** reduces an equation between two applications to equations between their arguments.
- **`example`** states and proves a result without naming it.
- **`¬ P`** means `P → False`. A universal statement is refuted by assuming it with `intro`, applying it to a counterexample with **`have`**, and deriving `False`.
- **`simp … at h`** simplifies a hypothesis. **Different constructors are never equal**, and `simp` uses this to finish.
- **Infinite lists** can be modelled as streams, defined by corecursion and compared by coinduction, as in `Streams.lean`. Lazy sequences and domain theory model more of Haskell, at a higher cost.

