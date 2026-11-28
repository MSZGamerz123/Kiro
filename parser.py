"""KIRO v0.3 — Parser.

Takes tokens from the lexer and builds an AST (Abstract Syntax Tree).
Grammar (v0.1 + v0.2 + v0.3):
  program   : statement*
  statement : 'let' NAME '=' expr | 'print' expr
            | 'if' expr block ('else' (block | 'if' ...))? | 'while' expr block
            | 'func' NAME '(' params? ')' block | 'return' expr?
            | NAME '[' expr ']' '=' expr
  block     : '{' statement* '}'
  expr      : comparison
  comparison: additive (('==' | '!=' | '>' | '<' | '>=' | '<=') additive)*
  additive  : term (('+' | '-') term)*
  term      : factor (('*' | '/') factor)*
  factor    : primary ('[' expr ']' | '(' args? ')')*
  primary   : NUMBER | STRING | NAME | '(' expr ')' | '-' factor
            | '[' (expr (',' expr)*)? ']'
Precedence: * and / before + and -, comparisons last, parentheses first.
Calls and indexing bind tightest, right after the value they follow.
"""

from lexer import tokenize


class ParserError(Exception):
    pass


# AST nodes are plain tuples: ("let", name, expr), ("print", expr),
# ("num", value), ("str", value), ("var", name), ("bin", op, left, right),
# ("cmp", op, left, right), ("if", cond, then_block, else_block),
# ("while", cond, block). A block is a list of statements.
# v0.3 adds: ("func", name, params, body), ("return", expr-or-None),
# ("setindex", name, index, value), ("list", [elems]),
# ("index", base, index), ("call", func_expr, [args]).


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos]

    def next(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def expect(self, kind):
        tok = self.next()
        if tok.kind != kind:
            raise ParserError(
                f"Line {tok.line}: expected {kind} but found {tok.kind} ({tok.value!r})"
            )
        return tok

    def parse_program(self):
        statements = []
        while self.peek().kind != "EOF":
            statements.append(self.parse_statement())
        return statements

    def parse_statement(self):
        tok = self.peek()
        if tok.kind == "LET":
            self.next()
            name = self.expect("NAME")
            self.expect("=")
            expr = self.parse_expr()
            return ("let", name.value, expr)
        if tok.kind == "PRINT":
            self.next()
            return ("print", self.parse_expr())
        if tok.kind == "IF":
            self.next()
            cond = self.parse_expr()
            then_block = self.parse_block()
            else_block = None
            if self.peek().kind == "ELSE":
                self.next()
                if self.peek().kind == "IF":
                    else_block = [self.parse_statement()]
                else:
                    else_block = self.parse_block()
            return ("if", cond, then_block, else_block)
        if tok.kind == "WHILE":
            self.next()
            cond = self.parse_expr()
            return ("while", cond, self.parse_block())
        if tok.kind == "FUNC":
            self.next()
            name = self.expect("NAME")
            self.expect("(")
            params = []
            if self.peek().kind != ")":
                params.append(self.expect("NAME").value)
                while self.peek().kind == ",":
                    self.next()
                    params.append(self.expect("NAME").value)
            self.expect(")")
            return ("func", name.value, params, self.parse_block())
        if tok.kind == "RETURN":
            self.next()
            # 'return' on its own (or before '}' / the next statement)
            # means "return nothing" — anything else is a return value.
            if self.peek().kind in ("}", "EOF", "LET", "PRINT", "IF", "WHILE", "FUNC", "RETURN"):
                return ("return", None)
            return ("return", self.parse_expr())
        if tok.kind == "NAME" and self.tokens[self.pos + 1].kind == "[":
            # xs[0] = 9 — change one item of a list
            name = self.next()
            self.expect("[")
            index = self.parse_expr()
            self.expect("]")
            self.expect("=")
            value = self.parse_expr()
            return ("setindex", name.value, index, value)
        raise ParserError(
            f"Line {tok.line}: expected 'let', 'print', 'if', 'while', 'func' or 'return' but found {tok.value!r}"
        )

    def parse_block(self):
        self.expect("{")
        statements = []
        while self.peek().kind != "}":
            if self.peek().kind == "EOF":
                raise ParserError("expected '}' but found end of file")
            statements.append(self.parse_statement())
        self.expect("}")
        return statements

    def parse_expr(self):
        node = self.parse_additive()
        while self.peek().kind in ("==", "!=", ">", "<", ">=", "<="):
            op = self.next().kind
            node = ("cmp", op, node, self.parse_additive())
        return node

    def parse_additive(self):
        node = self.parse_term()
        while self.peek().kind in ("+", "-"):
            op = self.next().kind
            node = ("bin", op, node, self.parse_term())
        return node

    def parse_term(self):
        node = self.parse_factor()
        while self.peek().kind in ("*", "/"):
            op = self.next().kind
            node = ("bin", op, node, self.parse_factor())
        return node

    def parse_factor(self):
        # a value, followed by any calls or [index] lookups after it
        node = self.parse_primary()
        while True:
            if self.peek().kind == "[":
                self.next()
                index = self.parse_expr()
                self.expect("]")
                node = ("index", node, index)
            elif self.peek().kind == "(":
                self.next()
                args = []
                if self.peek().kind != ")":
                    args.append(self.parse_expr())
                    while self.peek().kind == ",":
                        self.next()
                        args.append(self.parse_expr())
                self.expect(")")
                node = ("call", node, args)
            else:
                break
        return node

    def parse_primary(self):
        tok = self.next()
        if tok.kind == "NUMBER":
            return ("num", tok.value)
        if tok.kind == "STRING":
            return ("str", tok.value)
        if tok.kind == "NAME":
            return ("var", tok.value)
        if tok.kind == "(":
            node = self.parse_expr()
            self.expect(")")
            return node
        if tok.kind == "-":
            return ("bin", "*", ("num", -1), self.parse_factor())
        if tok.kind == "[":
            elems = []
            if self.peek().kind != "]":
                elems.append(self.parse_expr())
                while self.peek().kind == ",":
                    self.next()
                    elems.append(self.parse_expr())
            self.expect("]")
            return ("list", elems)
        raise ParserError(f"Line {tok.line}: unexpected {tok.value!r} in expression")


def parse(source):
    return Parser(tokenize(source)).parse_program()
