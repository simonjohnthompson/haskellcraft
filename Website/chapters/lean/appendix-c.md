# Appendix C: Further examples

The Lean files contain more than the main body of this companion covers: the book's exercises, nearly all proved, in the `Additional….lean` files, and a larger example, `Expr.lean`. This appendix is a guide to them, pointing out what each contains that is new. The tactics they use are all listed in [Appendix B](appendix-b.md).

## The exercises

**[`AdditionalChapter9.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/AdditionalChapter9.lean)** proves the Chapter 9 exercises: associativity of `||`, facts about `elem` and `++`, arithmetic on `Nat`, and `zip` and `unzip`. The `elem` theorems are about lists of any type with an equality test, `[BEq α]`. To prove anything about `==`, they also need `[LawfulBEq α]`, which says that `x == y` is `true` exactly when `x = y`. With it, `simp` can turn the Boolean test into an equation; without it, `==` could be any function at all.

**[`AdditionalChapter11.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/AdditionalChapter11.lean)** proves equations between functions, by extensionality: for `flip`, `curry` and `uncurry`, `iter`, and the idempotence of `abs` and `signum`. It also contains the proofs about `foldr` and `++` described in [Libraries of theorems](chapter11.md#libraries-of-theorems), and the special case for `sum`.

**[`AdditionalChapter14.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/AdditionalChapter14.lean)** has the widest range.

- `weather_newWeather` shows that two definitions of a function on seasons are equal. After `funext s`, `cases s <;> rfl` checks each of the four seasons by computation.
- `Shape` and `area` use any ordered field in place of `Float`, about which nothing can be proved. Here `grind` does the arithmetic. `area_not_nonneg` shows, with a counterexample, a rectangle with a negative side, that not every area is non-negative, and the theorems after it prove that areas are non-negative under the right conditions.
- `filter_append` shows the precedence of `::` and `+++` at work, as described in [Appendix A](appendix-a.md#operators).
- `GTree`, trees with any number of subtrees, is a *nested* type: its definition refers to `List (GTree α)`. Functions on it come in pairs defined together in a `mutual` block, one on trees and one on lists of trees, each calling the other. The theorems about them come in pairs too, and they are proved as recursive functions, which is possible because a proof is a program, as explained in [Why Lean works this way](why-lean.md#proofs-are-programs):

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

**[`AdditionalChapter17.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/AdditionalChapter17.lean)** proves the exercises on fp-lists, each by an induction with the two base cases `nil` and `undef`. `rev_rev_fails` is another result that doesn't hold for fp-lists, refuted with a counterexample like `reverse_append_fails` in the [Chapter 17 section](chapter17.md#reverse-and--a-result-that-fails). The theorems about indexing need more structure: `map_index` uses `generalizing` and then `cases` on the index, so that the hypothesis can be used at the index one smaller; `zipWith_index` uses `cases` on a second list inside the induction; and `filter_filter` combines two `by_cases` with `<;>`, giving four cases.

**[`AdditionalStreams.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/AdditionalStreams.lean)** contains exercises on infinite lists, using the streams of `Streams.lean`. Unlike the other exercise files, it leaves them with `sorry`, to be proved by induction on indices or by coinduction.

## A larger example: `Expr.lean`

[`Expr.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/Expr.lean) is a translation of the book's program `Expr.hs`, about arithmetical expressions with variables:

```lean
inductive Expr where
  | num : Int → Expr
  | var : Char → Expr
  | add : Expr → Expr → Expr
  | mul : Expr → Expr → Expr
```

It defines a printer, `print`, and a parser, `parse`; evaluation, `eval`, with the values of the variables given by an environment; a compiler, `compile`, to the instructions of a simple stack machine, with `run` to run them; and a simplifier, `simplify`. Where the Haskell functions are partial, as `parse` and `run` are, the Lean versions return an `Option`. The file proves three theorems about these functions, each of which brings in something new.

### Compiler correctness

The first theorem says that compiling an expression and running the code gives the value of the expression:

```lean
theorem execute_eval (env : Env) (e : Expr) :
    execute env e = some (eval env e)
```

As with `rev_rev` in [Chapter 9](chapter9.md#generalizing-the-proof-goal), this can't be proved by induction directly. `run` takes the rest of the program and the stack as arguments, and the induction hypotheses need to hold for any program and stack, so the theorem is generalised:

```lean
theorem run_compile (env : Env) (e : Expr) (cont : Program) (stack : Stack) :
    run (compile e ++ cont) env stack = run cont env (eval env e :: stack)
```

Running the code for `e` followed by `cont` is running `cont` with the value of `e` on top of the stack. This is proved by induction on `e`, generalising `cont` and `stack`, and `execute_eval` follows by taking both to be empty.

This pair also shows how far a `sorry` reaches. If `run_compile` is left with `sorry`, Lean warns about it, but not about `execute_eval`, which uses it. `#print axioms` gives it away:

```text
'Expressions.execute_eval' depends on axioms: [propext, sorryAx]
```

### Simplification: nested recursion

`simplify` is an example of the nested recursion described in [Appendix A](appendix-a.md#when-lean-wont-accept-a-definition). It simplifies the two parts of an expression and then may simplify the result again, and that terminates only because simplifying never makes an expression bigger. That is a fact about `simplify` itself, which Lean can't use while `simplify` is being defined. So the work is done by a function `simp'` that returns the simplified expression together with a proof of that fact, as a value of a *subtype*:

```lean
def simp' (e : Expr) : {e' : Expr // NoBigger e' e} := …

def simplify (e : Expr) : Expr := (simp' e).1
```

A value of the subtype `{x : α // P x}` is a pair of a value `x` and a proof of `P x`. It is built with `⟨x, proof⟩`, and `.1` takes out the value. `simplify` throws the proof away.

The theorem that simplifying doesn't change the value of an expression is proved by `fun_induction simp' e`, which, like `induction ex using assoc.induct` in [Chapter 14](chapter14.md#other-forms-of-proof-assoc), follows the recursion of the function: there is one case for each equation of `simp'`, twelve in all, named `case1` to `case12` in the order of the equations. Two things need care here.

- In each case, the names given after `| caseN` are bound in order: first the variables of that equation, then its local definitions (its `let`s), then the induction hypotheses. Giving the wrong number of names is easy, and then a name meant for a hypothesis may be given to a local definition. The InfoView shows which is which.
- `simp` doesn't unfold local definitions such as `r := simp' e1` unless it is told to, with `simp +zetaDelta`.

### Parsing and printing: a round trip

The third theorem says that parsing a printed expression gives the expression back. It is the longest proof in the project, and it shows the advice in [Finding a proof](writing-proofs.md#finding-a-proof) at work.

**Test first.** Before the theorem was stated, it was tested with `#eval` on thousands of examples, and the testing found that it is false as it stands: `print (var 'A')` is `"A"`, but `parse` reads only lower-case letters as variables, and reads `"A"` as the number `0`. So the theorem has a hypothesis, `lowerVars e`, that all the variables in `e` are lower case:

```lean
theorem parse_print (e : Expr) (hv : lowerVars e) :
    parse (print e).toList = some (e, [])
```

`print` produces a `String`, and `parse` works on a list of characters, so the theorem is about `(print e).toList`.

**Generalise.** An induction on `e` needs to know how each part of the expression is parsed when it is followed by the rest of the text, so the theorem is generalised to an expression followed by any text `rest`. This brings a new hypothesis with it. If `num 1` is followed by the text `"2"`, the parser reads the number `12`, so the text that follows must not start with a digit. The general theorem, `parse_print_gen`, assumes `okNext rest`, which says just that.

**Lemmas.** The induction needs about a dozen lemmas first, about digits, about numbers, and about `parse`. Several of them use facts from Lean's library about decimal digits, such as `Nat.toList_repr`, which says what the digits of a number are, and `Nat.toDigits_eq_ite`, which splits off its last digit. That lemma leads to an induction on the number in which the hypothesis is needed for `n / 10`, not just `n - 1`. This needs *strong* induction, `induction n using Nat.strongRecOn`, which gives a hypothesis for every smaller number.

**Unfolding `parse`.** `parse` is defined using `parse'`, which, like `simp'`, returns a proof along with its result. `parse'` is defined by well-founded recursion, and `simp [parse']` doesn't unfold it one step, but `rw [parse'.eq_def]` does. The `match` in its definition then appears in the goal, and `split` gives one goal for each branch. Because the result of `parse' s` contains a proof about `s`, Lean sometimes can't rewrite `s` inside it, and the error message is "motive is not type correct". The way round it is to rewrite while the goal is still about `parse`, and only then unfold `parse` to `parse'`.

**Logic.** The lemmas use the tactics for `∧`, `∃` and `↔` listed in [Appendix B](appendix-b.md#tactics-in-the-lean-files): `obtain` to take apart facts, `refine` to split a goal into parts, and `rintro rfl` to replace a variable by its value. One example is `digit_not_letter`, which proves that a digit is not `'('`, not a letter, and not `'-'`. For particular characters `decide` could do this, by computing, but here the character `c` is a variable, so there is nothing to compute, and the proof has to use what is known about `c`. A fact of the form `A ↔ B` is used in one direction with `.mp`, from `A` to `B`, or `.mpr`, from `B` to `A`, as in `parse_eq_some.mp`.

**Booleans and propositions.** `lowerVars` tests a variable with `'a' ≤ v && v ≤ 'z'`. Here `'a' ≤ v` is a proposition, but `&&` combines Booleans, so Lean converts each proposition to a Boolean with the function `decide`, and the hypothesis `lowerVars (var v)` appears in the InfoView as

```text
h : (decide ('a' ≤ v) && decide (v ≤ 'z')) = true
```

This is the boundary between `Prop` and `Bool` that [Propositions, Booleans and equality](writing-proofs.md#propositions-booleans-and-equality) describes, crossed the other way. `simp at h` turns it back into the proposition `'a' ≤ v ∧ v ≤ 'z'`.

