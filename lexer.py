"""KIRO v0.3 — Lexer.

Reads KIRO source text character by character and turns it into tokens:
keywords, names, numbers, strings, symbols. No meaning yet — just words.
v0.3 adds the keywords 'func' and 'return', plus the symbols , [ ].
"""

KEYWORDS = {"let", "print", "if", "else", "while", "func", "return"}


class Token:
    def __init__(self, kind, value, line):
        self.kind = kind      # e.g. 'NUMBER', 'NAME', 'LET', 'PRINT', '+', '='
        self.value = value
        self.line = line

    def __repr__(self):
        return f"Token({self.kind}, {self.value!r}, line {self.line})"


class LexerError(Exception):
    pass


def tokenize(source):
    tokens = []
    i = 0
    line = 1
    n = len(source)
    while i < n:
        ch = source[i]
        if ch == "\n":
            line += 1
            i += 1
        elif ch in " \t\r":
            i += 1
        elif ch == "/" and i + 1 < n and source[i + 1] == "/":
            # // comment — skip to end of line
            while i < n and source[i] != "\n":
                i += 1
        elif ch == "0" and i + 1 < n and source[i + 1] == "x":
            # M4b: hex literal — 0xFF is 255, 0xB8000 is 753664.
            # An exact integer, for addresses and bit patterns.
            # (Only lowercase 0x; 0X is not a literal.)
            start = i
            i += 2
            hstart = i
            while i < n and source[i] in "0123456789abcdefABCDEF":
                i += 1
            if i == hstart:
                raise LexerError(f"Line {line}: '0x' needs hex digits after it")
            tokens.append(Token("NUMBER", int(source[start:i], 16), line))
        elif ch.isdigit():
            start = i
            while i < n and (source[i].isdigit() or source[i] == "."):
                i += 1
            text = source[start:i]
            try:
                value = float(text) if "." in text else int(text)
            except ValueError:
                raise LexerError(f"Line {line}: bad number '{text}'")
            tokens.append(Token("NUMBER", value, line))
        elif ch == '"':
            start_line = line
            i += 1
            start = i
            while i < n and source[i] != '"':
                if source[i] == "\n":
                    line += 1
                i += 1
            if i >= n:
                raise LexerError(f"Line {start_line}: string never closed")
            tokens.append(Token("STRING", source[start:i], start_line))
            i += 1  # closing quote
        elif ch.isalpha() or ch == "_":
            start = i
            while i < n and (source[i].isalnum() or source[i] == "_"):
                i += 1
            word = source[start:i]
            kind = word.upper() if word in KEYWORDS else "NAME"
            tokens.append(Token(kind, word, line))
        elif ch in "+-*/(){};,[]":
            tokens.append(Token(ch, ch, line))
            i += 1
        elif ch in "=!<>":
            two = source[i:i + 2]
            if two in ("==", "!=", ">=", "<="):
                tokens.append(Token(two, two, line))
                i += 2
            elif ch in "=<>":
                tokens.append(Token(ch, ch, line))
                i += 1
            else:
                raise LexerError(f"Line {line}: unexpected character '{ch}' (did you mean '!='?)")
        else:
            raise LexerError(f"Line {line}: unexpected character '{ch}'")
    tokens.append(Token("EOF", None, line))
    return tokens
