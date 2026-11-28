# KIRO v0.3 — your own programming language, working

Built 2026-11-17, v0.3 added 2026-11-28. KIRO runs in Python — no install,
no key, no compiler yet. It is an **interpreter**: it reads your `.kiro`
file, turns it into tokens (lexer), checks the grammar and builds a tree
(parser), then walks the tree and runs it (interpreter). Exactly the
pipeline from the explanation.

## Run it

```bash
cd ~/workspace/kiro
python3 kiro.py hello.kiro
```

Expected output (verified 2026-11-17, still passing in v0.3):

```
11
Hello Manjot
3
22
```

Or open the REPL and type one line at a time:

```bash
python3 kiro.py
kiro> let x = 5 + 3 * 2
kiro> print x
11
kiro> func add(a, b) { return a + b }
kiro> print add(3, 4)
7
```

(A `func` fits on one REPL line — in a file it can span many lines.)

## What v0.3 can do (new)

- **Functions** — define with `func`, give values back with `return`:
  ```kiro
  func add(a, b) {
    return a + b
  }
  print add(2, 3)   // 5
  ```
  A function can call itself (recursion — see `factorial` in `v03.kiro`),
  and `return` on its own means "give back nothing". A function with no
  `return` at all also gives back nothing, which prints as `nothing`.
- **Functions are values** — store one in a variable and call it later:
  ```kiro
  let f = add
  print f(10, 20)   // 30
  ```
- **Lists** — `[1, 2, 3]`, read with `xs[0]`, change one item with `xs[0] = 9`,
  empty list `[]`. Items are numbered from 0.
- **`input("prompt")`** — asks a question and reads one line you type.
- **`len(x)`** — how many items in a list, or how many letters in text.
- `v03.kiro` — the demo program for all of it, verified 2026-11-28
  (run it with `echo "Manjot" | python3 kiro.py v03.kiro` — it asks your
  name, so it needs an answer on stdin):

```
5
30
120
8
nothing
Hi Manjot
nothing
10
99
3
0
What is your name? Hello Manjot
6
```

## What v0.2 can do

- `if score >= 90 { ... } else if score >= 60 { ... } else { ... }` — if / else if / else
- `while n <= 5 { ... }` — loops (with a 100,000-iteration safety guard)
- Comparisons: `== != > < >= <=` — on numbers and text, printing `true` / `false`
- `logic.kiro` — the demo program for all of it, verified 2026-11-17:

```
pass
Hello Manjot
15
true
```

## What it cannot do yet

- **A compiler** — KIRO still runs through the Python interpreter. That is
  the next big step: a compiler turns KIRO into machine code so a KIRO
  program can run on its own, with no Python at all. That is what the OS
  needs, because a computer has no Python when it boots.

## What changed in each file (v0.3)

- `lexer.py` — learned two new keywords, `func` and `return`, and three new
  symbols: `,` (to separate things) and `[` `]` (for lists).
- `parser.py` — learned the new grammar: `func name(a, b) { ... }` and
  `return`, list literals `[1, 2, 3]`, `xs[0] = 9`, and calls/indexing
  written after a value, like `add(1, 2)` or `xs[0]`. It still builds the
  same kind of tree (plain tuples), just with a few new node shapes.
- `interpreter.py` — the biggest change. Variables now live in
  *environments*: each function call gets a fresh scope that can still see
  the variables where the function was defined (lexical scope). `if` and
  `while` blocks still share the scope around them, exactly like v0.2.
  New pieces: `Env` (one scope), `KiroFunction` (a function as a value),
  `ReturnSignal` (how `return` jumps out of a function), a 1000-call
  recursion guard, list indexing with friendly out-of-range errors, and
  the builtins `input` and `len`. A function with no return gives back
  `nothing`.
- `kiro.py` — same runner and REPL as before, just says v0.3 now. It also
  raises Python's own recursion limit so KIRO's friendly 1000-call error
  fires before Python runs out of stack.
- `v03.kiro` — the new demo program (new file).

## Files

- `lexer.py` — breaks text into tokens
- `parser.py` — checks grammar, builds the AST
- `interpreter.py` — walks the AST and runs it
- `kiro.py` — runs a `.kiro` file, or opens the REPL with no file
- `hello.kiro` — the first test program (v0.1, still prints 11, Hello Manjot, 3, 22)
- `logic.kiro` — the v0.2 test program
- `v03.kiro` — the v0.3 test program (functions, lists, input, len)

## Try breaking it (good errors on purpose)

```kiro
print y
```
→ `Error: unknown variable 'y' — did you 'let' it first?`

```kiro
let x = 5 +
```
→ `Error: Line 1: unexpected None in expression`

```kiro
let xs = [1, 2]
print xs[5]
```
→ `Error: list index 5 is out of range — the list has 2 items (0 to 1)`

```kiro
func add(a, b) { return a + b }
print add(1)
```
→ `Error: 'add' needs 2 value(s) but got 1`

```kiro
func boom(n) { return boom(n + 1) }
print boom(0)
```
→ `Error: too many nested function calls (limit 1000) — is a function calling itself forever?`

Next step when you're ready: a KIRO compiler — KIRO into machine code, so
KIRO programs run with no Python. That is the step the OS needs.
