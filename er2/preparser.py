# SPDX-License-Identifier: MIT
# Organization: MathOpenTools
# Copyright (c) 2026 Enrique Pérez Herrero
"""Translate ER2 source code into plain Python (ARCHITECTURE.md §3.1).

The translation works on tokens, never on raw text, so string literals
and comments are left untouched.  Every replacement stays on the line
of the token it replaces, which keeps line numbers identical between the
ER2 source and the generated Python.

Transformations (the §1.1 contract):

=============  =====================================
ER2            Python
=============  =====================================
``a ^ b``      ``a ** b``
``a ^^ b``     ``a ^ b``
``a ^= b``     ``a **= b``
``a ^^= b``    ``a ^= b``
``5``          ``__er2_int__(5)``
``sym x, y``   ``x, y = __er2_sym__("x, y")``
``5r``         ``5`` (a plain ``int``)
=============  =====================================
"""

from __future__ import annotations

import ast
import io
import keyword
import tokenize
import warnings

TYPE_CHECKING = False
if TYPE_CHECKING:  # annotations only: ``typing`` costs startup
    from types import CodeType

INTEGER = "__er2_int__"
SYMBOLS = "__er2_sym__"
DIV = "__er2_div__"
POW = "__er2_pow__"

# Tokens after which a new statement starts.
_STATEMENT_START = {
    tokenize.NEWLINE,
    tokenize.NL,
    tokenize.INDENT,
    tokenize.DEDENT,
    tokenize.ENCODING,
}
# Operators that signal bit manipulation on the same line as ``^``.
# Bit manipulation on a line with ``^`` (LANGUAGE.md §2.4 R4): these
# operator tokens, or a hexadecimal or binary literal.  Tokens, not the
# text, so a "|" inside a string or a comment does not count.
_BITWISE_OPS = {"&", "|", "<<", ">>", "~", "&=", "|=", "<<=", ">>="}


class ER2Warning(UserWarning):
    """Warning emitted by the ER2 preparser."""


class IncompleteSourceError(SyntaxError):
    """The source ends inside a bracket or a multi-line string."""


def preparse(source: str, filename: str = "<er2>") -> str:
    """Return the Python translation of the ER2 ``source`` string.

    Raise ``IncompleteSourceError`` if ``source`` ends inside a bracket or a
    multi-line string, and ``SyntaxError`` if it cannot be tokenized.
    """
    lines = source.splitlines(keepends=True)
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except tokenize.TokenError as exc:
        message, (lineno, offset) = exc.args
        error = IncompleteSourceError if "EOF" in message else SyntaxError
        raise error(message, (filename, lineno, offset + 1, None)) from None
    edits: list[tuple[tuple[int, int], tuple[int, int], str]] = []
    _power_and_xor(tokens, edits, lines, filename)
    _sym_statements(tokens, edits, filename)
    _debug_fstrings(tokens, edits, lines)
    raw = _raw_literals(tokens, edits, filename)
    # Integer literals are wrapped in a second pass over valid Python, so
    # that the literals of ``case`` patterns can be found and left alone.
    python = _apply(lines, edits)
    raw = _shifted(raw, edits)
    lines = python.splitlines(keepends=True)
    tokens = list(tokenize.generate_tokens(io.StringIO(python).readline))
    edits = []
    _integer_literals(tokens, edits, _pattern_spans(python, tokens), raw)
    return _apply(lines, edits)


def _raw_literals(tokens, edits, filename):
    """Record the edits for raw literals (``5r``); return their positions.

    ``5r`` is a plain Python ``int`` (Sage's convention, §1.1): the ``r``
    is removed and the literal is not wrapped.  ``5r`` is a syntax error
    in Python, so this cannot change the meaning of Python code.  Since
    D22 every integer is an ``int``, so ``5r`` is deprecated (LANGUAGE.md
    §3.4 R4): it warns, and 1.0 removes it.
    """
    raw = set()
    for number, suffix in zip(tokens, tokens[1:]):
        if (
            number.type == tokenize.NUMBER
            and suffix.type == tokenize.NAME
            and suffix.string == "r"
            and suffix.start == number.end
            and _is_integer(number.string)
        ):
            edits.append((suffix.start, suffix.end, ""))
            raw.add(number.start)
            warnings.warn_explicit(
                f"'{number.string}r' is deprecated: every integer is "
                f"already an int, so write '{number.string}' "
                "(removed in ER2 1.0)",
                FutureWarning,
                filename,
                number.start[0],
            )
    return raw


