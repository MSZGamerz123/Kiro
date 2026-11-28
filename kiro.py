"""KIRO v0.3 — runner + REPL.

Usage:
  python3 kiro.py hello.kiro     run a .kiro file
  python3 kiro.py                open the REPL (type KIRO, see output instantly)
  (in the REPL)  exit             leave
"""

import sys

from interpreter import Interpreter, KiroError
from lexer import LexerError
from parser import ParserError

# Each KIRO function call uses several Python stack frames (call ->
# block -> statement -> expression -> call ...), so a deep KIRO
# recursion would hit Python's default limit long before KIRO's own
# 1000-call guard. Raise it so the friendly KIRO error fires first.
sys.setrecursionlimit(20000)


def run_file(path):
    with open(path, encoding="utf-8") as f:
        source = f.read()
    Interpreter().run(source)


def repl():
    print("KIRO v0.3 — type KIRO code, 'exit' to leave")
    interp = Interpreter()
    while True:
        try:
            line = input("kiro> ")
        except (EOFError, KeyboardInterrupt):
            print("\nbye!")
            break
        if line.strip() in ("exit", "quit"):
            print("bye!")
            break
        if not line.strip():
            continue
        try:
            interp.run(line)
        except (KiroError, LexerError, ParserError) as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    try:
        if len(sys.argv) > 1:
            run_file(sys.argv[1])
        else:
            repl()
    except FileNotFoundError:
        print(f"Error: file not found: {sys.argv[1]}")
    except (KiroError, LexerError, ParserError) as e:
        print(f"Error: {e}")
