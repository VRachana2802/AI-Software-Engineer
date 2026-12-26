from app.rag.chunker import MAX_CHUNK_CHARS, MAX_CHUNK_LINES, chunk_source


def _symbols(chunks):
    return {(c.kind, c.symbol) for c in chunks}


def test_python_chunks_follow_definitions():
    source = "import os\n\n@decorator\ndef first():\n    return 1\n\n\nclass Second:\n    pass\n\nX = 1\n"
    chunks = chunk_source("a.py", ".py", "Python", source)

    assert ("function", "first") in _symbols(chunks)
    assert ("class", "Second") in _symbols(chunks)
    first = next(c for c in chunks if c.symbol == "first")
    assert (first.start_line, first.end_line) == (3, 5)  # decorator included
    assert "import os" in chunks[0].content
    assert chunks[-1].content == "X = 1"


def test_large_class_is_split_into_methods():
    methods = "".join(f"    def m{i}(self):\n" + "        x = 1\n" * 30 for i in range(6))
    chunks = chunk_source("b.py", ".py", "Python", "class Big:\n" + methods)

    assert ("function", "Big.m0") in _symbols(chunks)
    assert ("function", "Big.m5") in _symbols(chunks)


def test_typescript_exports_and_arrow_functions():
    source = (
        "export interface User { id: string }\n"
        "export const getUser = async (id: string) => {\n  return id;\n};\n"
        "export function save(u: User) {}\n"
    )
    chunks = chunk_source("c.ts", ".ts", "TypeScript", source)

    assert _symbols(chunks) == {("interface", "User"), ("function", "getUser"), ("function", "save")}


def test_oversized_files_and_minified_lines_stay_within_limits():
    long_file = "\n".join(f"line {i}" for i in range(500))
    windows = chunk_source("d.md", ".md", "Markdown", long_file)
    assert all(c.end_line - c.start_line < MAX_CHUNK_LINES for c in windows)
    assert windows[0].start_line == 1 and windows[-1].end_line == 500

    minified = chunk_source("e.js", ".js", "JavaScript", "var a=1;" * 3000)
    assert minified and all(len(c.content) <= MAX_CHUNK_CHARS for c in minified)


def test_line_numbers_survive_crlf_and_form_feeds():
    source = "x = 1\r\n\x0c\r\ndef f():\r\n    pass\r\n"
    chunk = next(c for c in chunk_source("f.py", ".py", "Python", source) if c.symbol == "f")
    assert (chunk.start_line, chunk.end_line) == (3, 4)
    assert chunk.content == "def f():\n    pass"


def test_empty_file_produces_no_chunks():
    assert chunk_source("g.py", ".py", "Python", "\n\n") == []
