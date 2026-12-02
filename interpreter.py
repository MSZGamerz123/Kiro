"""KIRO v0.3 — Interpreter.

Walks the AST and does the work. Variables live in environments: one dict
per function call, chained to the scope where the function was defined
(lexical scope). `if`/`while` blocks share the scope around them, exactly
like v0.2. `+` adds numbers, or joins strings (either side may be a string).
`print` shows whole numbers without a trailing .0 (11, not 11.0),
and booleans as true/false. v0.2 added `if`/`else`, `while` and
comparisons (== != > < >= <=). v0.3 adds `func`/`return`, lists,
`input` and `len`.
"""

from parser import parse, ParserError
from lexer import LexerError


# M4b: the interpreter's scratch RAM for peek/poke — 64 KB of bytes,
# the same size as the compiled host build's scratch RAM. The kernel
# has no scratch RAM: there, peek/poke touch real memory instead.
_MEM = bytearray(65536)


class KiroError(Exception):
    pass


class ReturnSignal(Exception):
    """Raised by 'return' — caught at the function call boundary."""

    def __init__(self, value):
        self.value = value


class Env:
    """One scope: a dict of names, plus a link to the enclosing scope
    (so a function can see the variables where it was defined)."""

    def __init__(self, parent=None):
        self.vars = {}
        self.parent = parent

    def get(self, name):
        if name in self.vars:
            return self.vars[name]
        if self.parent is not None:
            return self.parent.get(name)
        raise KiroError(f"unknown variable '{name}' — did you 'let' it first?")

    def set(self, name, value):
        self.vars[name] = value


class KiroFunction:
    """A KIRO function value: its name, params, body, and the scope
    it was defined in."""

    def __init__(self, name, params, body, env):
        self.name = name
        self.params = params
        self.body = body
        self.env = env