def _is_integer(text):
    """Whether the NUMBER token ``text`` is an integer literal."""
    try:
        int(text, 0)
    except ValueError:
        return False
    return True


def _shifted(positions, edits):
    """Return where ``positions`` move once the single-line ``edits`` apply."""
    shifts = {}  # row -> [(end column, change in length)]
    for (row, scol), (_, ecol), text in edits:
        shifts.setdefault(row, []).append((ecol, len(text) - (ecol - scol)))
    return {
        (row, col + sum(d for ecol, d in shifts.get(row, ()) if ecol <= col))
        for row, col in positions
    }


def _debug_fstrings(tokens, edits, lines):
    """Record the edits that keep ER2 text in ``f"{expr=}"``.

    Python echoes the source text of a self-documenting expression, which
    would be the preparsed text (``2**__er2_int__(3)=``).  The field
    ``{expr=}`` becomes ``expr={expr!r}``, with the ER2 text as a literal:
    the same output Python gives, with ``!r`` only when there is neither a
    conversion nor a format spec.
    """
    stack = []  # "fstring", or a field: [open_token, depth, state]
    quotes = []
    for i, tok in enumerate(tokens):
        top = stack[-1] if stack else None
        if tok.type == tokenize.FSTRING_START:
            stack.append("fstring")
            quotes.append(tok.string.lstrip("fFrRbBtT"))
            continue
        if tok.type == tokenize.FSTRING_END and top == "fstring":
            stack.pop()
            quotes.pop()
            continue
        if tok.type != tokenize.OP:
            continue
        in_text = top == "fstring" or (
            isinstance(top, list) and top[2] == "spec"
        )
        if tok.string == "{" and in_text:
            stack.append([tok, 0, "expr"])
            continue
        if not isinstance(top, list):
            continue
        field = top
        if field[2] == "spec":
            if tok.string == "}":
                stack.pop()
            continue
        if tok.string in "([{":
            field[1] += 1
        elif tok.string in ")]}" and field[1] > 0:
            field[1] -= 1
        elif tok.string == "}":
            stack.pop()
        elif tok.string == ":" and field[1] == 0:
            field[2] = "spec"
        elif tok.string == "=" and field[1] == 0 and i + 1 < len(tokens):
            _debug_field(
                field[0], tok, tokens[i + 1], quotes[-1], lines, edits
            )


def _debug_field(open_brace, equals, after, quote, lines, edits):
    """Rewrite one ``{expr=...}`` field (see ``_debug_fstrings``)."""
    row = open_brace.start[0]
    if equals.start[0] != row or after.start[0] != row:
        return  # ER2 edits never span lines
    text = lines[row - 1][open_brace.end[1] : after.start[1]]
    if "\\" in text or quote in text:
        return  # cannot be written in the string's literal part
    literal = text.replace("{", "{{").replace("}", "}}")
    edits.append((open_brace.start, open_brace.end, literal + "{"))
    conversion = "!r" if after.string == "}" else ""
    edits.append((equals.start, after.start, conversion))


def _power_and_xor(tokens, edits, lines, filename):
    """Record the edits for ``^``, ``^^``, ``^=`` and ``^^=``."""
    skip = False
    bitwise = _bitwise_lines(tokens)
    for i, tok in enumerate(tokens):
        if skip:
            skip = False
            continue
        if tok.type != tokenize.OP or tok.string not in ("^", "^="):
            continue
        nxt = tokens[i + 1] if i + 1 < len(tokens) else None
        glued = (
            nxt is not None
            and nxt.type == tokenize.OP
            and nxt.start == tok.end
            and tok.string == "^"
            and nxt.string in ("^", "^=")
        )
        if glued:
            # ``^^`` -> ``^`` and ``^^=`` -> ``^=``: Python's XOR.
            edits.append((tok.start, nxt.end, nxt.string))
            skip = True
        else:
            edits.append((tok.start, tok.end, "*" * 2 + tok.string[1:]))
            _warn_if_bitwise(bitwise, tok.start[0], filename)


