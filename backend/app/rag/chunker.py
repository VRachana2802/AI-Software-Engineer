"""
Split source files into retrievable chunks.

Python, JavaScript and TypeScript are parsed with Tree-sitter so that chunks
follow function and class boundaries. Every other language (and anything that
does not yield definitions) falls back to overlapping line windows.
"""
from dataclasses import asdict, dataclass
from functools import lru_cache

import tree_sitter_javascript
import tree_sitter_python
import tree_sitter_typescript
from tree_sitter import Language, Node, Parser

MAX_CHUNK_LINES = 120
# Keeps each chunk under the embedding model's input limit, even for minified code.
MAX_CHUNK_CHARS = 6000
OVERLAP_LINES = 10

_GRAMMARS = {
    ".py": tree_sitter_python.language,
    ".js": tree_sitter_javascript.language,
    ".jsx": tree_sitter_javascript.language,
    ".ts": tree_sitter_typescript.language_typescript,
    ".tsx": tree_sitter_typescript.language_tsx,
}

_DEFINITION_TYPES = {
    "function_definition": "function",
    "class_definition": "class",
    "function_declaration": "function",
    "generator_function_declaration": "function",
    "class_declaration": "class",
    "abstract_class_declaration": "class",
    "method_definition": "function",
    "interface_declaration": "interface",
    "type_alias_declaration": "type",
    "enum_declaration": "enum",
}


@dataclass
class CodeChunk:
    path: str
    language: str
    start_line: int  # 1-based, inclusive
    end_line: int  # 1-based, inclusive
    kind: str  # function | class | interface | type | enum | block
    symbol: str | None
    content: str

    def to_dict(self) -> dict:
        return asdict(self)


@lru_cache
def _parser(ext: str) -> Parser:
    return Parser(Language(_GRAMMARS[ext]()))


def _unwrap(node: Node) -> tuple[str, str | None, Node] | None:
    """If `node` is a definition, return (kind, name, definition_node)."""
    if node.type == "decorated_definition":
        inner = node.child_by_field_name("definition")
        return _unwrap(inner) if inner else None
    if node.type == "export_statement":
        inner = node.child_by_field_name("declaration")
        return _unwrap(inner) if inner else None
    if node.type in ("lexical_declaration", "variable_declaration"):
        # const handler = async () => {...}
        for child in node.named_children:
            value = child.child_by_field_name("value")
            if value and value.type in ("arrow_function", "function_expression"):
                name = child.child_by_field_name("name")
                return "function", name.text.decode("utf-8", "ignore") if name else None, value
        return None
    kind = _DEFINITION_TYPES.get(node.type)
    if kind is None:
        return None
    name = node.child_by_field_name("name")
    return kind, name.text.decode("utf-8", "ignore") if name else None, node


class _FileChunker:
    def __init__(self, path: str, language: str, lines: list[str]):
        self.path = path
        self.language = language
        self.lines = lines
        self.chunks: list[CodeChunk] = []

    def emit(self, start: int, end: int, kind: str, symbol: str | None) -> None:
        """Emit lines [start, end) (0-based), splitting anything oversized."""
        while start < end and not self.lines[start].strip():
            start += 1
        while end > start and not self.lines[end - 1].strip():
            end -= 1

        while start < end:
            stop, size = start, 0
            while stop < end and stop - start < MAX_CHUNK_LINES:
                size += len(self.lines[stop]) + 1
                if size > MAX_CHUNK_CHARS and stop > start:
                    break
                stop += 1

            text = "\n".join(self.lines[start:stop])
            # A single enormous line (minified code) is cut by characters.
            for offset in range(0, len(text), MAX_CHUNK_CHARS):
                piece = text[offset : offset + MAX_CHUNK_CHARS]
                if piece.strip():
                    self.chunks.append(
                        CodeChunk(self.path, self.language, start + 1, stop, kind, symbol, piece)
                    )

            if stop >= end:
                break
            start = max(stop - OVERLAP_LINES, start + 1)

    def walk(self, container: Node, start: int, end: int, parent: str | None) -> None:
        """Chunk lines [start, end), using the definitions found inside `container`."""
        cursor = start
        for child in container.named_children:
            found = _unwrap(child)
            if found is None:
                continue
            kind, name, definition = found
            first = max(child.start_point[0], cursor)
            last = min(child.end_point[0] + 1, end)
            if last <= first:
                continue

            if first > cursor:
                self.emit(cursor, first, "block", parent)

            symbol = f"{parent}.{name}" if parent and name else name or parent
            body = definition.child_by_field_name("body")
            too_big = last - first > MAX_CHUNK_LINES
            if too_big and kind == "class" and body is not None:
                self.walk(body, first, last, symbol)
            else:
                self.emit(first, last, kind, symbol)
            cursor = last

        if cursor < end:
            self.emit(cursor, end, "block", parent)


def chunk_source(path: str, ext: str, language: str, source: str) -> list[CodeChunk]:
    """Chunk one file's contents. `path` is relative to the repository root."""
    # Split on "\n" only: str.splitlines() also breaks on form feeds and Unicode
    # separators, which would drift out of step with Tree-sitter's row numbers.
    lines = [line.removesuffix("\r") for line in source.split("\n")]
    chunker = _FileChunker(path, language, lines)

    if ext in _GRAMMARS:
        tree = _parser(ext).parse(source.encode("utf-8"))
        chunker.walk(tree.root_node, 0, len(lines), None)
    else:
        chunker.emit(0, len(lines), "block", None)

    return chunker.chunks
