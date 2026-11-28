# KIRO v0.3 — your own programming language, working

Built 2026-11-17, v0.3 added 2026-11-28, compiler v0.1 added 2026-11-28. KIRO runs two ways: the **interpreter** (Python) reads your `.kiro` file, turns it into tokens (lexer), checks the grammar and builds a tree (parser), then walks the tree and runs it. Or the **compiler** turns the same tree into C, and gcc turns that C into a native binary that runs with no Python at all. Same language, same output — see the Compiler section below.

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

## Compiler — KIRO to native (v0.1, 2026-11-28)

The compiler reuses the same lexer and parser as the interpreter, but
instead of walking the tree it writes C code, then runs gcc to build a
native binary. That binary runs with **no Python** — try it:

```bash
cd ~/workspace/kiro
python3 compiler.py hello.kiro -o hello
./hello
```

```
11
Hello Manjot
3
22
```

The C it makes is kept next to the binary (`hello.c`) so you can read it.
One KIRO function, and the C it becomes:

```kiro
func add(a, b) {
  return a + b
}
print add(2, 3)
```

```c
KVal kiro_add(KVal *args, int argc) {
    if (argc != 2) k_error("'add' needs 2 value(s) but got %d", argc);
    KVal kv_a = args[0];
    KVal kv_b = args[1];
    return k_add(kv_a, kv_b);
}
/* in main: */
kv_add = k_func(kiro_add, "add");
k_print(k_call(kv_add, (KVal[]){k_num(2), k_num(3)}, 2));
```

**How it works, in one paragraph:** KIRO has no fixed types, so every
value becomes a `KVal` — a small tagged box (number / text / true-false /
list / function / nothing). Numbers are C doubles, text is `char *`, lists
are a small dynamic-array struct, and every KIRO function becomes a C
function called through a pointer, so recursion and functions-as-values
both work. The compiler hoists each function's `let` names to the top of
its C function (KIRO blocks share one scope, C blocks don't), and
evaluates function arguments left-to-right into temps so `input()` prompts
come in the right order.

**Supported:** everything in v0.3 — `let`/`print`, numbers, strings,
`+ - * /` (text `+` joins), comparisons, `if`/`else if`/`else`, `while`
(same 100,000-iteration guard), `func`/`return` with recursion (same
1000-call guard), lists, `input`, `len`, functions as values.

**Verified 2026-11-28:** `hello.kiro`, `logic.kiro` and `v03.kiro`
compile and their binaries print byte-identical output to the
interpreter; `factorial(10)` is 3628800 in both. Errors stay friendly:
out-of-range index, wrong argument count, divide by zero, endless
recursion and unknown variables all print `Error: ...` and stop — no
traceback, no crash.

## What it cannot do yet

- **Nested functions** — a `func` defined inside another `func` is
  rejected with a plain error (real closures need more machinery).
  Define it at the top level instead.
- **Bare `true`/`false`** — like the interpreter, there are no boolean
  literals; `true`/`false` only come from comparisons (`1 < 2`).
- **Reading a global before `let`-ing the same name in a function**
  reads `nothing` in the compiled program, where the interpreter reads
  the global. (Rare; don't write code that way.)
- **No OS/kernel yet** — the compiler makes normal Linux binaries. The
  next step is the MxnOS kernel, which needs a freestanding target
  (no operating system underneath) instead of gcc's usual one.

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
- `compiler.py` — turns the AST into C, runs gcc, builds a native binary (v0.1)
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

Next step: the MxnOS kernel — a freestanding KIRO program that boots in QEMU and prints "Hello, MxnOS" with no operating system underneath. The compiler is the bridge: it turns KIRO into machine code, and the kernel is machine code that runs on bare hardware.
