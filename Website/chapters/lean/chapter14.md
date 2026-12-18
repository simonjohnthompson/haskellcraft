# Proofs about algebraic types: Chapter 14

The [last section of Chapter 14](../14.md#reasoning-about-algebraic-types) carries structural induction over from lists to other algebraic types. For each constructor there is a case to prove, and for each recursive argument of a constructor there is an induction hypothesis. There are three examples. The first, about trees, has two induction hypotheses. The second, about `Maybe`, has none, so it is a proof by cases. The third, about a function `assoc` that rearranges expressions, needs a different kind of induction altogether, because `assoc` is not defined by primitive recursion. The Lean code is in [`Chapter14.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/Chapter14.lean).

## Trees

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

The book [proves](../14.md#structural-induction-over-trees) that collapsing a tree and then mapping over the list gives the same result as mapping over the tree and then collapsing it:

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

## The `Maybe` type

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

`Maybe` is not recursive, so, as the book [says](../14.md#structural-induction-over-the-maybe-type), induction over it is just proof by cases, with no induction hypotheses. The example is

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

## Other forms of proof: `assoc`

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

The book's function [`assoc`](../14.md#rearranging-expressions) rearranges an expression so that additions are nested to the right. Its first equation is not primitive recursive: it calls `assoc` on a rearranged expression, not on a part of the original one. The book argues that `assoc` terminates nonetheless, because the rearrangement keeps the number of `Add`s the same but reduces the number of them nested to the left at the top of the expression.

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

The book then [proves](../14.md#other-forms-of-proof) that rearranging an expression does not change its value:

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

## What's new in Chapter 14

- **`inductive`** defines a type, as `data` does in Haskell, with each constructor given with its type. **`open`** lets us use the constructors' short names.
- **`induction`** works for any `inductive` type, giving one case per constructor and one hypothesis per recursive argument.
- **`cases x with`** splits the proof on the constructors of `x`, with no induction hypotheses.
- **`split`** splits a goal containing `if … then … else` into two goals, one for each branch.
- **`termination_by`** gives a measure that decreases on each recursive call, and **`decreasing_by`** proves that it does.
- **`f.induct`** is the induction principle that follows the recursion of `f`, used as `induction x using f.induct`.
- **`rw [eq]`** rewrites once with an equation, left to right.
- **`·`** focuses on one goal at a time, when a tactic leaves several.
- **`;`** runs two tactics one after the other, and **`all_goals t`** runs `t` on every goal.

