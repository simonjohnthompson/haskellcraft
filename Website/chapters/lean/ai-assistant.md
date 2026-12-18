# Working with an AI assistant

The Lean files that go with this companion were written with the help of an AI assistant, Claude. It was given the chapters of the book and asked to translate their definitions, theorems and proofs into Lean. The results were then read, checked and revised by hand, and they went on being revised as this companion was written: some proofs were simplified, and some definitions laid out more clearly. Many readers will also be working with an AI assistant, so this section is about using one well: how to check what it produces, and how to learn from it without letting it do all the work.

## What Lean checks, and what it doesn't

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

## Learning with an assistant

An assistant can produce a complete, checked proof in seconds, and it is easy to accept it and move on. But if it tells you everything, you don't learn anything. The skill this companion is about, seeing how to prove things about programs, comes from finding proofs, not from reading them. Some ways of using an assistant that keep the learning with you:

- **Find the proof yourself first, on paper**, in the style of the book: write out `(base)`, `(ind)` and `(hyp)`, and see how each side simplifies. Then translate it into Lean.
- **Ask for a hint, not a proof.** Set out the structure of the proof yourself, with `sorry` for the parts you can't yet do, and ask for help with the next step only.
- **Ask about what you see.** An assistant is good at explaining an error message, a goal in the InfoView, or what a tactic does.
- **Take a proof apart.** If you are given a whole proof, step through it in the InfoView and explain each step to yourself. Then change it and see what happens: take out a lemma, or `generalizing`, and see where the proof fails.
- **Try the exercises before looking at the answers.** The `Additional….lean` files contain proofs of the book's exercises. They are most useful once you have tried an exercise yourself.

Remember too that it is only the proofs that Lean checks. An assistant's explanation of a proof is not checked by anyone, and can be wrong even when the proof is right.

