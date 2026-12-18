# Mechanical proof for Haskell programs: a companion in Lean

It is no accident that definitions of functions in Haskell look like equations. Function definitions in Haskell can be read as statements in logic, and properties of functions follow logically from these definitions. _Haskell: the Craft of Functional Programming_ takes an informal, but mathematical, approach to showing this in Chapter 9 (functions over lists), Chapter 11 (higher-order functions), Chapter 14 (algebraic data types) and Chapter 17 (lazy programs). 

While there is little doubt that these proofs are valid, it is possible to be more rigorous, and to formalise the propositions and proofs in a _mechanised proof assistant_ such as [Lean](https://lean-lang.org) or [Rocq](https://rocq-prover.org), which would make sure that the proofs were valid, just as a compiler of a programming language checks the validity of a program in the language. In this companion we show how to take definitions from Haskell into Lean, and then how to mechanise results about them in the logic of Lean.

## Translating definitions to Lean

Lean and Haskell are different languages and systems with different properties and behaviour, and so there could be problems in using Lean for this work. In fact, the definitions and results in Chapters 9, 11, and 14 carry over to Lean directly. This is in part because the formulation in the book is clear about the theorems applying to _finite_ data. This is also the case for the _finite partial_ data in the first part of Chapter 17, but the _infinite_ data in the latter half of that chapter does not have a direct equivalent in Lean (it can, however, be represented (or _modelled_) there with more effort). 

Functions in Lean are required to be total – to be defined on their whole domain, omitting no cases, and to _terminate_ on all inputs. Most of the definitions we give can be seen to terminate structurally: that is, it is clear how any recursive calls made by a function are to structurally simpler arguments. In cases where this is not explicit a more complicated argument is needed to make it evident to the system that the definition indeed terminates in all cases.

Evaluation in Lean is strict: arguments to function applications are evaluated before the body of the function. By contrast, Haskell evaluation is lazy: evaluation begins with the function body and arguments are only evaluated when needed, if at all. 
Since all the Haskell functions we consider here are _pure_ in having no side-effects, and they always terminate, a different evaluation order makes no difference to the final value of a function application, and so the translation of functions into Lean is faithful. ([Evaluation order](#evaluation-order), in Appendix A, says more about this.)

Lean contains the equivalent of algebraic types, including a built-in type of lists, and so translation there is straightforward. However, `Nat` and `Int` are different types; subtraction on `Nat` stops at 0, so `3 - 5 = 0`, and patterns on `Nat` use `n + 1` where Haskell definitions often use `n - 1` in the body. There is no simple equivalent of machine floating-point, `Float`, so definitions using that type need to be translated in a different way. Strings in Lean are a distinct type, rather than being a synonym for lists of `Char`; they can be converted to `List Char` using the `toList` function.

Finally, we made a couple of design decisions in making the translation. First, many of the functions are redefined from scratch (`myMap`, `+++`, ...) rather than using Lean's own definitions, so that the proofs use the book's defining equations, not library lemmas that already prove the results. Secondly, the project doesn't use Mathlib, Lean's large mathematical library. While Mathlib would add many more lemmas and stronger automation, this keeps the project small and self-contained.

## Formalising proofs in Lean

While the definitions and theorems carry over, the style of the proofs is different. In the book we have shown the proofs in a _direct_ ‘equational’ style, typically rewriting an expression in a series of steps for a number of cases. Lean proofs are described _indirectly_ as the application of a series of _tactics_ to a proof goal; the tactics gradually reduce the goal to simpler goals, and ultimately prove those outright. 

What we see in the Lean code is a description of how to build a proof – like a _recipe_ – rather than the proof itself. This has the advantage that the recipe might be much shorter and high-level (or ‘strategic’), but it is at the potential cost of concealing the direct proof. This approach is common to other proof assistants such as Rocq; by contrast Agda proofs are in fact expressions in a functional language, but even those are not as immediately clear as proofs in the mathematical style of the book. 

## Our approach

If you're already familiar with Lean, then the Lean files [here](https://github.com/simonjohnthompson/haskellcraft/tree/main/Lean) should be self-explanatory: they show the Lean versions of the code, theorems and proofs in the various chapters of the book. The `Additional….lean` files contain the book's exercises from the same sections, with their proofs: to check your understanding, try each exercise yourself before looking at the proof.

If you don't know Lean, this document aims to tell you enough about Lean so that you can understand the Lean files incrementally, chapter by chapter. There is abundant information about Lean online, and in particular [Functional Programming in Lean](https://lean-lang.org/functional_programming_in_lean/) is a textbook on Lean as a functional programming language, and [Mathematics in Lean](https://leanprover-community.github.io/mathematics_in_lean/mathematics_in_lean.pdf) is a course on formalising mathematics in the Lean interactive proof assistant.

## Overview

The companion follows the order of the book. It starts with a first example, the theorem that summing a doubled list is the same as doubling its sum, and uses it to show how to state a theorem in Lean, how a proof is written as a sequence of tactics, and how to follow a proof step by step in Lean's InfoView window. It then works through the proofs of Chapters 9, 11 and 14 in turn. Each proof is presented as the book gives it, then in Lean, together with whatever is new in the Lean version: a tactic, a way of structuring the proof with lemmas, or a way of strengthening the induction hypothesis. Some proofs are also shown failing, since seeing why an attempt doesn't work is often the best way to understand the one that does. After the examples come two sections about Lean itself: why Lean insists that every function is total, which follows from reading propositions as types and proofs as programs, and how Lean's strict evaluation relates to Haskell's lazy evaluation, the subject of Chapter 17. Then come three practical sections: on working with an AI assistant, on getting started with Lean and running the files yourself, and on writing proofs of your own. Three appendices follow: how Haskell definitions translate into Lean, including what to do when Lean won't accept one; tables of the tactics and commands used, each with the place where it is first explained; and a guide to the further examples in the Lean files, the book's exercises and a larger example about expressions, with a parser, an evaluator, a compiler and a simplifier.

Like the online edition of the book, this companion and its Lean files are licensed under a [Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License](https://creativecommons.org/licenses/by-nc-sa/4.0/) (CC BY-NC-SA 4.0). © Simon Thompson.

## A first example

The first example in the book covers lists of integers, and their sums. `mySum` sums the list, and `doubleAll` doubles every element in a list. Their definitions are

```lean
def mySum : List Int → Int
  | []      => 0                     -- (sum.1)
  | x :: xs => x + mySum xs          -- (sum.2)

def doubleAll : List Int → List Int
  | []      => []                    -- (doubleAll.1)
  | z :: zs => 2 * z :: doubleAll zs -- (doubleAll.2)
```
and it is easy to see the similarities and differences with Haskell syntax. Full details of Lean syntax for definitions are given in [Appendix A](#appendix-a-from-haskell-to-lean).

How are these two functions related?

```lean
theorem sum_doubleAll (xs : List Int) :
    mySum (doubleAll xs) = 2 * mySum xs
```
Informally, “summing a list all of whose elements are doubled gives the same result as doubling the sum of the original list”. Declaring a theorem is just like our earlier definitions: this theorem is called `sum_doubleAll`, and has the parameter `xs`. This means it applies to _all_ lists of integers, `xs`. The statement of the theorem follows the `:`, and is the _type_ expressing an equality between two expressions.  

- The fact that this _is_ a definition is signalled by the definition operator `:=` which can be read as _‘is defined to be …’_.
- All definitions in Lean use this, except definitions by pattern matching (like those of `doubleAll` and `mySum` above!)
- It is, in fact, the definition of a _function_ that proves the theorem for every `xs`, list of integers; in other words it proves the result **for all** `xs`. 

This theorem is proved like this:

```lean
theorem sum_doubleAll (xs : List Int) :
    mySum (doubleAll xs) = 2 * mySum xs := by
  induction xs with
  | nil => simp [mySum, doubleAll]
  | cons x xs hyp =>
      simp [mySum, doubleAll]
      omega
```
There is quite a lot to understand in this code. First, it is a definition. What is defined by this?

- The keyword `by` signals that this definition is a sequence of _tactics_ that step-by-step break down – and solve – the original goal.
- In other words, what we see is the _recipe_ that we talked about in the introduction.
- At the top level we can see that the proof is by `induction` over the list `xs`.

But how should we understand the initial goal, and how it is solved by breaking it down into sub-goals that are themselves progressively broken down, and solved? 

We can only do this by loading the file into the Lean system, and interacting with it in the **Lean InfoView** window. This lets us see the state at each stage in the proof: the state is a list of (named) hypotheses before the turnstile `⊢`, and following it the current goal. The stages we look at are labelled 1–6 in this diagram:

  ![Cursor positions](HaskellCraft/Images/CursorPositions.png)

- Immediately following `by`, position 1, we can see the hypothesis, or assumption that `xs : List Int` and the goal which is the theorem itself.

  ![DoubleAll 1](HaskellCraft/Images/DoubleAll1.png)

  This is broken down into two subgoals by `induction xs with`  

- Following `nil =>`, position 2, we see the first subgoal: proving the theorem in the case of the empty list
  
  ![DoubleAll 2](HaskellCraft/Images/DoubleAll2.png)

- At the end of the same line, position 3, we see that this has been solved, by `simp`lifying the goal using the definitions of the two functions, which both give the result 0.

  ![DoubleAll 3](HaskellCraft/Images/DoubleAll3.png)

- Following `cons x xs hyp =>`, position 4, we see three hypotheses: the names of values on which we're trying to prove the induction step, and the induction `hyp`othesis, which is named in the case too

  ![DoubleAll 4](HaskellCraft/Images/DoubleAll4.png)

- At the end of the `simp` line, position 5, we see the goal has been simplified by using the definitions of the functions, but that we need some properties of arithmetic to make some progress.

  ![DoubleAll 5](HaskellCraft/Images/DoubleAll5.png)

- At the end of the proof, position 6, we see that `omega` has given us the needed arithmetic, and has also automatically applied the induction hypothesis.

  ![DoubleAll 6](HaskellCraft/Images/DoubleAll6.png)

## Developing proofs step by step

We’ve just seen how to understand a complete proof, following the stages of the goal-directed development in the Lean InfoView window. But how do we develop proofs step by step? Using Lean in VS Code offers two alternatives:

- Intellisense as we type will describe what is incomplete in the proof, and in particular which goals remain to be solved, as can be seen below.
  
  ![Intellisense](HaskellCraft/Images/Intellisense.png)

  This approach is useful as we develop proofs in a single session, but it is less convenient if we want to save proofs between sessions.

- We can fill gaps in proofs with `sorry` which signals an incomplete proof. Of course, this isn’t something we’d want to leave in a proof development permanently, but it means we can save the state as proofs are developed. We can include multiple `sorry` statements, too, as in this example.

  
  ![Using sorry](HaskellCraft/Images/Sorry.png)

  As you can see from the image, a theorem proved using `sorry` is marked with a warning in VS Code. But note, *theorems that depend on a theorem proved with `sorry` will not be marked*; [What Lean checks, and what it doesn't](#what-lean-checks-and-what-it-doesnt) shows how to find them with `#print axioms`. The VS Code callout in this case gives information about how to track dependencies across theorems, and so to track uses of `sorry` across proofs.

  Using `sorry` allows us to develop a proof top-down, systematically replacing these “holes” with proofs (including proofs that themselves contain `sorry`).

## Proofs about lists: Chapter 9

The rest of Chapter 9 of the book contains three more proofs by structural induction. Each one adds something new. The first is a straightforward induction about `length` and `++`. The second, about `reverse`, can't be finished without two lemmas. The third, about an efficient `reverse`, can't be done at all until the statement is generalised. We take them in turn: first the proof as the book gives it, then the Lean version, and then what is new in it. The Lean code is in [`Chapter9.lean`](HaskellCraft/Chapter9.lean).

### `length` and `++`

The book [proves](https://simonjohnthompson.github.io/haskellcraft/9.html#furtherIndPrfs) that the length of a join is the sum of the lengths:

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

### `reverse` and `++`: using lemmas

The [second example](https://simonjohnthompson.github.io/haskellcraft/9.html#furtherIndPrfs) is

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

### Generalizing the proof goal

The [last section of the chapter](https://simonjohnthompson.github.io/haskellcraft/9.html#genPrf) looks at a more efficient way of reversing a list, by moving the elements of one list onto another one at a time:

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

### What's new in Chapter 9

- **`simp only [...]`** simplifies using just the equations listed.
- **`rfl`** proves an equation whose two sides compute to the same value.
- **Rewriting with the hypothesis:** `simp [..., hyp]` uses the induction hypothesis as an equation.
- **Lemmas:** a theorem already proved can be given to `simp`, and `← name` uses it from right to left.
- **`induction xs generalizing zs`** gives an induction hypothesis that holds for every `zs`.
- **Reading "unsolved goals":** when a proof fails, the error shows what is left to prove.

More results about lists, including proofs of some of the book's exercises, are in [`AdditionalChapter9.lean`](HaskellCraft/AdditionalChapter9.lean).

## Proofs about higher-order functions: Chapter 11

Section 11.6 of the book, [Verification and general functions](https://simonjohnthompson.github.io/haskellcraft/11.html#verifGen), brings in two new ideas. The first is that functions themselves can be proved equal, and not just their values at particular arguments. The second is that theorems about general functions such as `map`, `filter` and `foldr` hold for every function they are applied to, so that one proof covers a whole family of special cases. The Lean code is in [`Chapter11.lean`](HaskellCraft/Chapter11.lean), which builds on `Chapter9.lean`.

### Composition and extensionality

As before, we define our own versions of the functions involved, rather than using Lean's, so that the proofs use the book's equations:

```lean
def myId (x : α) : α := x

def comp (f : β → γ) (g : α → β) : α → γ :=
  fun x => f (g x)                         -- (comp.1)

infixr:90 " ∘' " => comp
```

`fun x => f (g x)` is a lambda expression, Haskell's `\x -> f (g x)`. The infix operator `∘'` stands for our composition; Lean's own is written `∘` (typed `\circ`), so we add a prime to tell them apart.

The book's first [function-level proof](https://simonjohnthompson.github.io/haskellcraft/11.html#function-level-verification) shows that composing with the identity function changes nothing:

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

### `map` and composition

Here is `map`:

```lean
def myMap (f : α → β) : List α → List β
  | []      => []                          -- (map.1)
  | x :: xs => f x :: myMap f xs           -- (map.2)
```

The function `f` is named before the colon, so it is a fixed parameter: the pattern matching after the colon is only on the list. The book [proves](https://simonjohnthompson.github.io/haskellcraft/11.html#map-and-composition) that mapping a composition is the same as composing two maps,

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

### `map` and `filter`

The definition of `filter` uses `if … then … else` in place of the book's guards:

```lean
def myFilter (p : α → Bool) : List α → List α
  | []      => []                          -- (filter.1)
  | x :: xs =>
      if p x then x :: myFilter p xs       -- (filter.2)
      else myFilter p xs                   -- (filter.3)
```

The book [proves](https://simonjohnthompson.github.io/haskellcraft/11.html#map-and-filter) that a `map` followed by a `filter` can be replaced by a `filter` followed by a `map`, which can be more efficient:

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

### `map`, `reverse` and the `Picture` case study

In [this example](https://simonjohnthompson.github.io/haskellcraft/11.html#map-reverse-and-the-picture-case-study) the book proves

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

### Libraries of theorems

The [last part of the section](https://simonjohnthompson.github.io/haskellcraft/11.html#libraries-of-theorems) makes the point that these theorems form a library. Once we have proved results about `map`, `filter` and `foldr`, they can be used in proofs about any function defined with them, just as the functions themselves save us writing recursion. In Lean, this is literally what happens: `map_reverse` names `map_append`, and `flipV_flipH` names `map_reverse`.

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

To use the theorem, we apply it to a particular function and starting value, and to proofs that they satisfy the conditions. For example, `sum (xs ++ ys) = sum xs + sum ys` follows by applying `foldr_append` to `(· + ·)`, `0`, and the library facts that integer addition is associative and that `0 + x = x`. The proofs are in [`AdditionalChapter11.lean`](HaskellCraft/AdditionalChapter11.lean), with the section's other exercises.

### What's new in Chapter 11

- **`fun x => …`** is a lambda expression, Haskell's `\x -> …`.
- **`funext x`** turns an equation between functions, `f = g`, into `f x = g x` for an arbitrary `x`: the principle of extensionality.
- **`simp … at hyp`** simplifies a hypothesis, rather than the goal.
- **`cases h : e with`** splits the proof on the possible values of `e`, naming the fact `h` in each case.
- **`t1 <;> t2`** runs `t2` on every goal that `t1` produces.
- **`exact`** gives the proof of the goal directly.
- **Theorems as functions:** a theorem can be applied to arguments, as in `map_comp f g xs`, to give the statement for those arguments.
- **Hypotheses of theorems:** conditions such as associativity become extra parameters of a theorem.

## Proofs about algebraic types: Chapter 14

The [last section of Chapter 14](https://simonjohnthompson.github.io/haskellcraft/14.html#reasoning-about-algebraic-types) carries structural induction over from lists to other algebraic types. For each constructor there is a case to prove, and for each recursive argument of a constructor there is an induction hypothesis. There are three examples. The first, about trees, has two induction hypotheses. The second, about `Maybe`, has none, so it is a proof by cases. The third, about a function `assoc` that rearranges expressions, needs a different kind of induction altogether, because `assoc` is not defined by primitive recursion. The Lean code is in [`Chapter14.lean`](HaskellCraft/Chapter14.lean).

### Trees

Haskell's `data` definitions become `inductive` definitions in Lean, with each constructor given with its type:

```lean
inductive Tree (α : Type) where
  | nil  : Tree α
  | node : α → Tree α → Tree α → Tree α

open Tree

def mapTree (f : α → β) : Tree α → Tree β
  | nil          => nil                         -- (mapTree.1)
  | node x t1 t2 =>
      node (f x) (mapTree f t1) (mapTree f t2)  -- (mapTree.2)

def collapse : Tree α → List α
  | nil          => []                          -- (collapse.1)
  | node x t1 t2 =>
      collapse t1 +++ [x] +++ collapse t2       -- (collapse.2)
```

The constructors' full names are `Tree.nil` and `Tree.node`; `open Tree` lets us write just `nil` and `node`.

The book [proves](https://simonjohnthompson.github.io/haskellcraft/14.html#structural-induction-over-trees) that collapsing a tree and then mapping over the list gives the same result as mapping over the tree and then collapsing it:

```haskell
map f (collapse tr) = collapse (mapTree f tr)  -- (map-collapse)
```

In the `Node` case there are two induction hypotheses, one for each subtree. The proof uses the definitions, the result `(map++)` from Chapter 11, and both hypotheses. In Lean:

```lean
theorem map_collapse (f : α → β) (tr : Tree α) :
    myMap f (collapse tr) = collapse (mapTree f tr) := by
  induction tr with
  | nil => simp [collapse, mapTree, myMap]
  | node x tr1 tr2 hyp1 hyp2 =>
      simp [collapse, mapTree, map_append,
            myMap, myAppend, hyp1, hyp2]
```

Lean derives an induction principle from every `inductive` definition, so `induction tr` gives one case for each constructor of `Tree`, as in the book. At the start of the `node` case, the InfoView shows the two hypotheses, named `hyp1` and `hyp2` in the `with` pattern:

```text
hyp1 : myMap f (collapse tr1) = collapse (mapTree f tr1)
hyp2 : myMap f (collapse tr2) = collapse (mapTree f tr2)
⊢ myMap f (collapse (node x tr1 tr2)) =
  collapse (mapTree f (node x tr1 tr2))
```

Using the definitions and `map_append`, without the hypotheses, takes both sides to the point the book reaches just before it uses `(hyp.1)` and `(hyp.2)`:

```text
⊢ myMap f (collapse tr1) +++
    f x :: myMap f (collapse tr2) =
  collapse (mapTree f tr1) +++
    f x :: collapse (mapTree f tr2)
```

(`[f x] +++ ys` has become `f x :: ys`, by the definition of `+++`.) The hypotheses then make the two sides the same. Note that `map_append`, proved for Chapter 11, is used here just by naming it: the library of theorems in action.

### The `Maybe` type

Lean has its own version of `Maybe`, called `Option`, but we define the book's type:

```lean
inductive Maybe (α : Type) where
  | nothing : Maybe α
  | just    : α → Maybe α

open Maybe

def maybe (n : β) (f : α → β) : Maybe α → β
  | nothing => n
  | just x  => f x

def myAbs (x : Int) : Int := if x ≥ 0 then x else -x
```

`Maybe` is not recursive, so, as the book [says](https://simonjohnthompson.github.io/haskellcraft/14.html#structural-induction-over-the-maybe-type), induction over it is just proof by cases, with no induction hypotheses. The example is

```haskell
maybe 2 abs x ≥ 0
```

In Lean, `cases x` does the case split:

```lean
theorem maybe_abs (x : Maybe Int) : maybe 2 myAbs x ≥ 0 := by
  cases x with
  | nothing => simp [maybe]
  | just y =>
      simp only [maybe, myAbs]
      split <;> omega
```

The `nothing` case is `2 ≥ 0`. In the `just` case the book stops at `abs y ≥ 0`, taking it as known. In Lean, `abs` is our own `myAbs`, so we have to prove it. After `simp only [maybe, myAbs]` the goal is

```text
⊢ (if y ≥ 0 then y else -y) ≥ 0
```

and `split` splits the `if` into two goals: `y ≥ 0` assuming `y ≥ 0`, and `-y ≥ 0` assuming `¬y ≥ 0`. `omega` proves each of them.

The book proves the result "for all defined values `x`", and the earlier proofs were "for all finite" lists and trees. In Lean these conditions disappear: every value of an `inductive` type is finite and defined.

### Other forms of proof: `assoc`

The type of expressions has constructors for literals, addition and subtraction, and `eval` gives the value of an expression:

```lean
inductive Expr where
  | lit : Int → Expr
  | add : Expr → Expr → Expr
  | sub : Expr → Expr → Expr

open Expr

def eval : Expr → Int
  | lit n     => n
  | add e1 e2 => eval e1 + eval e2
  | sub e1 e2 => eval e1 - eval e2
```

The book's function [`assoc`](https://simonjohnthompson.github.io/haskellcraft/14.html#rearranging-expressions) rearranges an expression so that additions are nested to the right. Its first equation is not primitive recursive: it calls `assoc` on a rearranged expression, not on a part of the original one. The book argues that `assoc` terminates nonetheless, because the rearrangement keeps the number of `Add`s the same but reduces the number of them nested to the left at the top of the expression.

In Lean, this argument has to be written into the definition. If we write `assoc` as in Haskell, Lean rejects it:

```text
fail to show termination for
  assoc
with errors
failed to infer structural recursion:
Cannot use parameter #1:
  failed to eliminate recursive application
    assoc (e1.add (e2.add e3))
```

(Lean displays `add e1 e2` as `e1.add e2`.) Lean first tries structural recursion, which fails because `add e1 (add e2 e3)` is not part of `add (add e1 e2) e3`. It then tries to show that the size of the argument decreases, and is left with the goal

```text
⊢ 1 + sizeOf e1 + (1 + sizeOf e2 + sizeOf e3) <
  1 + (1 + sizeOf e1 + sizeOf e2) + sizeOf e3
```

which is false: both expressions have the same size. So we follow the book and say why `assoc` terminates. First we define the size of an expression and the number of `add`s left-nested at its top:

```lean
def size : Expr → Nat
  | lit _     => 1
  | add e1 e2 => 1 + size e1 + size e2
  | sub e1 e2 => 1 + size e1 + size e2

def leftAdds : Expr → Nat
  | add e1 _ => 1 + leftAdds e1
  | _        => 0
```

Then the definition of `assoc` is followed by two clauses that explain why it terminates:

```lean
def assoc : Expr → Expr
  | add (add e1 e2) e3 => assoc (add e1 (add e2 e3))   -- (assoc.1)
  | add e1 e2          => add (assoc e1) (assoc e2)    -- (assoc.2)
  | sub e1 e2          => sub (assoc e1) (assoc e2)    -- (assoc.3)
  | lit n              => lit n                        -- (assoc.4)
termination_by e => (size e, leftAdds e)
decreasing_by all_goals simp [size, leftAdds]; omega
```

`termination_by` gives a measure for each argument `e`: here the pair `(size e, leftAdds e)`. Pairs are compared lexicographically, so the measure decreases if the size goes down, or if the size stays the same and `leftAdds` goes down. Lean then has to check, for each recursive call, that the measure of the argument of the call is smaller than the measure of `e`. In the call in `(assoc.1)` the size stays the same and `leftAdds` goes down by one; in the other calls the size goes down. `decreasing_by` gives the tactics to prove these facts: `all_goals` applies `simp [size, leftAdds]; omega` to every one of them, and `;` runs the two tactics one after another.

The patterns of `assoc` overlap, as in the book: Lean, like Haskell, tries them in order, so `(assoc.2)` applies only when `e1` is not itself an `add`.

The book then [proves](https://simonjohnthompson.github.io/haskellcraft/14.html#other-forms-of-proof) that rearranging an expression does not change its value:

```haskell
eval (assoc ex) = eval ex  -- (eval-assoc)
```

Structural induction over `Expr` handles the `Lit` and `Sub` cases, but not the `Add` case. In Lean, after `induction ex` and then `cases e1` in the `add` case, the case where `e1` is itself an `add` is stuck at

```text
hyp1 : eval (assoc (f1.add f2)) = eval (f1.add f2)
hyp2 : eval (assoc e2) = eval e2
⊢ eval (assoc (f1.add (f2.add e2))) =
  eval ((f1.add f2).add e2)
```

The hypotheses are about the parts of the expression, `f1.add f2` and `e2`, but `(assoc.1)` calls `assoc` on `f1.add (f2.add e2)`, which isn't one of them. The book gets round this with an induction on the number of `Add`s left-nested at the top of `e1`: the same quantity that shows `assoc` terminates.

Lean does the equivalent automatically. Along with a definition that uses `termination_by`, Lean generates an induction principle that follows the definition's own recursion, called `assoc.induct`. It has one case for each equation of `assoc`, with an induction hypothesis for each recursive call that equation makes. That is exactly what the proof needs:

```lean
theorem eval_assoc (ex : Expr) : eval (assoc ex) = eval ex := by
  induction ex using assoc.induct with
  | case1 e1 e2 e3 hyp =>
      rw [assoc, hyp]
      simp [eval]
      omega
  | case2 e1 e2 h hyp1 hyp2 =>
      rw [assoc]
      · simp [eval, hyp1, hyp2]
      · exact h
  | case3 e1 e2 hyp1 hyp2 => simp [assoc, eval, hyp1, hyp2]
  | case4 n => simp [assoc]
```

`induction ex using assoc.induct` names the induction principle to use. The cases are called `case1` to `case4`, one for each equation of `assoc`.

In `case1`, for `(assoc.1)`, the hypothesis `hyp` is about the argument of the recursive call, which is just what was missing above:

```text
hyp : eval (assoc (e1.add (e2.add e3))) =
  eval (e1.add (e2.add e3))
⊢ eval (assoc ((e1.add e2).add e3)) =
  eval ((e1.add e2).add e3)
```

`rw [assoc, hyp]` rewrites with `(assoc.1)` and then with `hyp`. The tactic `rw` ("rewrite") replaces the left-hand side of an equation with its right-hand side, once, and nothing else; `simp`, by contrast, rewrites repeatedly with everything it is given. Here `rw` gives the steps in the book's order. After `simp [eval]` all that is left is the associativity of `+`, which `omega` proves:

```text
⊢ eval e1 + (eval e2 + eval e3) =
  eval e1 + eval e2 + eval e3
```

`case2`, for `(assoc.2)`, has hypotheses for both recursive calls, `hyp1` and `hyp2`, and also a hypothesis `h` that records that the first equation did not apply:

```text
h : ∀ (e1_1 e2 : Expr), e1 = e1_1.add e2 → False
```

that is, `e1` is not of the form `add _ _`. This is the book's case where there are no `Add`s at the top of `e1`. Because the patterns overlap, `(assoc.2)` holds only under this condition, so `rw [assoc]` leaves two goals: the rewritten goal, and the condition itself. The `·` ("focusing dot") works on one goal at a time: the first is proved by `simp` using the hypotheses, and the second is exactly `h`.

`case3` and `case4`, for `Sub` and `Lit`, are as in the book: straightforward simplification, using the hypotheses in the `sub` case.

The Lean proof follows the book's argument, but needs less ingenuity. The book has to set up its own induction on the number of left-nested `Add`s. In Lean, that work was done once, in `termination_by`, and the induction principle comes with the definition.

### What's new in Chapter 14

- **`inductive`** defines a type, as `data` does in Haskell, with each constructor given with its type. **`open`** lets us use the constructors' short names.
- **`induction`** works for any `inductive` type, giving one case per constructor and one hypothesis per recursive argument.
- **`cases x with`** splits the proof on the constructors of `x`, with no induction hypotheses.
- **`split`** splits a goal containing `if … then … else` into two goals, one for each branch.
- **`termination_by`** gives a measure that decreases on each recursive call, and **`decreasing_by`** proves that it does.
- **`f.induct`** is the induction principle that follows the recursion of `f`, used as `induction x using f.induct`.
- **`rw [eq]`** rewrites once with an equation, left to right.
- **`·`** focuses on one goal at a time, when a tactic leaves several.
- **`;`** runs two tactics one after the other, and **`all_goals t`** runs `t` on every goal.

## Why Lean works this way

In the last three sections, Lean has behaved differently from Haskell in two ways. It has refused a definition that Haskell accepts, as with `assoc`. And it has dropped the conditions that the book puts on its results, "for all finite lists" and "for all defined values". Both come from the same source: in Lean, a proof is a program. This section explains what that means, and why it forces every Lean function to be total.

### Proofs are programs

In its section on [a little logic](https://simonjohnthompson.github.io/haskellcraft/9.html#assumptions-in-proofs), the book explains implication with an example. If we assume that petrol costs 27p a litre, then we can prove that 4 litres cost £1.08:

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

The file [`Logic.lean`](HaskellCraft/Logic.lean) has more examples like these, covering `∧`, `∨`, `¬`, `↔`, `∀` and `∃`, each proved with tactics and some also as programs. It ends each topic with exercises, for practice with the logic that the other files use without saying so.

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

### Every function must be total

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

In Haskell, the [definedness and termination](https://simonjohnthompson.github.io/haskellcraft/9.html#definedness-and-termination) section of Chapter 9 gives an example of a function that doesn't terminate on some of its inputs:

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

### What's new: proofs as programs and totality

- **Propositions are types, and proofs are programs**: the Curry–Howard correspondence.
- **`Prop`** is the type of propositions. **`→`** is both implication and the function type, and **`⟨…⟩`** builds or takes apart a pair, such as a proof of `p ∧ q`.
- **`intro`** assumes the left-hand side of an implication.
- **`#print`** shows a definition, including the program that a tactic proof builds.
- **Totality**: Lean rejects a definition that misses a case or that it can't see to terminate.
- **`partial def`** defines a function that can be run with `#eval`, but not reasoned about.

## Laziness and proof: Chapter 17

Lean evaluates strictly: the arguments of a function are evaluated before its body. Haskell is lazy: an argument is evaluated only when, and as far as, it is needed. For the proofs of Chapters 9, 11 and 14 this difference doesn't matter. All the functions are pure, so if two orders of evaluation both give a value, it is the same value, and every Lean function is total, so every order gives a value. That is why `simp` and `rw` can replace equals by equals anywhere in a term, without asking when that part of the term would be evaluated.

Laziness does matter in one way. Because Haskell evaluates only what it needs, its types contain values that Lean's types don't: partial lists such as `2:3:undef`, whose tail is undefined, and infinite lists such as `[1 ..]`. The section [Proof revisited](https://simonjohnthompson.github.io/haskellcraft/17.html#lazyProof) of Chapter 17 looks at proofs about these lists. In Lean, every value of an `inductive` type is finite and defined, so these lists have to be *modelled*: we define new types to represent them. This section does that in detail for the finite and partial lists, and then gives an overview of the ways that infinite lists can be modelled. The Lean code for the first part is in [`Chapter17.lean`](HaskellCraft/Chapter17.lean).

### Finite and partial lists

The book calls the lists that are finite or partial *fp-lists*. To represent them in Lean, we add a third constructor to the type of lists, standing for a list whose remainder is undefined:

```lean
inductive PList (α : Type) where
  | nil   : PList α
  | undef : PList α
  | cons  : α → PList α → PList α
```

The book's partial list `2:3:undef` is `cons 2 (cons 3 undef)`. There is one simplification: the book's lists can also have undefined *elements*, as in `undef:[2,3]`, but the elements of a `PList` are always defined.

Because `PList` is an `inductive` type, Lean derives an induction principle for it, and it is just the one that the [book gives for fp-lists](https://simonjohnthompson.github.io/haskellcraft/17.html#proof-by-structural-induction-fp-lists). There are two base cases, `P(nil)` and `P(undef)`, and the usual induction step, proving `P(cons x xs)` assuming `P(xs)`. So `induction xs` gives three cases instead of two.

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

#### `sum` and `doubleAll` for fp-lists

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

#### `reverse` and `++`: a result that fails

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

#### `map` and composition for fp-lists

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

The book [goes further](https://simonjohnthompson.github.io/haskellcraft/17.html#proofs-for-infinite-lists): an equation that holds for all fp-lists holds for all their approximations to infinite lists, and so for infinite lists too. That step needs infinite lists, which `PList` doesn't contain, so in Lean the result is about fp-lists only.

### Infinite lists: an overview

The book's treatment of [infinite lists](https://simonjohnthompson.github.io/haskellcraft/17.html#infinite-lists) rests on approximation. The partial lists `undef`, `a0:undef`, `a0:a1:undef`, … approximate the infinite list `[a0,a1,a2,…]`, and two lists are equal if all their approximations are equal. For infinite lists this becomes a simpler principle: two infinite lists `xs` and `ys` are equal if `xs!!n = ys!!n` for every `n`. The book uses it to prove that two definitions of the list of factorials give the same list:

```haskell
facMap = map fac [0 .. ]
facs   = 1 : zipWith (*) [1 .. ] facs
```

There are two separate problems in carrying this over to Lean. The first is that no `inductive` type contains an infinite list, so infinite lists need a type of their own. The second is that Lean doesn't accept a definition like `facs`, which refers to itself without any argument getting smaller: it can't show that the definition terminates, and indeed, evaluated strictly, it wouldn't. There are several ways of addressing these problems, which differ in how faithfully they model Haskell, and in how much work they take.

#### Streams

The simplest approach models only the infinite lists. A *stream* has a head and a tail, but no `[]` and no `undef`. The tail of a stream is always another stream, so every stream is infinite. One way to build streams is as functions from `Nat`, so that a stream `s` is given by its elements `s 0`, `s 1`, `s 2`, … . This is how the project's own [`Streams.lean`](HaskellCraft/Streams.lean) works, and Mathlib, Lean's mathematical library, has a type `Stream'` built in the same way.

Streams come with two principles that take the place of recursion and induction:

- **Corecursion** defines a stream by saying how to produce its head, and the seed from which to produce its tail, as `unfoldr` does for Haskell lists. This is how `facs` is defined in `Streams.lean`. The book's equation `facs = 1 : zipWith (*) [1 ..] facs` is not the definition, but a theorem about it, `facs_eq`.
- **Coinduction** proves that two streams are equal by showing that they are *bisimilar*: their heads are equal, and their tails are bisimilar. This plays the part of the book's approximation principle. The book's principle of infinite list equality, `xs!!n = ys!!n` for every `n`, is then a theorem, proved by coinduction.

With these, the book's proof that `facMap!!n = facs!!n` carries over step by step, as an induction on `n` (`facMap_nth` in `Streams.lean`), and so `facMap = facs`. Streams are simple and need no library, but they model only one kind of list. Finite and partial lists are in a different type, `PList`, so a theorem about all lists, as the book proves in the end, can't even be stated.

#### Lazy sequences

Mathlib also has types that combine the finite and the infinite. A value of `Seq α` is a sequence that may be finite or infinite. `WSeq α`, for "weak sequence", also allows a sequence to take an unbounded time to produce its next element, or never produce it at all. A `WSeq` can therefore be finite, partial, or infinite, as a Haskell list can, and it is the closest of Mathlib's types to Haskell's lazy lists. A companion type, `Computation α`, models a single computation that may or may not finish with a value, which is the role of `undef` at other types. Equality of these sequences is again a matter of coinduction, and `WSeq.take` gives the finite approximations that the book uses.

The cost is complexity. These types are built on streams, with extra machinery to keep track of which positions have produced an element, and proofs about them are harder to follow than the book's. Using them would also bring in Mathlib, which this project avoids so as to stay small and self-contained.

#### Domain theory

The most faithful approach is the one behind the book's own explanation: *domain theory*. Here every type is ordered by how much it is defined, with the undefined value at the bottom: `undef` is less defined than `2:undef`, which is less defined than `2:3:undef`, and so on. An infinite list is the limit of its approximations. A recursive definition such as `facs` means the *least fixed point* of its defining equation: the limit of the approximations `undef`, `1:undef`, `1:1:undef`, … that unfolding the equation produces. This gives a meaning to every Haskell definition, terminating or not, and explains why a result proved for all approximations holds for the limit.

Mathlib contains the basic theory: `OmegaCompletePartialOrder` for ordered types in which increasing sequences of approximations have limits, and `LawfulFix` for least fixed points. `Part α` models a single value that may be undefined. But building a model of Haskell from these is a substantial project. The most complete example of it is in another proof assistant: HOLCF, in Isabelle, which develops domain theory far enough to verify Haskell-like programs, including lazy lists. It descends from the LCF system of Paulson's [*Logic and Computation*](https://simonjohnthompson.github.io/haskellcraft/bibliography.html#logicandcomp), which the book recommends for further reading.

#### Avoiding the problem

At the other extreme, a tool can avoid modelling laziness altogether. The hs-to-coq project translates Haskell programs into the Rocq proof assistant. It takes the part of a program that is total and finite, and treats anything else, such as `error` or recursion it can't show to terminate, as an assumption to be checked by hand. This is close to what Chapters 9, 11 and 14 do here, where only finite, defined values are considered.

#### Comparing the approaches

| Approach | What it models | In Lean | Cost |
|---|---|---|---|
| `PList` | Finite and partial lists | `Chapter17.lean` | Low; no infinite lists |
| Streams | Infinite lists | `Streams.lean`, Mathlib's `Stream'` | Low; no finite or partial lists |
| Lazy sequences | Finite, partial and infinite lists | Mathlib's `Seq`, `WSeq`, `Computation` | Medium; needs Mathlib |
| Domain theory | Every type, with undefined values and limits | Mathlib's `OmegaCompletePartialOrder`, `LawfulFix`, `Part` | High; a project in itself |

This companion takes the first two routes, one for each half of the book's section. What it doesn't do is combine them, treating an infinite list as the limit of its partial approximations, so that a result proved for fp-lists carries over to infinite lists. That is the step that needs lazy sequences or domain theory.

### What's new in Chapter 17

- **Modelling**: a new `inductive` type, `PList`, represents values that Lean's own types don't have. Its extra constructor `undef` gives the extra base case in induction.
- **`Option`** represents a value that may be undefined, with `none` for undefined, and **`<$>`** applies a function inside it, like Haskell's `fmap`.
- **`congr 1`** reduces an equation between two applications to equations between their arguments.
- **`example`** states and proves a result without naming it.
- **`¬ P`** means `P → False`. A universal statement is refuted by assuming it with `intro`, applying it to a counterexample with **`have`**, and deriving `False`.
- **`simp … at h`** simplifies a hypothesis. **Different constructors are never equal**, and `simp` uses this to finish.
- **Infinite lists** can be modelled as streams, defined by corecursion and compared by coinduction, as in `Streams.lean`. Lazy sequences and domain theory model more of Haskell, at a higher cost.

## Working with an AI assistant

The Lean files that go with this companion were written with the help of an AI assistant, Claude. It was given the chapters of the book and asked to translate their definitions, theorems and proofs into Lean. The results were then read, checked and revised by hand, and they went on being revised as this companion was written: some proofs were simplified, and some definitions laid out more clearly. Many readers will also be working with an AI assistant, so this section is about using one well: how to check what it produces, and how to learn from it without letting it do all the work.

### What Lean checks, and what it doesn't

When Lean accepts a proof, the theorem is proved, whoever or whatever wrote the proof. That is what makes AI assistants and proof assistants such a strong combination. An AI can produce proofs quickly, but its proofs can be wrong; Lean's automation finds only simple proofs, but Lean can check any proof. A striking example came in November 2026. Levent Alpöge, a mathematician working with Claude, released a proof of the Riemann hypothesis, a problem that had been open since 1859. The proof was written in Lean, and on 21 November the Lean FRO and the Mathlib Initiative announced that they had checked it. Nobody had to trust the AI, or read the very long proof, to be confident that it was correct. But being checked is not the same as being understood. At the time of writing, in December 2026, the first accounts of the proof written for human readers are appearing, but mathematicians are still working through why it works.

Lean checks that the proof proves the theorem as stated. It does not check that the statement says what you meant. So the parts of AI-written Lean that need a human reader are the parts that Lean takes on trust: the statements, the definitions, and anything that stands in for a proof. The checks used for the Riemann hypothesis proof were of just this kind: that the statement was the standard one, from Mathlib, that nothing in it had been redefined, and that the proof used no assumptions beyond Lean's standard ones. Here is how to make the same checks on a small scale.

- **Read the statement.** Compare each theorem with the book's. Is it the same result, or has it become a special case, or gained an extra hypothesis? A hypothesis that can never hold makes a theorem useless, because anything follows from it. This "theorem" is accepted by Lean:

  ```lean
  theorem rev_id (xs : List Int) (h : myLength xs < 0) :
      myReverse xs = xs := by
    omega
  ```

  No list has a length less than `0`, so `omega` proves the goal from the contradictory hypothesis `h`, and the theorem says nothing about reversing lists.
- **Read the definitions.** A theorem about `myReverse` is only as good as the definition of `myReverse`. Check that each function is the book's, and test it with `#eval` on the examples the book gives. An assistant that has trouble with a proof may change a definition to make the proof easier, or use a library function, which brings library lemmas with it; that is why this project defines its own `myMap`, `+++` and so on.
- **Look for anything unproved.** Lean warns about a `sorry`, but only in the theorem that contains it. A theorem that *uses* one proved with `sorry` gets no warning. `#print axioms` shows everything a theorem depends on:

  ```text
  'Chapter9.sum_doubleAll' depends on axioms: [propext, Quot.sound]
  'main' depends on axioms: [propext, sorryAx, Quot.sound]
  ```

  `propext` and `Quot.sound` are standard axioms of Lean's logic. `sorryAx` means that there is a `sorry` somewhere underneath, here in a lemma that `main` uses. Also look out for `axiom` declarations, which state a fact without proof, and for `partial def`, which can't be reasoned about.
- **Check the whole project.** The editor checks only the file that is open, so run `lake build`, which checks every file.

### Learning with an assistant

An assistant can produce a complete, checked proof in seconds, and it is easy to accept it and move on. But if it tells you everything, you don't learn anything. The skill this companion is about, seeing how to prove things about programs, comes from finding proofs, not from reading them. Some ways of using an assistant that keep the learning with you:

- **Find the proof yourself first, on paper**, in the style of the book: write out `(base)`, `(ind)` and `(hyp)`, and see how each side simplifies. Then translate it into Lean.
- **Ask for a hint, not a proof.** Set out the structure of the proof yourself, with `sorry` for the parts you can't yet do, and ask for help with the next step only.
- **Ask about what you see.** An assistant is good at explaining an error message, a goal in the InfoView, or what a tactic does.
- **Take a proof apart.** If you are given a whole proof, step through it in the InfoView and explain each step to yourself. Then change it and see what happens: take out a lemma, or `generalizing`, and see where the proof fails.
- **Try the exercises before looking at the answers.** The `Additional….lean` files contain proofs of the book's exercises. They are most useful once you have tried an exercise yourself.

Remember too that it is only the proofs that Lean checks. An assistant's explanation of a proof is not checked by anyone, and can be wrong even when the proof is right.

## Getting started with Lean

Reading proofs is no substitute for running them: the way to understand a Lean proof is to click through it and watch the goals change in the InfoView. This section explains how to do that, first in a web browser, with nothing to install, and then on your own machine, with the whole project.

### In the browser

The quickest start is the web editor at [live.lean-lang.org](https://live.lean-lang.org). Paste in the contents of [`Chapter9.lean`](HaskellCraft/Chapter9.lean), and the proofs are checked as you watch; click inside a proof to see its goals, in the panel on the right. `Chapter9.lean`, `Logic.lean` and `Expr.lean` can be pasted as they are. The other files build on earlier ones: `Chapter11.lean` starts with `import HaskellCraft.Chapter9`, for instance. To try one of them in the browser, paste in the files it imports first, in order, and leave out the `import` lines.

The web editor may run a newer version of Lean than the project does, so now and then a name in the library may have changed: Lean's warning messages usually give the new name. And for practice of a different kind, the [Lean Game Server](https://adam.math.hhu.de) has games that teach Lean one tactic at a time, starting with the Natural Number Game.

### On your own machine

To work with the whole project:

1. Install [VS Code](https://code.visualstudio.com) and its **Lean 4** extension. The extension's setup guide installs Lean itself, using `elan`, Lean's version manager: the counterpart of `ghcup` for Haskell.
2. Clone the book's repository,

   ```sh
   git clone https://github.com/simonjohnthompson/haskellcraft.git
   ```

   and open its `Lean` folder in VS Code (the folder itself, not the whole repository).
3. In a terminal in that folder, run `lake build` once. `lake` is Lean's build tool, the counterpart of `cabal`. The first time, it fetches the version of Lean that the project uses, and then it checks every file in the project, which can take a few minutes.

Then open any of the files in `HaskellCraft` and click inside a proof. The InfoView opens beside the file, showing the goals at the cursor, as in [A first example](#a-first-example).

**Typing symbols.** Lean files are full of symbols such as `→`, `∀` and `α`, which aren't on the keyboard. In the editor, and in the web editor too, you type a backslash followed by a short name, which is replaced by the symbol as you carry on typing (a space will do): `\to` gives `→`, `\all` gives `∀`, `\ex` gives `∃` and `\a` gives `α`. Hovering over a symbol in a file shows how to type it. The symbols used in this companion are listed in [Typing symbols](#typing-symbols), in Appendix A.

### The project

The project is a small Lean library, set up like this:

- `lean-toolchain` pins the version of Lean, and `lakefile.toml` describes the project to `lake`.
- The Lean files are in the folder `HaskellCraft`. A file's module name follows its path, so `HaskellCraft/Chapter9.lean` is imported as `import HaskellCraft.Chapter9`.
- The root file, `HaskellCraft.lean`, imports all the others, so that `lake build` checks them all.

The files themselves are:

| Files | Contents |
|---|---|
| `Chapter9.lean`, `Chapter11.lean`, `Chapter14.lean`, `Chapter17.lean` | The proofs in the book's text, as described in this companion |
| `Additional….lean` for each chapter | The book's exercises from the same sections, all proved |
| `Streams.lean`, `AdditionalStreams.lean` | Infinite lists, from Chapter 17; the exercises are left with `sorry` |
| `Logic.lean` | Proofs in Lean's own logic, with exercises left with `sorry` |
| `Expr.lean` | A larger example: expressions, with a parser, an evaluator, a compiler and a simplifier, and proofs that they fit together |

The [README](README.md) describes each file in more detail.

**Versions.** Lean and its library change quickly, and names in the library are sometimes replaced. The old name is kept for a while, but marked as *deprecated*, so that using it gives a warning that names the new one:

```text
warning: `Nat.toDigits_eq_if` has been deprecated: Use `Nat.toDigits_eq_ite` instead
```

Pinning the version in `lean-toolchain` keeps the project working as Lean changes. When a project is moved to a newer version, warnings like this one say what to change.

**A project of your own.** `lake new myproofs` creates a new project in a folder `myproofs`, with its own `lakefile.toml`, a `lean-toolchain` set to the latest version of Lean, and a first Lean file to start from. (The first time, `lake` downloads that version of Lean.)

### Experimenting

There is no separate prompt in Lean, as there is in GHCi. Instead, `#eval` goes in a `.lean` file, on a line of its own, after the definitions it uses, and its result appears in the InfoView when the cursor is on that line. To experiment without changing the project's files, make a scratch file in the `Lean` folder that imports the file you want, for example

```lean
import HaskellCraft.Chapter9
open Chapter9

#eval mySum (doubleAll [1, 2, 3])
```

The `open` line lets you use the names in the file without the prefix `Chapter9.`. Because the scratch file isn't imported by `HaskellCraft.lean`, `lake build` ignores it. From the command line, `lake env lean Scratch.lean` checks the file and prints the results of its `#eval`s.

`#check` shows the type of a name or an expression, and `#print` shows a definition, as `#eval` shows a value:

```lean
#check mySum                    -- Chapter9.mySum : List Int → Int
#check @List.length_filter_le
```

The second shows the statement of a library theorem, `(List.filter p l).length ≤ l.length`; the `@` makes it show the implicit arguments too. Hovering over a name in any file shows the same information.

### When the editor gets confused

The editor checks the file that is open, as you type. While it is working, an orange bar shows beside the lines still being checked; when it has finished, errors are underlined in red. Now and then the red underlines stay even when the file is correct. This happens most often after a change to a file that the open file imports: the editor may report that the imports are out of date. The cure is to restart Lean on the file. Open the command palette (Ctrl+Shift+P, or Cmd+Shift+P on a Mac), search for **Restart File**, and run it. If that doesn't help, **Restart Server** restarts Lean for every open file, and running `lake build` brings the whole project up to date.

## Writing proofs in Lean

The earlier sections followed the book's proofs, one at a time. This section is about writing proofs of your own: how a Lean proof proceeds, how to find one, what the automatic tactics do and don't do, and some facts about propositions, Booleans and equality that come up again and again. Many of the points have appeared already, and the section brings them together.

### Goals and hypotheses

At every point in a proof there is a list of hypotheses, the facts that can be used, and a goal, the fact to be proved: in the InfoView, the hypotheses come first and the goal follows `⊢`. Most tactics work *backwards*, from the goal: they replace it by one or more goals that are simpler to prove. `induction` and `cases` replace a goal by one goal for each case, `funext` replaces an equation between functions by an equation between their values, and `intro` turns a goal `p → q` into the goal `q` with `p` as a new hypothesis. Other tactics work *forwards*, from the hypotheses: `have` proves a new fact and adds it to the hypotheses, and `simp … at h` simplifies the hypothesis `h`. [`Logic.lean`](HaskellCraft/Logic.lean) proves that implication is transitive by working backwards with `apply`. This version uses both directions:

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

**Working top-down.** It is rarely possible to write a proof from start to finish. Instead, set out its structure and leave the gaps as `sorry`, then fill them in one at a time, checking the goal of each gap in the InfoView, as in [Developing proofs step by step](#developing-proofs-step-by-step). For a proof with many cases, a final alternative `| _ => sorry` covers every case not yet written, so the cases can be done one by one:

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

### Finding a proof

The advice the book gives about finding proofs applies just as well in Lean.

- **Test before proving.** The book uses QuickCheck to check a property before trying to prove it (see [Testing and proof](https://simonjohnthompson.github.io/haskellcraft/9.html#testing-and-proof) in Chapter 9), since there is no point trying to prove something false. In Lean, `#eval` can test a property on as many examples as you care to write:

  ```lean
  #eval [[], [1], [1, 2, 3], [-4, 5, 0]].all
    (fun xs => mySum (doubleAll xs) == 2 * mySum xs)   -- true
  ```

  There are also property-testing libraries for Lean that work like QuickCheck, such as Plausible.
- **Find the proof on paper first**, in the book's style: write out `(base)`, `(ind)` and `(hyp)`, and simplify each side. Then translate it into Lean. If you know which definitions and which facts each step needs, you know what to give to `simp`.
- **Use lemmas.** When a proof gets stuck on a fact that is true but not obvious, prove the fact separately, as a lemma, and use it. This is how `reverse_append` used `append_nil` and `append_assoc` in [Chapter 9](#reverse-and--using-lemmas). Lemmas are to proofs what auxiliary functions are to programs.
- **Generalise.** When the induction hypothesis is too weak to finish the proof, prove a more general statement, as `shunt_shunt_nil` did for `rev_rev` in [Chapter 9](#generalizing-the-proof-goal). This is the proof counterpart of generalising a function, as when `rev` is defined using `shunt`, which has an extra argument, the accumulator.
- **Look in the library.** Lean's library contains a great many facts about its own types and functions. The functions in this project are its own, `myMap` and the rest, so library facts about `List.map` don't apply to them. But facts about numbers, and about Lean's own types such as `Option`, do, as `Int.mul_zero` did for `sum_doubleAll` and `Functor.map_map` did in Chapter 17. `exact?` searches the library for a fact that closes the goal: on the goal `(xs.filter p).length ≤ xs.length` it suggests `exact List.length_filter_le p xs`. Library names follow conventions that make them possible to guess: a name starts with the namespace of the main type or function, and then describes the statement, so `List.length_filter_le` says that the length of a filtered list is less than or equal to the length of the list, and `Nat.lt_succ_iff` that `a < b + 1` if and only if `a ≤ b`.

### Automation

Most of the proofs in this companion are finished by a few automatic tactics. It helps to know what each one does, and what it doesn't.

- **`simp`** rewrites the goal with equations, left to right, again and again, until none of them applies. `simp [f]` uses the defining equations of `f`, which Lean names `f.eq_1`, `f.eq_2` and so on: these are the book's `(f.1)`, `(f.2)`, and they are the main link between the book's proofs and the Lean ones. Plain `simp` also uses a large collection of library lemmas, marked for its use, while `simp only [f]` uses only the equations given. To see what `simp` actually used, write `simp?`, and it suggests the equivalent `simp only`. In the base case of `sum_doubleAll`, it suggests

  ```text
  simp only [doubleAll, mySum, Int.mul_zero]
  ```

  where `Int.mul_zero`, the fact that `a * 0 = 0`, comes from the library.
- **`omega`** proves facts of *linear* arithmetic over `Int` and `Nat`: equations and inequalities built from variables, constants, `+`, `-` and multiplication by constants. It uses the hypotheses as well as the goal, and it treats anything else, such as `mySum xs`, as an unknown number. This is how it can finish the goal above using `hyp`. It is needed because `simp` doesn't do this kind of arithmetic: on `2 * (a + b) = 2 * a + 2 * b`, `simp` makes no progress. But `omega` can't do non-linear arithmetic, such as `(a + b) * (a + b) = a * a + 2 * a * b + b * b`.
- **`decide`** proves a proposition by computing whether it is true, as in `2 + 2 ≠ 5` or `myLength [1, 2, 3] = 3`. It works only when there are no variables, so that there is something to compute.
- **`grind`** combines many kinds of reasoning, in the style of the automatic provers called SMT solvers: it assumes that the goal is false and looks for a contradiction. It can prove equations in arithmetic, including non-linear ones such as the one `omega` can't do, though its reasoning about inequalities is linear only. It can also use definitions it is given, so `grind [mySum, doubleAll]` proves both cases of `sum_doubleAll`. It is powerful, but when it fails, it is harder to see why than with `simp`. It is used in [`AdditionalChapter14.lean`](HaskellCraft/AdditionalChapter14.lean).

#### Recipes and chains of equations

Automation makes proofs short, but it hides the steps. The book's proof of `sum_doubleAll` simplifies each side of the induction step in a chain of equations, each justified by a definition or the hypothesis, until the two sides meet. The Lean proof is `simp` and `omega`. Both are correct, but only the book's shows *why* the result holds.

Lean can also write proofs the book's way, using `calc` for chains of equations. This version is `sum_doubleAll_book` in [`Chapter9.lean`](HaskellCraft/Chapter9.lean):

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

### Propositions, Booleans and equality

Lean distinguishes between two kinds of truth value, and the difference shows up in goals.

- **`Prop` and `Bool`.** `x = y` is a proposition, of type `Prop`, the kind of thing that theorems state and proofs prove. `x == y` is a Boolean, of type `Bool`, computed by the type's equality test, as in Haskell. When a `Bool` `b` is used where a proposition is expected, as in a theorem or an `if`, Lean reads it as `b = true`. `simp` turns `(x == y) = true` into `x = y`, so after simplification, tests written with `==` usually appear in goals as `=`:

  ```lean
  example (x y : Nat) (h : (x == y) = true) : x = y := by
    simp at h
    exact h
  ```

  This depends on `==` agreeing with `=`, which is true for the standard types. For a type of your own, `deriving DecidableEq` gives an equality test that agrees with `=`.
- **`rfl`** proves an equation whose two sides are the same, and also one whose two sides compute to the same value. `myLength [1, 2, 3] = 3` is proved by `rfl`, since the left-hand side computes to `3`. So was the base case of `append_nil`, in [Chapter 9](#reverse-and--using-lemmas): `[] +++ []` computes to `[]` by the first equation of `+++`.
- **Constructors.** Values built with different constructors of an `inductive` type are never equal: `[]` is never `x :: xs`, and `undef` is never `cons x xs`. And a constructor is *injective*: if `x :: xs = y :: ys`, then `x = y` and `xs = ys`. `simp` knows both facts. On a hypothesis `h : x :: xs = y :: ys`, `simp at h` gives `h : x = y ∧ xs = ys`, and on an equation between different constructors it gives `False`, which is how `reverse_append_fails` was finished in [Chapter 17](#reverse-and--a-result-that-fails).

### What's new: writing proofs

- **`have`** works forwards, adding a new fact to the hypotheses.
- **`| _ => sorry`** covers all the cases not yet written in an `induction` or `cases`.
- **`simp?`** shows which equations and lemmas `simp` used.
- **`decide`** proves a proposition with no variables by computing it.
- **`grind`** combines many kinds of automatic reasoning.
- **`calc`** writes a proof as a chain of equations, like the book's, and **`f.eq_1`, `f.eq_2`, …** are the defining equations of `f`.

## Appendix A: From Haskell to Lean

This appendix collects what you need to read the Lean files, and to translate Haskell definitions into Lean yourself. The examples are either from the project's files or in the same style.

### At a glance

| | Haskell | Lean |
|---|---|---|
| Type of a definition | `size :: Integer` | `def size : Int := …` |
| Value definition | `size = 12 + 13` | `def size : Int := 12 + 13` |
| Function with named arguments | `square x = x * x` | `def square (x : Int) : Int := x * x` |
| Function type | `Integer -> Integer` | `Int → Int` |
| Anonymous function | `\x -> x + 1` | `fun x => x + 1` |
| Operator section | `(+1)`, `(x +)` | `(· + 1)`, `(x + ·)` |
| Composition | `f . g` | `f ∘ g` (in this project, `f ∘' g`) |
| Empty list, cons | `[]`, `x : xs` | `[]`, `x :: xs` |
| List literal | `[1,2,3]` | `[1, 2, 3]` |
| Join lists | `xs ++ ys` | `xs ++ ys` (in this project, `xs +++ ys`) |
| Pair, pair type | `(x, y)`, `(a, b)` | `(x, y)`, `α × β` |
| Type variable | `a` | `α` |
| Integers, naturals | `Integer`, `Int` | `Int`, `Nat` |
| Booleans | `True`, `False` | `true`, `false` |
| Optional value | `Maybe a`: `Nothing`, `Just x` | `Option α`: `none`, `some x` |
| Equality test | `x == y` | `x == y` (and `x = y` is a proposition) |
| Conditional | `if b then e1 else e2` | `if b then e1 else e2` |
| Local definitions | `where`, `let` | `where`, `let` |
| New data type | `data` | `inductive` |
| Type class constraint | `Eq a =>` | `[BEq α]` |
| Comments | `--`, `{- … -}` | `--`, `/- … -/`, and `/-- … -/` for documentation |
| Interpreter | `ghci> e` | `#eval e`, in the file |

### Writing definitions

**`:=` and `=`.** A definition uses `:=`, read as "is defined to be". Lean keeps `=` for equality as a proposition, the kind of statement theorems make, and `==` for the Boolean test, as in Haskell. The type follows the name and any named arguments, before the `:=`:

```lean
def size : Int := 12 + 13

def square (x : Int) : Int := x * x
```

**Pattern matching.** A definition by pattern matching has no `:=`. Each equation starts with `|`, and its right-hand side follows `=>`:

```lean
def mySum : List Int → Int
  | []      => 0                     -- (sum.1)
  | x :: xs => x + mySum xs          -- (sum.2)
```

When a function matches on more than one argument, the patterns are separated by commas, where Haskell separates them with spaces:

```lean
def myAppend : List α → List α → List α
  | [],      zs => zs                  -- (++.1)
  | w :: ws, zs => w :: myAppend ws zs -- (++.2)
```

**Fixed parameters.** Only the arguments whose types come after the colon are matched. In

```lean
def myMap (f : α → β) : List α → List β
  | []      => []                 -- (map.1)
  | x :: xs => f x :: myMap f xs  -- (map.2)
```

`f` is named before the colon, so it is a fixed parameter: the equations match only on the list, and `f` is available in all of them.

**Guards.** Lean has no guards. A definition with guards becomes an `if`:

```haskell
max :: Integer -> Integer -> Integer
max x y
  | x >= y    = x
  | otherwise = y
```

```lean
def myMax (x y : Int) : Int :=
  if x ≥ y then x else y
```

More than two guards become a chain of `if … then … else if …`.

**Local definitions.** `let` works as in Haskell, and a `where` clause can define local functions after the body:

```lean
def sumSquares (n m : Int) : Int :=
  let sqN := n * n
  let sqM := m * m
  sqN + sqM

def sumSquares' (n m : Int) : Int := sq n + sq m
where
  sq (x : Int) : Int := x * x
```

**Totality.** Every function must be defined on all its inputs and must terminate, and Lean checks this when it accepts a definition. What to do when it doesn't is the subject of [When Lean won't accept a definition](#when-lean-wont-accept-a-definition).

### When Lean won't accept a definition

Haskell accepts any definition that is correctly typed. Lean also insists that every function is total: defined on every input, and terminating on every input. The reason is explained in [Why Lean works this way](#why-lean-works-this-way). So a definition that translates line for line from Haskell may still be rejected. There are two ways this can happen.

**Missing cases.** If a definition by pattern matching leaves out a case, Lean reports the missing patterns, as in `Missing cases: []`. Sometimes the case was forgotten, and it is enough to add it. Sometimes the Haskell function really is partial, as `head` is, giving an error on `[]`. Then the Lean version has to say what happens in that case: it can return an `Option`, with `none` for the missing case, or the function can take a default value as an extra argument.

**Termination.** Lean has to be able to see that every recursion stops. Definitions fall into three groups, according to the arguments of their recursive calls.

1. **Structural recursion.** Each recursive call is on a part of the input, given a name by a pattern: `xs` in `x :: xs`, `n` in `n + 1`, or the subtrees in `node x t1 t2`. This is a check on the text of the program, and Lean makes it without being told anything more. Most of the functions in Chapters 9 to 14 are like this.
2. **Recursion with a measure.** The argument of a recursive call is not a part of the input, but it is built from parts of it, either with constructors or with functions that are already defined. Then we have to give a *measure*, a number that goes down at each recursive call, using `termination_by`, and sometimes a proof that it does go down, using `decreasing_by`. `assoc` in [Chapter 14](#other-forms-of-proof-assoc) is an example, and so is `fact` with the test `n ≤ 0`, in [Why Lean works this way](#every-function-must-be-total).
3. **Nested recursion.** The argument of a recursive call depends on the *result* of an earlier recursive call. Showing that it is smaller then needs a fact about the function being defined, and Lean can't use that while the function is still being defined.

Quicksort is a good example of the second group. The book defines it like this:

```haskell
qSort []     = []
qSort (x:xs) = qSort [z|z<-xs,z<=x] ++ [x] ++ qSort [z|z<-xs,z>x]
```

The recursive calls are on lists that are not parts of `x:xs`, but are got from `xs` by filtering, so Lean can't see that they are shorter. We take the length of the list as the measure, and prove the one fact needed about filtering: it never makes a list longer. Using the project's own `myFilter`, from Chapter 11, the lemma is

```lean
theorem length_filter (p : α → Bool) (xs : List α) :
    (myFilter p xs).length ≤ xs.length := by
  induction xs with
  | nil => simp [myFilter]
  | cons x xs hyp =>
      simp only [myFilter]
      split <;> simp <;> omega
```

and the definition of quicksort is

```lean
def qSort : List Int → List Int
  | []      => []
  | x :: xs =>
      qSort (myFilter (· ≤ x) xs) ++ [x] ++ qSort (myFilter (· > x) xs)
termination_by xs => xs.length
decreasing_by all_goals simp [Nat.lt_succ_iff, length_filter]
```

`termination_by xs => xs.length` gives the measure. Lean is then left with one goal for each recursive call, saying that the argument is shorter than `x :: xs`. The first is

```text
⊢ (myFilter (fun x_1 => decide (x_1 ≤ x)) xs).length < xs.length + 1
```

and `decreasing_by` proves both, using `length_filter` and the fact `Nat.lt_succ_iff`, that `a < b + 1` is the same as `a ≤ b`. Now `#eval qSort [3, 1, 4, 1, 5, 9, 2, 6]` gives `[1, 1, 2, 3, 4, 5, 6, 9]`. (Lean's own `List.filter` works too, but Lean changes calls to it internally when it checks termination, which makes the goals harder to read.) The lemma is about `myFilter`, which was defined earlier, so it can be proved first and then used. That is what makes this the second group and not the third.

The third group is rarer, and harder. The classic example is McCarthy's 91 function, `f n = if n > 100 then n - 10 else f (f (n + 11))`, where the outer call's argument is the result of the inner call. In [`Expr.lean`](HaskellCraft/Expr.lean), both the simplifier and the parser are like this: for example, the parser calls itself on the text left over from an earlier call, which is shorter only because of what that earlier call did. The fact needed, that parsing never leaves more text than it was given, is built into the definition itself. The function returns its result together with a proof of the fact, using a *subtype*: a value of `{x : α // P x}` is a value `x` of type `α` together with a proof of `P x`.

There are other ways round a definition that Lean won't accept. One is *fuel*: an extra `Nat` argument that goes down by one at each call, which makes the recursion structural; the price is that every theorem about the function needs a proof that there was enough fuel. Another is a different algorithm whose recursion is simpler. The last resort is `partial def`, which Lean accepts without a termination proof, but then nothing can be proved about the function.

### Types

**Type variables** are written with Greek letters, `α`, `β`, `γ`, by convention. They don't have to be declared: in `def myLength : List α → Nat`, Lean adds `α` as an *implicit* argument, which it works out from the list it is given. It can also be declared explicitly, in braces:

```lean
def myLength' {α : Type} : List α → Nat
  | []      => 0
  | _ :: zs => 1 + myLength' zs
```

**Type classes** work much as in Haskell. A constraint such as `Eq a =>` becomes an argument in square brackets, here `[BEq α]`, which says that `α` has a Boolean equality `==`:

```lean
def myElem [BEq α] (x : α) : List α → Bool
  | []      => false
  | y :: ys => x == y || myElem x ys
```

**Data types** are defined with `inductive`, giving the type of each constructor. Constructors with no arguments can go on one line:

```lean
inductive Season where
  | spring | summer | autumn | winter
  deriving Repr, DecidableEq
```

`deriving` works like Haskell's: `Repr` lets `#eval` print values of the type, like `Show`, and `DecidableEq` gives an equality test, like `Eq`. The constructors' full names are `Season.spring` and so on. After `open Season`, the short names `spring` and so on can be used, as in the [Chapter 14 section](#trees).

**Namespaces.** Each file in the project puts its definitions in a namespace, as in

```lean
namespace Chapter9
…
end Chapter9
```

so that the full name of `mySum` is `Chapter9.mySum`. Another file can refer to it by its full name, or by its short name after `open Chapter9`. Namespaces let the files reuse names, such as `doubleAll`, which is defined on `List` in `Chapter9.lean` and on `PList` in `Chapter17.lean`.

### Operators

An operator is declared with its associativity and precedence, and the function it stands for:

```lean
infixr:65 " +++ " => myAppend
```

`infixr` makes `+++` associate to the right, as Haskell's `++` does; Lean's own `++` associates to the left. Precedences in Lean are on a larger scale than Haskell's 0 to 9: `+` and `++` have precedence 65, `*` has 70, and `::` has 67. They can differ from Haskell's in ways that matter. In Haskell, `:` and `++` have the same precedence, and associate to the right, so `w : xs ++ ys` means `w : (xs ++ ys)`. In Lean, `::` has precedence 67, so it binds more tightly than our `+++`, at 65, and `w :: xs +++ ys` means `(w :: xs) +++ ys`. The two have the same value, but they are different terms, and a proof has to deal with the term actually written.

When in doubt, `set_option pp.parens true` makes Lean show all the brackets in what it prints:

```lean
set_option pp.parens true in
#check fun (w : Nat) (xs ys : List Nat) => w :: xs +++ ys
```

```text
fun w xs ys => ((w :: xs) +++ ys) : Nat → ((List Nat) → ((List Nat) → (List Nat)))
```

### Numbers, characters and strings

**`Int` and `Nat`.** `Int` is Haskell's `Integer`: integers of any size. `Nat` is the natural numbers, `0`, `1`, `2`, …, and is the type of results such as lengths. Subtraction on `Nat` stops at `0`, so `(3 - 5 : Nat)` is `0`, while `(3 - 5 : Int)` is `-2`. This is a common source of surprises in proofs, though `omega` knows about it.

**Patterns on `Nat`.** A function on natural numbers matches on `0` and `n + 1`, where a Haskell definition often has a case for `n` and uses `n - 1` in its body:

```lean
def fac : Nat → Nat
  | 0     => 1                            -- (fac.1)
  | n + 1 => (n + 1) * fac n              -- (fac.2)
```

This is structural recursion, since `n` is a part of `n + 1`, so Lean accepts it without further argument.

**Floating point.** `Float` is machine floating point, as in Haskell. It has no useful algebraic laws (addition isn't even associative), so nothing much can be proved about it, and definitions using it are changed when they are translated. In `AdditionalChapter14.lean`, for example, the areas of shapes are calculated over any ordered field, in place of `Float`.

**Strings.** In Haskell, `String` is `[Char]`. In Lean, `String` is a type of its own, with its own `++`. `s.toList` gives the list of characters, so `"abc".toList` is `['a', 'b', 'c']`, and the library lemma `String.toList_append` says that `(s ++ t).toList = s.toList ++ t.toList`.

### Evaluation order

Lean evaluates strictly and Haskell lazily. As the [Chapter 17 section](#laziness-and-proof-chapter-17) explains, this doesn't affect the translation of definitions: the functions are pure, so if two orders of evaluation both give a value, it is the same value, and in Lean every function is total, so every order gives a value. Two further points are worth knowing about the Haskell side.

**Whether, not which.** Haskell is pure but not total, so the order of evaluation can change *whether* an expression has a value, but not *which* value it has. The book's example, from Chapter 17, is `const 17 undef`. Lazy evaluation never looks at the second argument of `const`, and gives `17`; strict evaluation evaluates `undef` first, and never finishes. Lazy evaluation is the safest order: if any order of evaluation gives a value, lazy evaluation does too. (This is the *standardisation theorem* of the lambda calculus.) In Lean the question doesn't arise, since every function is total.

**Where evaluation shows through.** Two features of Haskell can tell apart things that the equations say are the same. `unsafePerformIO` runs input/output inside an ordinary expression, so that the effects happen when, and whether, the expression is evaluated, and replacing equals by equals is no longer safe. And `seq` evaluates its first argument before returning its second. A function written as `\x -> …` counts as evaluated already, so `seq (\x -> undefined x) ()` gives `()`, but `seq undefined ()` is undefined. The two functions give the same result on every argument, but `seq` distinguishes them, so extensionality, as the book states it in Chapter 11, holds only for defined functions. Lean has escape hatches too, such as `unsafe` definitions, `implemented_by`, which replaces the code that is run, and `IO`, but they affect only the compiled code that runs when you use `#eval`, never what can be proved.

### Typing symbols

Lean uses mathematical symbols, which the editor lets you type with a backslash and a short name: typing `\a` gives `α`, for instance. If you hover over a symbol in a file, the editor shows how to type it. The ones used in this companion are:

| Symbol | Type | Meaning |
|---|---|---|
| `α` `β` `γ` | `\a` `\b` `\g` | type variables |
| `→` | `\to` or `\r` | function type, implication |
| `∘` | `\comp` or `\circ` | composition |
| `·` | `\.` | the gap in `(· + 1)`; the focusing dot |
| `×` | `\times` or `\x` | pair type |
| `≤` `≥` `≠` | `\le` `\ge` `\ne` | comparisons |
| `∀` `∃` | `\all` `\ex` | for all, there exists |
| `∧` `∨` `¬` `↔` | `\and` `\or` `\not` `\iff` | and, or, not, if and only if |
| `⟨` `⟩` | `\<` `\>` | building and taking apart pairs |
| `←` | `\l` | rewriting right to left, as in `← append_assoc` |
| `⊢` | `\|-` | the goal, in the InfoView |

## Appendix B: Tactics and commands

This appendix lists the tactics used in this companion and in the Lean files, with what each does and where it is first explained or used. The first table covers the tactics in the main body of the companion; the second, those that appear only in the Lean files; and the third, the commands and keywords that are not tactics.

### Tactics in the companion

| Tactic | What it does | First explained |
|-------------|------------------------|-------------|
| `by` | Starts a proof written as a sequence of tactics | [A first example](#a-first-example) |
| `induction x with` | Structural induction on `x`: one case for each constructor, with an induction hypothesis for each recursive argument | [A first example](#a-first-example) |
| `induction x generalizing y with` | Induction in which the hypothesis holds for every `y`, not just one | [Generalizing the proof goal](#generalizing-the-proof-goal) |
| `induction x using f.induct with` | Induction following the recursion of the function `f`, one case for each of its equations | [Other forms of proof: `assoc`](#other-forms-of-proof-assoc) |
| `cases x with` | One case for each constructor of `x`, with no induction hypotheses | [The `Maybe` type](#the-maybe-type) |
| `cases h : e with` | Splits on the value of `e`, naming the fact `h : e = …` in each case | [`map` and `filter`](#map-and-filter) |
| `split` | Splits a goal containing `if … then … else`, or a `match`, into one goal for each branch | [The `Maybe` type](#the-maybe-type) |
| `intro h` | Assumes the left-hand side of an implication, or names the variable of a `∀`, as `h` | [Proofs are programs](#proofs-are-programs) |
| `have h : P := …` | Proves `P` and adds it to the hypotheses as `h` | [A result that fails](#reverse-and--a-result-that-fails) |
| `funext x` | Turns an equation between functions into an equation between their values at `x` | [Composition and extensionality](#composition-and-extensionality) |
| `congr 1` | Reduces an equation between two applications of a function to equations between their arguments | [`sum` and `doubleAll` for fp-lists](#sum-and-doubleall-for-fp-lists) |
| `simp [f, h]` | Rewrites the goal repeatedly with the equations of `f`, the fact `h`, and the library's simp lemmas | [A first example](#a-first-example) |
| `simp only [f, h]` | As `simp`, but with only the equations listed | [`length` and `++`](#length-and-) |
| `simp … at h` | Simplifies the hypothesis `h` instead of the goal | [`map` and `filter`](#map-and-filter) |
| `simp?` | Runs `simp`, and suggests the equivalent `simp only` | [Automation](#automation) |
| `rw [e]`, `rw [← e]` | Rewrites once with the equation `e`, left to right, or with `←`, right to left | [Other forms of proof: `assoc`](#other-forms-of-proof-assoc) |
| `exact e` | Closes the goal with `e`, which proves it exactly | [`map` and composition](#map-and-composition) |
| `rfl` | Proves an equation whose two sides are the same, or compute to the same value | [Using lemmas](#reverse-and--using-lemmas) |
| `calc` | Proves an equation by a chain of steps, each with its own proof | [Recipes and chains of equations](#recipes-and-chains-of-equations) |
| `omega` | Proves facts of linear arithmetic over `Int` and `Nat`, using the hypotheses | [A first example](#a-first-example) |
| `decide` | Proves a proposition with no variables by computing it | [Automation](#automation) |
| `grind` | Combines many kinds of automatic reasoning, including arithmetic | [Automation](#automation) |
| `exact?` | Searches the library for a fact that closes the goal | [Finding a proof](#finding-a-proof) |
| `sorry` | Stands in for a missing proof, with a warning | [Developing proofs step by step](#developing-proofs-step-by-step) |
| `\| _ => sorry` | As the last case of `induction` or `cases`, stands in for every case not yet written | [Goals and hypotheses](#goals-and-hypotheses) |
| `rename_i x y` | Names the inaccessible variables, marked `✝`, in order | [Goals and hypotheses](#goals-and-hypotheses) |
| `·` | Focuses on the first goal, which must be finished before the next `·` | [Other forms of proof: `assoc`](#other-forms-of-proof-assoc) |
| `t1 <;> t2` | Runs `t1`, then `t2` on every goal that `t1` produces | [`map` and `filter`](#map-and-filter) |
| `t1; t2` | Runs `t1`, then `t2`, on the same line | [Other forms of proof: `assoc`](#other-forms-of-proof-assoc) |
| `all_goals t` | Runs `t` on every goal | [Other forms of proof: `assoc`](#other-forms-of-proof-assoc) |

### Tactics in the Lean files

These appear in the Lean files, but not in the main body of the companion. Most are for the logic of `∧`, `∨`, `∃` and `↔`, which [`Logic.lean`](HaskellCraft/Logic.lean) introduces with examples.

| Tactic | What it does | Used in |
|-------------|------------------------|-------------|
| `apply f` | Works backwards: to prove `q` using `f : p → q`, it is enough to prove `p` | `Logic.lean`, `Streams.lean` |
| `constructor` | Splits a goal `A ∧ B`, or `A ↔ B`, into two goals | `Logic.lean`, `AdditionalChapter9.lean` |
| `left`, `right` | Proves `A ∨ B` by proving `A`, or by proving `B` | `Expr.lean` |
| `obtain ⟨x, h⟩ := e` | Takes apart a fact `e` that is an `∧` or an `∃` | `Logic.lean`, `Expr.lean` |
| `rcases h with h1 \| h2` | Takes apart a hypothesis, giving one case for each side of an `∨` | `Expr.lean`, `Streams.lean` |
| `rintro` | `intro` and `rcases` together; `rintro rfl` introduces `x = a` and replaces `x` by `a` everywhere | `Expr.lean`, `Streams.lean` |
| `refine ⟨?_, ?_⟩` | Gives part of a proof, leaving a goal for each `?_` | `Expr.lean` |
| `by_cases h : p` | Splits on whether `p` holds, with `h : p` in one case and `h : ¬p` in the other | `AdditionalChapter11.lean` |
| `simp_all` | Simplifies the goal and every hypothesis, using each to simplify the others | `AdditionalChapter9.lean` |
| `simpa [f] using e` | Simplifies both the goal and `e`, then closes the goal with `e` | `Expr.lean` |
| `unfold f` | Replaces `f` by its definition, one step | `Expr.lean` |
| `show P` | Restates the goal as `P`, which must be the same by definition | `Expr.lean` |
| `conv` | Rewrites in one chosen part of the goal | `Streams.lean` |
| `fun_induction f x` | Induction following the recursion of `f`, like `induction x using f.induct` | `Expr.lean` |
| `induction n using Nat.strongRecOn` | Strong induction: the hypothesis holds for every smaller number, not just `n - 1` | `Expr.lean` |

### Commands and keywords

| Command | What it does | First explained |
|-------------|------------------------|-------------|
| `def`, `theorem` | Define a function or value, and state and prove a theorem | [A first example](#a-first-example) |
| `example` | States and proves a result without naming it | [A result that fails](#reverse-and--a-result-that-fails) |
| `inductive`, `open`, `namespace` | Define a type, use short names, group definitions | [Appendix A: Types](#types) |
| `infixr`, `infixl` | Declare an operator | [Appendix A: Operators](#operators) |
| `termination_by`, `decreasing_by` | Give a measure for a recursive definition, and prove that it decreases | [Other forms of proof: `assoc`](#other-forms-of-proof-assoc) |
| `partial def` | Defines a function without a termination proof; it can be run, but not reasoned about | [Every function must be total](#every-function-must-be-total) |
| `#eval e` | Evaluates `e`, showing the result in the InfoView | [Experimenting](#experimenting) |
| `#check e` | Shows the type of `e` | [Experimenting](#experimenting) |
| `#print f` | Shows the definition of `f`, including the program a tactic proof builds | [Proofs are programs](#proofs-are-programs) |
| `#print axioms t` | Shows what the theorem `t` depends on, including any `sorry` | [What Lean checks](#what-lean-checks-and-what-it-doesnt) |
| `set_option pp.parens true` | Makes Lean show all the brackets in what it prints | [Appendix A: Operators](#operators) |

## Appendix C: Further examples

The Lean files contain more than the main body of this companion covers: the book's exercises, nearly all proved, in the `Additional….lean` files, and a larger example, `Expr.lean`. This appendix is a guide to them, pointing out what each contains that is new. The tactics they use are all listed in [Appendix B](#appendix-b-tactics-and-commands).

### The exercises

**[`AdditionalChapter9.lean`](HaskellCraft/AdditionalChapter9.lean)** proves the Chapter 9 exercises: associativity of `||`, facts about `elem` and `++`, arithmetic on `Nat`, and `zip` and `unzip`. The `elem` theorems are about lists of any type with an equality test, `[BEq α]`. To prove anything about `==`, they also need `[LawfulBEq α]`, which says that `x == y` is `true` exactly when `x = y`. With it, `simp` can turn the Boolean test into an equation; without it, `==` could be any function at all.

**[`AdditionalChapter11.lean`](HaskellCraft/AdditionalChapter11.lean)** proves equations between functions, by extensionality: for `flip`, `curry` and `uncurry`, `iter`, and the idempotence of `abs` and `signum`. It also contains the proofs about `foldr` and `++` described in [Libraries of theorems](#libraries-of-theorems), and the special case for `sum`.

**[`AdditionalChapter14.lean`](HaskellCraft/AdditionalChapter14.lean)** has the widest range.

- `weather_newWeather` shows that two definitions of a function on seasons are equal. After `funext s`, `cases s <;> rfl` checks each of the four seasons by computation.
- `Shape` and `area` use any ordered field in place of `Float`, about which nothing can be proved. Here `grind` does the arithmetic. `area_not_nonneg` shows, with a counterexample, a rectangle with a negative side, that not every area is non-negative, and the theorems after it prove that areas are non-negative under the right conditions.
- `filter_append` shows the precedence of `::` and `+++` at work, as described in [Appendix A](#operators).
- `GTree`, trees with any number of subtrees, is a *nested* type: its definition refers to `List (GTree α)`. Functions on it come in pairs defined together in a `mutual` block, one on trees and one on lists of trees, each calling the other. The theorems about them come in pairs too, and they are proved as recursive functions, which is possible because a proof is a program, as explained in [Why Lean works this way](#proofs-are-programs):

  ```lean
  mutual
  theorem map_flatten (f : α → β) :
      (t : GTree α) → myMap f (flatten t) = flatten (mapGTree f t)
    | leaf x   =>
        by simp [myMap,flatten,mapGTree]
    | gnode ts =>
        by simp [flatten,
                 map_flattenForest f ts,  -- induction
                 mapGTree]

  theorem map_flattenForest (f : α → β) :
      (ts : List (GTree α)) →
        myMap f (flattenForest ts) = flattenForest (mapForest f ts)
    | []      =>
        by simp [mapForest,flattenForest,myMap]
    | t :: ts =>
        by simp [flattenForest, map_append, mapForest,
                 map_flattenForest f ts, -- induction
                 map_flatten f t]        -- induction
  end
  ```

  Each theorem is defined by cases, like a function, and the calls to the theorems on smaller arguments, marked `-- induction`, are the induction hypotheses. Lean checks that the recursion terminates, so this is a proof by structural induction, written out by hand.

**[`AdditionalChapter17.lean`](HaskellCraft/AdditionalChapter17.lean)** proves the exercises on fp-lists, each by an induction with the two base cases `nil` and `undef`. `rev_rev_fails` is another result that doesn't hold for fp-lists, refuted with a counterexample like `reverse_append_fails` in the [Chapter 17 section](#reverse-and--a-result-that-fails). The theorems about indexing need more structure: `map_index` uses `generalizing` and then `cases` on the index, so that the hypothesis can be used at the index one smaller; `zipWith_index` uses `cases` on a second list inside the induction; and `filter_filter` combines two `by_cases` with `<;>`, giving four cases.

**[`AdditionalStreams.lean`](HaskellCraft/AdditionalStreams.lean)** contains exercises on infinite lists, using the streams of `Streams.lean`. Unlike the other exercise files, it leaves them with `sorry`, to be proved by induction on indices or by coinduction.

### A larger example: `Expr.lean`

[`Expr.lean`](HaskellCraft/Expr.lean) is a translation of the book's program `Expr.hs`, about arithmetical expressions with variables:

```lean
inductive Expr where
  | num : Int → Expr
  | var : Char → Expr
  | add : Expr → Expr → Expr
  | mul : Expr → Expr → Expr
```

It defines a printer, `print`, and a parser, `parse`; evaluation, `eval`, with the values of the variables given by an environment; a compiler, `compile`, to the instructions of a simple stack machine, with `run` to run them; and a simplifier, `simplify`. Where the Haskell functions are partial, as `parse` and `run` are, the Lean versions return an `Option`. The file proves three theorems about these functions, each of which brings in something new.

#### Compiler correctness

The first theorem says that compiling an expression and running the code gives the value of the expression:

```lean
theorem execute_eval (env : Env) (e : Expr) :
    execute env e = some (eval env e)
```

As with `rev_rev` in [Chapter 9](#generalizing-the-proof-goal), this can't be proved by induction directly. `run` takes the rest of the program and the stack as arguments, and the induction hypotheses need to hold for any program and stack, so the theorem is generalised:

```lean
theorem run_compile (env : Env) (e : Expr) (cont : Program) (stack : Stack) :
    run (compile e ++ cont) env stack = run cont env (eval env e :: stack)
```

Running the code for `e` followed by `cont` is running `cont` with the value of `e` on top of the stack. This is proved by induction on `e`, generalising `cont` and `stack`, and `execute_eval` follows by taking both to be empty.

This pair also shows how far a `sorry` reaches. If `run_compile` is left with `sorry`, Lean warns about it, but not about `execute_eval`, which uses it. `#print axioms` gives it away:

```text
'Expressions.execute_eval' depends on axioms: [propext, sorryAx]
```

#### Simplification: nested recursion

`simplify` is an example of the nested recursion described in [Appendix A](#when-lean-wont-accept-a-definition). It simplifies the two parts of an expression and then may simplify the result again, and that terminates only because simplifying never makes an expression bigger. That is a fact about `simplify` itself, which Lean can't use while `simplify` is being defined. So the work is done by a function `simp'` that returns the simplified expression together with a proof of that fact, as a value of a *subtype*:

```lean
def simp' (e : Expr) : {e' : Expr // NoBigger e' e} := …

def simplify (e : Expr) : Expr := (simp' e).1
```

A value of the subtype `{x : α // P x}` is a pair of a value `x` and a proof of `P x`. It is built with `⟨x, proof⟩`, and `.1` takes out the value. `simplify` throws the proof away.

The theorem that simplifying doesn't change the value of an expression is proved by `fun_induction simp' e`, which, like `induction ex using assoc.induct` in [Chapter 14](#other-forms-of-proof-assoc), follows the recursion of the function: there is one case for each equation of `simp'`, twelve in all, named `case1` to `case12` in the order of the equations. Two things need care here.

- In each case, the names given after `| caseN` are bound in order: first the variables of that equation, then its local definitions (its `let`s), then the induction hypotheses. Giving the wrong number of names is easy, and then a name meant for a hypothesis may be given to a local definition. The InfoView shows which is which.
- `simp` doesn't unfold local definitions such as `r := simp' e1` unless it is told to, with `simp +zetaDelta`.

#### Parsing and printing: a round trip

The third theorem says that parsing a printed expression gives the expression back. It is the longest proof in the project, and it shows the advice in [Finding a proof](#finding-a-proof) at work.

**Test first.** Before the theorem was stated, it was tested with `#eval` on thousands of examples, and the testing found that it is false as it stands: `print (var 'A')` is `"A"`, but `parse` reads only lower-case letters as variables, and reads `"A"` as the number `0`. So the theorem has a hypothesis, `lowerVars e`, that all the variables in `e` are lower case:

```lean
theorem parse_print (e : Expr) (hv : lowerVars e) :
    parse (print e).toList = some (e, [])
```

`print` produces a `String`, and `parse` works on a list of characters, so the theorem is about `(print e).toList`.

**Generalise.** An induction on `e` needs to know how each part of the expression is parsed when it is followed by the rest of the text, so the theorem is generalised to an expression followed by any text `rest`. This brings a new hypothesis with it. If `num 1` is followed by the text `"2"`, the parser reads the number `12`, so the text that follows must not start with a digit. The general theorem, `parse_print_gen`, assumes `okNext rest`, which says just that.

**Lemmas.** The induction needs about a dozen lemmas first, about digits, about numbers, and about `parse`. Several of them use facts from Lean's library about decimal digits, such as `Nat.toList_repr`, which says what the digits of a number are, and `Nat.toDigits_eq_ite`, which splits off its last digit. That lemma leads to an induction on the number in which the hypothesis is needed for `n / 10`, not just `n - 1`. This needs *strong* induction, `induction n using Nat.strongRecOn`, which gives a hypothesis for every smaller number.

**Unfolding `parse`.** `parse` is defined using `parse'`, which, like `simp'`, returns a proof along with its result. `parse'` is defined by well-founded recursion, and `simp [parse']` doesn't unfold it one step, but `rw [parse'.eq_def]` does. The `match` in its definition then appears in the goal, and `split` gives one goal for each branch. Because the result of `parse' s` contains a proof about `s`, Lean sometimes can't rewrite `s` inside it, and the error message is "motive is not type correct". The way round it is to rewrite while the goal is still about `parse`, and only then unfold `parse` to `parse'`.

**Logic.** The lemmas use the tactics for `∧`, `∃` and `↔` listed in [Appendix B](#tactics-in-the-lean-files): `obtain` to take apart facts, `refine` to split a goal into parts, and `rintro rfl` to replace a variable by its value. One example is `digit_not_letter`, which proves that a digit is not `'('`, not a letter, and not `'-'`. For particular characters `decide` could do this, by computing, but here the character `c` is a variable, so there is nothing to compute, and the proof has to use what is known about `c`. A fact of the form `A ↔ B` is used in one direction with `.mp`, from `A` to `B`, or `.mpr`, from `B` to `A`, as in `parse_eq_some.mp`.

**Booleans and propositions.** `lowerVars` tests a variable with `'a' ≤ v && v ≤ 'z'`. Here `'a' ≤ v` is a proposition, but `&&` combines Booleans, so Lean converts each proposition to a Boolean with the function `decide`, and the hypothesis `lowerVars (var v)` appears in the InfoView as

```text
h : (decide ('a' ≤ v) && decide (v ≤ 'z')) = true
```

This is the boundary between `Prop` and `Bool` that [Propositions, Booleans and equality](#propositions-booleans-and-equality) describes, crossed the other way. `simp at h` turns it back into the proposition `'a' ≤ v ∧ v ≤ 'z'`.

