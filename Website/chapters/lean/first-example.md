# A first example

The first example in the book covers lists of integers, and their sums. `mySum` sums the list, and `doubleAll` doubles every element in a list. Their definitions are

```lean
def mySum : List Int → Int
  | []      => 0                     -- (sum.1)
  | x :: xs => x + mySum xs          -- (sum.2)

def doubleAll : List Int → List Int
  | []      => []                    -- (doubleAll.1)
  | z :: zs => 2 * z :: doubleAll zs -- (doubleAll.2)
```
and it is easy to see the similarities and differences with Haskell syntax. Full details of Lean syntax for definitions are given in [Appendix A](appendix-a.md).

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

  ![Cursor positions](images/CursorPositions.png)

- Immediately following `by`, position 1, we can see the hypothesis, or assumption that `xs : List Int` and the goal which is the theorem itself.

  ![DoubleAll 1](images/DoubleAll1.png)

  This is broken down into two subgoals by `induction xs with`  

- Following `nil =>`, position 2, we see the first subgoal: proving the theorem in the case of the empty list
  
  ![DoubleAll 2](images/DoubleAll2.png)

- At the end of the same line, position 3, we see that this has been solved, by `simp`lifying the goal using the definitions of the two functions, which both give the result 0.

  ![DoubleAll 3](images/DoubleAll3.png)

- Following `cons x xs hyp =>`, position 4, we see three hypotheses: the names of values on which we're trying to prove the induction step, and the induction `hyp`othesis, which is named in the case too

  ![DoubleAll 4](images/DoubleAll4.png)

- At the end of the `simp` line, position 5, we see the goal has been simplified by using the definitions of the functions, but that we need some properties of arithmetic to make some progress.

  ![DoubleAll 5](images/DoubleAll5.png)

- At the end of the proof, position 6, we see that `omega` has given us the needed arithmetic, and has also automatically applied the induction hypothesis.

  ![DoubleAll 6](images/DoubleAll6.png)

