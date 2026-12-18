# Appendix A: From Haskell to Lean

This appendix collects what you need to read the Lean files, and to translate Haskell definitions into Lean yourself. The examples are either from the project's files or in the same style.

## At a glance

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

## Writing definitions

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

## When Lean won't accept a definition

Haskell accepts any definition that is correctly typed. Lean also insists that every function is total: defined on every input, and terminating on every input. The reason is explained in [Why Lean works this way](why-lean.md). So a definition that translates line for line from Haskell may still be rejected. There are two ways this can happen.

**Missing cases.** If a definition by pattern matching leaves out a case, Lean reports the missing patterns, as in `Missing cases: []`. Sometimes the case was forgotten, and it is enough to add it. Sometimes the Haskell function really is partial, as `head` is, giving an error on `[]`. Then the Lean version has to say what happens in that case: it can return an `Option`, with `none` for the missing case, or the function can take a default value as an extra argument.

**Termination.** Lean has to be able to see that every recursion stops. Definitions fall into three groups, according to the arguments of their recursive calls.

1. **Structural recursion.** Each recursive call is on a part of the input, given a name by a pattern: `xs` in `x :: xs`, `n` in `n + 1`, or the subtrees in `node x t1 t2`. This is a check on the text of the program, and Lean makes it without being told anything more. Most of the functions in Chapters 9 to 14 are like this.
2. **Recursion with a measure.** The argument of a recursive call is not a part of the input, but it is built from parts of it, either with constructors or with functions that are already defined. Then we have to give a *measure*, a number that goes down at each recursive call, using `termination_by`, and sometimes a proof that it does go down, using `decreasing_by`. `assoc` in [Chapter 14](chapter14.md#other-forms-of-proof-assoc) is an example, and so is `fact` with the test `n ≤ 0`, in [Why Lean works this way](why-lean.md#every-function-must-be-total).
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

The third group is rarer, and harder. The classic example is McCarthy's 91 function, `f n = if n > 100 then n - 10 else f (f (n + 11))`, where the outer call's argument is the result of the inner call. In [`Expr.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/Expr.lean), both the simplifier and the parser are like this: for example, the parser calls itself on the text left over from an earlier call, which is shorter only because of what that earlier call did. The fact needed, that parsing never leaves more text than it was given, is built into the definition itself. The function returns its result together with a proof of the fact, using a *subtype*: a value of `{x : α // P x}` is a value `x` of type `α` together with a proof of `P x`.

There are other ways round a definition that Lean won't accept. One is *fuel*: an extra `Nat` argument that goes down by one at each call, which makes the recursion structural; the price is that every theorem about the function needs a proof that there was enough fuel. Another is a different algorithm whose recursion is simpler. The last resort is `partial def`, which Lean accepts without a termination proof, but then nothing can be proved about the function.

## Types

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

`deriving` works like Haskell's: `Repr` lets `#eval` print values of the type, like `Show`, and `DecidableEq` gives an equality test, like `Eq`. The constructors' full names are `Season.spring` and so on. After `open Season`, the short names `spring` and so on can be used, as in the [Chapter 14 section](chapter14.md#trees).

**Namespaces.** Each file in the project puts its definitions in a namespace, as in

```lean
namespace Chapter9
…
end Chapter9
```

so that the full name of `mySum` is `Chapter9.mySum`. Another file can refer to it by its full name, or by its short name after `open Chapter9`. Namespaces let the files reuse names, such as `doubleAll`, which is defined on `List` in `Chapter9.lean` and on `PList` in `Chapter17.lean`.

## Operators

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

## Numbers, characters and strings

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

## Evaluation order

Lean evaluates strictly and Haskell lazily. As the [Chapter 17 section](chapter17.md) explains, this doesn't affect the translation of definitions: the functions are pure, so if two orders of evaluation both give a value, it is the same value, and in Lean every function is total, so every order gives a value. Two further points are worth knowing about the Haskell side.

**Whether, not which.** Haskell is pure but not total, so the order of evaluation can change *whether* an expression has a value, but not *which* value it has. The book's example, from Chapter 17, is `const 17 undef`. Lazy evaluation never looks at the second argument of `const`, and gives `17`; strict evaluation evaluates `undef` first, and never finishes. Lazy evaluation is the safest order: if any order of evaluation gives a value, lazy evaluation does too. (This is the *standardisation theorem* of the lambda calculus.) In Lean the question doesn't arise, since every function is total.

**Where evaluation shows through.** Two features of Haskell can tell apart things that the equations say are the same. `unsafePerformIO` runs input/output inside an ordinary expression, so that the effects happen when, and whether, the expression is evaluated, and replacing equals by equals is no longer safe. And `seq` evaluates its first argument before returning its second. A function written as `\x -> …` counts as evaluated already, so `seq (\x -> undefined x) ()` gives `()`, but `seq undefined ()` is undefined. The two functions give the same result on every argument, but `seq` distinguishes them, so extensionality, as the book states it in Chapter 11, holds only for defined functions. Lean has escape hatches too, such as `unsafe` definitions, `implemented_by`, which replaces the code that is run, and `IO`, but they affect only the compiled code that runs when you use `#eval`, never what can be proved.

## Typing symbols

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

