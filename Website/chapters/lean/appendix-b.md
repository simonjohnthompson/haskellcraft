# Appendix B: Tactics and commands

This appendix lists the tactics used in this companion and in the Lean files, with what each does and where it is first explained or used. The first table covers the tactics in the main body of the companion; the second, those that appear only in the Lean files; and the third, the commands and keywords that are not tactics.

## Tactics in the companion

| Tactic | What it does | First explained |
|-------------|------------------------|-------------|
| `by` | Starts a proof written as a sequence of tactics | [A first example](first-example.md) |
| `induction x with` | Structural induction on `x`: one case for each constructor, with an induction hypothesis for each recursive argument | [A first example](first-example.md) |
| `induction x generalizing y with` | Induction in which the hypothesis holds for every `y`, not just one | [Generalizing the proof goal](chapter9.md#generalizing-the-proof-goal) |
| `induction x using f.induct with` | Induction following the recursion of the function `f`, one case for each of its equations | [Other forms of proof: `assoc`](chapter14.md#other-forms-of-proof-assoc) |
| `cases x with` | One case for each constructor of `x`, with no induction hypotheses | [The `Maybe` type](chapter14.md#the-maybe-type) |
| `cases h : e with` | Splits on the value of `e`, naming the fact `h : e = …` in each case | [`map` and `filter`](chapter11.md#map-and-filter) |
| `split` | Splits a goal containing `if … then … else`, or a `match`, into one goal for each branch | [The `Maybe` type](chapter14.md#the-maybe-type) |
| `intro h` | Assumes the left-hand side of an implication, or names the variable of a `∀`, as `h` | [Proofs are programs](why-lean.md#proofs-are-programs) |
| `have h : P := …` | Proves `P` and adds it to the hypotheses as `h` | [A result that fails](chapter17.md#reverse-and--a-result-that-fails) |
| `funext x` | Turns an equation between functions into an equation between their values at `x` | [Composition and extensionality](chapter11.md#composition-and-extensionality) |
| `congr 1` | Reduces an equation between two applications of a function to equations between their arguments | [`sum` and `doubleAll` for fp-lists](chapter17.md#sum-and-doubleall-for-fp-lists) |
| `simp [f, h]` | Rewrites the goal repeatedly with the equations of `f`, the fact `h`, and the library's simp lemmas | [A first example](first-example.md) |
| `simp only [f, h]` | As `simp`, but with only the equations listed | [`length` and `++`](chapter9.md#length-and-) |
| `simp … at h` | Simplifies the hypothesis `h` instead of the goal | [`map` and `filter`](chapter11.md#map-and-filter) |
| `simp?` | Runs `simp`, and suggests the equivalent `simp only` | [Automation](writing-proofs.md#automation) |
| `rw [e]`, `rw [← e]` | Rewrites once with the equation `e`, left to right, or with `←`, right to left | [Other forms of proof: `assoc`](chapter14.md#other-forms-of-proof-assoc) |
| `exact e` | Closes the goal with `e`, which proves it exactly | [`map` and composition](chapter11.md#map-and-composition) |
| `rfl` | Proves an equation whose two sides are the same, or compute to the same value | [Using lemmas](chapter9.md#reverse-and--using-lemmas) |
| `calc` | Proves an equation by a chain of steps, each with its own proof | [Recipes and chains of equations](writing-proofs.md#recipes-and-chains-of-equations) |
| `omega` | Proves facts of linear arithmetic over `Int` and `Nat`, using the hypotheses | [A first example](first-example.md) |
| `decide` | Proves a proposition with no variables by computing it | [Automation](writing-proofs.md#automation) |
| `grind` | Combines many kinds of automatic reasoning, including arithmetic | [Automation](writing-proofs.md#automation) |
| `exact?` | Searches the library for a fact that closes the goal | [Finding a proof](writing-proofs.md#finding-a-proof) |
| `sorry` | Stands in for a missing proof, with a warning | [Developing proofs step by step](step-by-step.md) |
| `\| _ => sorry` | As the last case of `induction` or `cases`, stands in for every case not yet written | [Goals and hypotheses](writing-proofs.md#goals-and-hypotheses) |
| `rename_i x y` | Names the inaccessible variables, marked `✝`, in order | [Goals and hypotheses](writing-proofs.md#goals-and-hypotheses) |
| `·` | Focuses on the first goal, which must be finished before the next `·` | [Other forms of proof: `assoc`](chapter14.md#other-forms-of-proof-assoc) |
| `t1 <;> t2` | Runs `t1`, then `t2` on every goal that `t1` produces | [`map` and `filter`](chapter11.md#map-and-filter) |
| `t1; t2` | Runs `t1`, then `t2`, on the same line | [Other forms of proof: `assoc`](chapter14.md#other-forms-of-proof-assoc) |
| `all_goals t` | Runs `t` on every goal | [Other forms of proof: `assoc`](chapter14.md#other-forms-of-proof-assoc) |

## Tactics in the Lean files

These appear in the Lean files, but not in the main body of the companion. Most are for the logic of `∧`, `∨`, `∃` and `↔`, which [`Logic.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/Logic.lean) introduces with examples.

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

## Commands and keywords

| Command | What it does | First explained |
|-------------|------------------------|-------------|
| `def`, `theorem` | Define a function or value, and state and prove a theorem | [A first example](first-example.md) |
| `example` | States and proves a result without naming it | [A result that fails](chapter17.md#reverse-and--a-result-that-fails) |
| `inductive`, `open`, `namespace` | Define a type, use short names, group definitions | [Appendix A: Types](appendix-a.md#types) |
| `infixr`, `infixl` | Declare an operator | [Appendix A: Operators](appendix-a.md#operators) |
| `termination_by`, `decreasing_by` | Give a measure for a recursive definition, and prove that it decreases | [Other forms of proof: `assoc`](chapter14.md#other-forms-of-proof-assoc) |
| `partial def` | Defines a function without a termination proof; it can be run, but not reasoned about | [Every function must be total](why-lean.md#every-function-must-be-total) |
| `#eval e` | Evaluates `e`, showing the result in the InfoView | [Experimenting](getting-started.md#experimenting) |
| `#check e` | Shows the type of `e` | [Experimenting](getting-started.md#experimenting) |
| `#print f` | Shows the definition of `f`, including the program a tactic proof builds | [Proofs are programs](why-lean.md#proofs-are-programs) |
| `#print axioms t` | Shows what the theorem `t` depends on, including any `sorry` | [What Lean checks](ai-assistant.md#what-lean-checks-and-what-it-doesnt) |
| `set_option pp.parens true` | Makes Lean show all the brackets in what it prints | [Appendix A: Operators](appendix-a.md#operators) |