def _show(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "nothing"
    if isinstance(value, KiroFunction):
        return f"<function {value.name}>"
    if isinstance(value, list):
        return "[" + ", ".join(_show(v) for v in value) + "]"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _kind_name(value):
    """A friendly word for a value's kind, for error messages."""
    if isinstance(value, bool):
        return "true/false"
    if isinstance(value, str):
        return "text"
    if isinstance(value, (int, float)):
        return "a number"
    if isinstance(value, list):
        return "a list"
    if isinstance(value, KiroFunction):
        return "a function"
    return "nothing"


class Interpreter:
    def __init__(self):
        self.global_env = Env()
        self.env = self.global_env
        self.call_depth = 0

    def run(self, source):
        try:
            for stmt in parse(source):
                self.run_statement(stmt)
        except ReturnSignal:
            raise KiroError("'return' only works inside a function")

    def run_block(self, statements):
        for stmt in statements:
            self.run_statement(stmt)

    def run_statement(self, stmt):
        if stmt[0] == "let":
            _, name, expr = stmt
            self.env.set(name, self.eval_expr(expr))
        elif stmt[0] == "print":
            print(_show(self.eval_expr(stmt[1])))
        elif stmt[0] == "if":
            _, cond, then_block, else_block = stmt
            if self.eval_expr(cond):
                self.run_block(then_block)
            elif else_block is not None:
                self.run_block(else_block)
        elif stmt[0] == "while":
            _, cond, block = stmt
            guard = 0
            while self.eval_expr(cond):
                guard += 1
                if guard > 100000:
                    raise KiroError("while loop ran too long — check the condition changes")
                self.run_block(block)
        elif stmt[0] == "func":
            _, name, params, body = stmt
            self.env.set(name, KiroFunction(name, params, body, self.env))
        elif stmt[0] == "return":
            if stmt[1] is None:
                raise ReturnSignal(None)
            raise ReturnSignal(self.eval_expr(stmt[1]))
        elif stmt[0] == "setindex":
            _, name, index_node, value_node = stmt
            lst = self.env.get(name)
            if not isinstance(lst, list):
                raise KiroError(f"'{name}' is not a list — cannot use [ ] = on it")
            index = self._checked_index(lst, self.eval_expr(index_node))
            lst[index] = self.eval_expr(value_node)

    def eval_expr(self, node):
        kind = node[0]
        if kind == "num":
            return node[1]
        if kind == "str":
            return node[1]
        if kind == "var":
            return self.env.get(node[1])
        if kind == "cmp":
            _, op, left, right = node
            a = self.eval_expr(left)
            b = self.eval_expr(right)
            if isinstance(a, bool) or isinstance(b, bool):
                if op not in ("==", "!="):
                    raise KiroError(f"cannot use '{op}' with true/false")
            elif type(a) is not type(b) and not (
                isinstance(a, (int, float)) and isinstance(b, (int, float))
            ):
                raise KiroError(f"cannot compare {type(a).__name__} with {type(b).__name__}")
            if op == "==":
                return a == b
            if op == "!=":
                return a != b
            if op == ">":
                return a > b
            if op == "<":
                return a < b
            if op == ">=":
                return a >= b
            if op == "<=":
                return a <= b
        if kind == "bin":
            _, op, left, right = node
            a = self.eval_expr(left)
            b = self.eval_expr(right)
            if op == "+":
                if isinstance(a, str) or isinstance(b, str):
                    return _show(a) + _show(b)
                return a + b
            if isinstance(a, str) or isinstance(b, str):
                raise KiroError(f"cannot use '{op}' with text")
            if op == "-":
                return a - b
            if op == "*":
                return a * b
            if op == "/":
                if b == 0:
                    raise KiroError("cannot divide by zero")
                return a / b
        if kind == "list":
            return [self.eval_expr(e) for e in node[1]]
        if kind == "index":
            _, base_node, idx_node = node
            base = self.eval_expr(base_node)
            if not isinstance(base, list):
                raise KiroError(
                    f"can only use [ ] on a list — that value is {_kind_name(base)}"
                )
            return base[self._checked_index(base, self.eval_expr(idx_node))]
        if kind == "call":
            _, callee, arg_nodes = node
            args = [self.eval_expr(a) for a in arg_nodes]
            if callee[0] == "var":
                name = callee[1]
                try:
                    fn = self.env.get(name)
                except KiroError:
                    # not a variable you defined — maybe a builtin?
                    if name in ("input", "len", "peek", "poke", "int",
                                "modules", "memmap", "bootinfo", "bootlinux"):
                        return self.call_builtin(name, args)
                    raise
            else:
                fn = self.eval_expr(callee)
            if isinstance(fn, KiroFunction):
                return self.call_function(fn, args)
            raise KiroError(
                f"cannot call {_show(fn)} — it is {_kind_name(fn)}, not a function"
            )
        raise KiroError(f"unknown expression {node!r}")

    def call_function(self, fn, args):
        if len(args) != len(fn.params):
            raise KiroError(
                f"'{fn.name}' needs {len(fn.params)} value(s) but got {len(args)}"
            )
        if self.call_depth >= 1000:
            raise KiroError(
                "too many nested function calls (limit 1000) — "
                "is a function calling itself forever?"
            )
        self.call_depth += 1
        # a fresh scope for this call: params are its locals, and it can
        # still see the variables where the function was defined
        new_env = Env(fn.env)
        for param, value in zip(fn.params, args):
            new_env.set(param, value)
        old_env = self.env
        self.env = new_env
        try:
            self.run_block(fn.body)
        except ReturnSignal as r:
            return r.value
        finally:
            self.env = old_env
            self.call_depth -= 1
        return None  # no 'return' in the body — the function gives back nothing

    def call_builtin(self, name, args):
        if name == "input":
            if len(args) != 1:
                raise KiroError("input needs exactly 1 thing in brackets (a prompt)")
            try:
                return input(_show(args[0]))
            except EOFError:
                raise KiroError("input ended — there was nothing left to read")
        if name == "len":
            if len(args) != 1:
                raise KiroError("len needs exactly 1 thing in brackets")
            value = args[0]
            if isinstance(value, (list, str)):
                return len(value)
            raise KiroError(
                f"len only works on a list or text — that value is {_kind_name(value)}"
            )
        if name == "peek":
            # M4b: one byte from the scratch RAM, by address.
            if len(args) != 1:
                raise KiroError("peek needs exactly 1 thing in brackets (an address)")
            addr = self._checked_address(args[0], "peek")
            return _MEM[addr & 0xFFFF]
        if name == "poke":
            # M4b: write one byte into the scratch RAM.
            if len(args) != 2:
                raise KiroError(
                    "poke needs exactly 2 things in brackets (an address and a byte)"
                )
            addr = self._checked_address(args[0], "poke")
            value = args[1]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise KiroError("poke needs a number for the byte to write")
            _MEM[addr & 0xFFFF] = int(value) & 0xFF
            return None
        if name == "int":
            # M4b: drop the fraction — int(3.7) is 3, int(-3.7) is -3.
            if len(args) != 1:
                raise KiroError("int needs exactly 1 thing in brackets")
            value = args[0]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise KiroError(f"int only works on a number — that value is {_kind_name(value)}")
            return int(value)
        if name == "modules":
            # M5: the shell command. On the host there is no GRUB and
            # no Multiboot info, so this honestly says so; in the
            # kernel it lists what GRUB loaded (krt_modules_print).
            if len(args) != 0:
                raise KiroError("modules takes no things in brackets")
            print("modules: no Multiboot info on host")
            return None
        if name == "memmap":
            # M5: same story — the host has no memory map from GRUB.
            if len(args) != 0:
                raise KiroError("memmap takes no things in brackets")
            print("memmap: no Multiboot info on host")
            return None
        if name == "bootinfo":
            # M6: same story — the host has no GRUB and no bzImage
            # module, so there is no setup header to parse. In the
            # kernel this runs the parser in bootload.c (krt_bootinfo_print).
            if len(args) != 0:
                raise KiroError("bootinfo takes no things in brackets")
            print("bootinfo: no Multiboot info on host")
            return None
        if name == "bootlinux":
            # M7: same story — the host has no GRUB and no bzImage
            # module, so there is nothing to boot. In the kernel
            # this runs the hand-off in bootload.c (krt_bootlinux).
            if len(args) != 0:
                raise KiroError("bootlinux takes no things in brackets")
            print("boot linux: no Multiboot info on host")
            return None
        raise KiroError(f"unknown builtin '{name}'")

    @staticmethod
    def _checked_address(value, name):
        """A peek/poke address: a whole number >= 0, or a friendly error."""
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise KiroError(f"{name} needs a number for the address")
        if isinstance(value, float) and not value.is_integer():
            raise KiroError(f"{name} address must be a whole number")
        if value < 0:
            raise KiroError(f"{name} address must be >= 0")
        return int(value)

    def _checked_index(self, lst, index):
        """Check a list index and return it as an int, or raise a friendly error."""
        if isinstance(index, bool) or not isinstance(index, (int, float)):
            raise KiroError("list index must be a whole number")
        if isinstance(index, float):
            if not index.is_integer():
                raise KiroError("list index must be a whole number")
            index = int(index)
        if index < 0 or index >= len(lst):
            if len(lst) == 0:
                raise KiroError("that list is empty — there is no index 0 yet")
            raise KiroError(
                f"list index {index} is out of range — "
                f"the list has {len(lst)} items (0 to {len(lst) - 1})"
            )
        return index