def _bitwise_lines(tokens):
    """Return the line numbers with bit-manipulation tokens (§2.4 R4)."""
    found = set()
    for tok in tokens:
        if (tok.type == tokenize.OP and tok.string in _BITWISE_OPS) or (
            tok.type == tokenize.NUMBER
            and tok.string[:2].lower() in ("0x", "0b")
        ):
            found.add(tok.start[0])
    return found


def _warn_if_bitwise(bitwise, lineno, filename):
    """Warn when ``^`` shares a line with obvious bit manipulation."""
    if lineno in bitwise:
        warnings.warn_explicit(
            "'^' is a power in ER2; use '^^' for XOR",
            ER2Warning,
            filename,
            lineno,
        )


def _pattern_spans(python, tokens):
    """Return the ``(start, end)`` spans of ``case`` patterns in ``python``.

    A literal pattern (``case 0:``) is compared with ``==``, so it needs no
    ``Integer``, and a call there would be read as a class pattern.  Spans
    are ``(line, column)`` pairs with character columns, like tokens.
    Returns nothing when ``python`` does not parse; compiling it will
    report the error.  ``python`` is parsed only if its ``tokens`` have a
    ``case``.
    """
    if not any(t.type == tokenize.NAME and t.string == "case" for t in tokens):
        return []
    try:
        tree = ast.parse(python)
    except SyntaxError:
        return []
    lines = python.splitlines()
    spans = []
    for node in ast.walk(tree):
        if isinstance(node, ast.match_case):
            pattern = node.pattern
            start = _char_position(lines, pattern.lineno, pattern.col_offset)
            end = _char_position(
                lines, pattern.end_lineno, pattern.end_col_offset
            )
            spans.append((start, end))
    return spans


def _char_position(lines, lineno, byte_offset):
    """Convert an ``ast`` UTF-8 byte offset to a character column."""
    line = lines[lineno - 1].encode("utf-8")
    return lineno, len(line[:byte_offset].decode("utf-8"))


def _integer_literals(tokens, edits, skip=(), raw=()):
    """Record the edits that wrap integer literals in ``__er2_int__``.

    Literals inside the ``skip`` spans (``case`` patterns) and at the
    ``raw`` positions (``5r``) are left alone.
    """
    for tok in tokens:
        if tok.type != tokenize.NUMBER or tok.start in raw:
            continue
        if any(start <= tok.start and tok.end <= end for start, end in skip):
            continue
        # perf/plain-int: integer literals stay plain ``int``; exactness
        # comes from ``exact_tree`` (``/`` and ``**`` become exact calls).
        continue


def _sym_statements(tokens, edits, filename):
    """Record the edits for ``sym`` statements (a soft keyword, D4)."""
    significant = [t for t in tokens if t.type != tokenize.COMMENT]
    for i, tok in enumerate(significant):
        if tok.type != tokenize.NAME or tok.string != "sym":
            continue
        prev = significant[i - 1] if i else None
        at_start = prev is None or prev.type in _STATEMENT_START
        # ``sym NAME`` is never valid Python, so after ``;`` or ``:`` (as in
        # ``if c: sym x``) it can only be a ``sym`` statement.
        at_start = at_start or (
            prev.type == tokenize.OP and prev.string in (";", ":")
        )
        if not at_start:
            continue
        names, j = _symbol_names(significant, i + 1)
        if names is None:
            continue
        end = significant[j - 1].end
        if tok.start[0] != end[0]:
            raise SyntaxError(
                "a 'sym' statement must fit on one line",
                (filename, tok.start[0], tok.start[1] + 1, None),
            )
        target = ", ".join(names) + ("," if len(names) == 1 else "")
        text = f'{target} = {SYMBOLS}("{", ".join(names)}")'
        edits.append((tok.start, end, text))


