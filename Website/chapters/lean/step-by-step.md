# Developing proofs step by step

We’ve just seen how to understand a complete proof, following the stages of the goal-directed development in the Lean InfoView window. But how do we develop proofs step by step? Using Lean in VS Code offers two alternatives:

- Intellisense as we type will describe what is incomplete in the proof, and in particular which goals remain to be solved, as can be seen below.
  
  ![Intellisense](images/Intellisense.png)

  This approach is useful as we develop proofs in a single session, but it is less convenient if we want to save proofs between sessions.

- We can fill gaps in proofs with `sorry` which signals an incomplete proof. Of course, this isn’t something we’d want to leave in a proof development permanently, but it means we can save the state as proofs are developed. We can include multiple `sorry` statements, too, as in this example.

  
  ![Using sorry](images/Sorry.png)

  As you can see from the image, a theorem proved using `sorry` is marked with a warning in VS Code. But note, *theorems that depend on a theorem proved with `sorry` will not be marked*; [What Lean checks, and what it doesn't](ai-assistant.md#what-lean-checks-and-what-it-doesnt) shows how to find them with `#print axioms`. The VS Code callout in this case gives information about how to track dependencies across theorems, and so to track uses of `sorry` across proofs.

  Using `sorry` allows us to develop a proof top-down, systematically replacing these “holes” with proofs (including proofs that themselves contain `sorry`).

