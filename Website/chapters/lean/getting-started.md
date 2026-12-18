# Getting started with Lean

Reading proofs is no substitute for running them: the way to understand a Lean proof is to click through it and watch the goals change in the InfoView. This section explains how to do that, first in a web browser, with nothing to install, and then on your own machine, with the whole project.

## In the browser

The quickest start is the web editor at [live.lean-lang.org](https://live.lean-lang.org). Paste in the contents of [`Chapter9.lean`](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/HaskellCraft/Chapter9.lean), and the proofs are checked as you watch; click inside a proof to see its goals, in the panel on the right. `Chapter9.lean`, `Logic.lean` and `Expr.lean` can be pasted as they are. The other files build on earlier ones: `Chapter11.lean` starts with `import HaskellCraft.Chapter9`, for instance. To try one of them in the browser, paste in the files it imports first, in order, and leave out the `import` lines.

The web editor may run a newer version of Lean than the project does, so now and then a name in the library may have changed: Lean's warning messages usually give the new name. And for practice of a different kind, the [Lean Game Server](https://adam.math.hhu.de) has games that teach Lean one tactic at a time, starting with the Natural Number Game.

## On your own machine

To work with the whole project:

1. Install [VS Code](https://code.visualstudio.com) and its **Lean 4** extension. The extension's setup guide installs Lean itself, using `elan`, Lean's version manager: the counterpart of `ghcup` for Haskell.
2. Clone the book's repository,

   ```sh
   git clone https://github.com/simonjohnthompson/haskellcraft.git
   ```

   and open its `Lean` folder in VS Code (the folder itself, not the whole repository).
3. In a terminal in that folder, run `lake build` once. `lake` is Lean's build tool, the counterpart of `cabal`. The first time, it fetches the version of Lean that the project uses, and then it checks every file in the project, which can take a few minutes.

Then open any of the files in `HaskellCraft` and click inside a proof. The InfoView opens beside the file, showing the goals at the cursor, as in [A first example](first-example.md).

**Typing symbols.** Lean files are full of symbols such as `→`, `∀` and `α`, which aren't on the keyboard. In the editor, and in the web editor too, you type a backslash followed by a short name, which is replaced by the symbol as you carry on typing (a space will do): `\to` gives `→`, `\all` gives `∀`, `\ex` gives `∃` and `\a` gives `α`. Hovering over a symbol in a file shows how to type it. The symbols used in this companion are listed in [Typing symbols](appendix-a.md#typing-symbols), in Appendix A.

## The project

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

The [README](https://github.com/simonjohnthompson/haskellcraft/blob/main/Lean/README.md) describes each file in more detail.

**Versions.** Lean and its library change quickly, and names in the library are sometimes replaced. The old name is kept for a while, but marked as *deprecated*, so that using it gives a warning that names the new one:

```text
warning: `Nat.toDigits_eq_if` has been deprecated: Use `Nat.toDigits_eq_ite` instead
```

Pinning the version in `lean-toolchain` keeps the project working as Lean changes. When a project is moved to a newer version, warnings like this one say what to change.

**A project of your own.** `lake new myproofs` creates a new project in a folder `myproofs`, with its own `lakefile.toml`, a `lean-toolchain` set to the latest version of Lean, and a first Lean file to start from. (The first time, `lake` downloads that version of Lean.)

## Experimenting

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

## When the editor gets confused

The editor checks the file that is open, as you type. While it is working, an orange bar shows beside the lines still being checked; when it has finished, errors are underlined in red. Now and then the red underlines stay even when the file is correct. This happens most often after a change to a file that the open file imports: the editor may report that the imports are out of date. The cure is to restart Lean on the file. Open the command palette (Ctrl+Shift+P, or Cmd+Shift+P on a Mac), search for **Restart File**, and run it. If that doesn't help, **Restart Server** restarts Lean for every open file, and running `lake build` brings the whole project up to date.