def _symbol_names(tokens, j):
    """Parse ``name(, name)*`` at ``tokens[j]``; return names and end index.

    Return ``(None, j)`` when the tokens are not a ``sym`` statement, so
    that ``sym = 3`` or ``sym(x)`` stay plain Python.
    """
    names = []
    while True:
        tok = tokens[j] if j < len(tokens) else None
        if (
            tok is None
            or tok.type != tokenize.NAME
            or keyword.iskeyword(tok.string)
        ):
            return None, j
        names.append(tok.string)
        j += 1
        nxt = tokens[j] if j < len(tokens) else None
        if nxt is not None and nxt.type == tokenize.OP and nxt.string == ",":
            j += 1
            continue
        ends = nxt is None or nxt.type in (
            tokenize.NEWLINE,
            tokenize.ENDMARKER,
        )
        ends = ends or (nxt.type == tokenize.OP and nxt.string == ";")
        return (names, j) if ends else (None, j)


def _apply(lines, edits):
    """Apply single-line ``(start, end, text)`` edits; return the source.

    Edits are applied right to left so earlier columns stay valid.
    """
    lines = list(lines)
    for (row, scol), (erow, ecol), text in sorted(edits, reverse=True):
        assert row == erow, "ER2 edits never span lines"
        lines[row - 1] = lines[row - 1][:scol] + text + lines[row - 1][ecol:]
    return "".join(lines)


class _ExactOps(ast.NodeTransformer):
    """Turn ``a / b`` and ``a ** b`` into the exact ER2 calls.

    It also warns when a program uses the prelude's ``Integer``, which
    is deprecated there (LANGUAGE.md §5.1 R5): a module that binds the
    name itself (``from er2 import Integer``) is not warned.
    """

    _CALLS = {ast.Div: DIV, ast.Pow: POW}

    def __init__(self, filename: str = "<er2>") -> None:
        self.filename = filename

    def visit_Module(self, node):
        """Warn once per program that reads ``Integer`` from the prelude."""
        uses = [
            n
            for n in ast.walk(node)
            if isinstance(n, ast.Name)
            and n.id == "Integer"
            and isinstance(n.ctx, ast.Load)
        ]
        if uses and not _binds(node, "Integer"):
            warnings.warn_explicit(
                "'Integer' in the prelude is deprecated: integers are "
                "plain int; use 'from er2 import Integer' if you need it "
                "(removed from the prelude in ER2 1.0)",
                FutureWarning,
                self.filename,
                uses[0].lineno,
            )
        return self.generic_visit(node)

    def _call(self, op, left, right, node):
        call = ast.Call(
            func=ast.Name(id=self._CALLS[type(op)], ctx=ast.Load()),
            args=[left, right],
            keywords=[],
        )
        return ast.copy_location(call, node)

    def visit_BinOp(self, node):
        """Replace ``a / b`` by ``__er2_div__(a, b)``, ``**`` likewise."""
        self.generic_visit(node)
        if type(node.op) in self._CALLS:
            return self._call(node.op, node.left, node.right, node)
        return node

    def visit_AugAssign(self, node):
        """Replace ``x /= y`` by ``x = __er2_div__(x, y)`` for names."""
        self.generic_visit(node)
        if type(node.op) in self._CALLS and isinstance(node.target, ast.Name):
            load = ast.Name(id=node.target.id, ctx=ast.Load())
            value = self._call(node.op, load, node.value, node)
            return ast.copy_location(
                ast.Assign(targets=[node.target], value=value), node
            )
        return node


def _binds(tree, name):
    """Whether ``tree`` binds ``name``: an import, assignment, def, ..."""
    for n in ast.walk(tree):
        if isinstance(n, ast.alias) and (n.asname or n.name) == name:
            return True
        if isinstance(n, ast.Name) and n.id == name:
            if isinstance(n.ctx, ast.Store):
                return True
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == name:
            return True
    return False


def exact_tree(tree: ast.AST, filename: str = "<er2>") -> ast.AST:
    """Return ``tree`` with ``/`` and ``**`` made exact (perf/plain-int)."""
    return ast.fix_missing_locations(_ExactOps(filename).visit(tree))


def compile_er2(
    python: str,
    filename: str,
    mode: str = "exec",
    *,
    dont_inherit: bool = False,
) -> CodeType:
    """Compile preparsed ``python`` with exact ``/`` and ``**``."""
    tree = exact_tree(ast.parse(python, filename, mode), filename)
    # a parsed ``mode`` tree is what ``compile`` takes; typeshed sees AST
    return compile(  # type: ignore[call-overload]
        tree, filename, mode, dont_inherit=dont_inherit
    )
