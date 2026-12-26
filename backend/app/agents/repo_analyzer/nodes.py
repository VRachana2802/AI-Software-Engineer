"""
Node implementations for the Repository Analyzer LangGraph.

Each node is a plain async function: (state) -> partial state update.
This keeps them independently unit-testable without spinning up the graph.
"""
import ast
import os
import re
import shutil
import stat
import sys
import uuid
from pathlib import Path

import git

from app.agents.state import DependencyEdge, LanguageStat, RepoAnalyzerState
from app.core.logging import get_logger

logger = get_logger(__name__)

# Maps file extensions to a human-readable language name.
EXTENSION_LANGUAGE_MAP: dict[str, str] = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".go": "Go",
    ".rs": "Rust",
    ".java": "Java",
    ".rb": "Ruby",
    ".php": "PHP",
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".hpp": "C++",
    ".cs": "C#",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".md": "Markdown",
    ".yml": "YAML",
    ".yaml": "YAML",
    ".json": "JSON",
    ".html": "HTML",
    ".css": "CSS",
    ".sql": "SQL",
}

# Directories we never want to walk into when analyzing a repo.
IGNORED_DIRS = {
    ".git", "node_modules", "__pycache__", "venv", ".venv", "dist", "build",
    ".mypy_cache", ".pytest_cache", "target", ".next", "coverage", "vendor",
}

# Marker files that hint at a well-known framework being in use.
FRAMEWORK_MARKERS: dict[str, str] = {
    "package.json": None,  # resolved dynamically by inspecting dependencies
    "requirements.txt": None,
    "pyproject.toml": None,
    "Cargo.toml": "Rust/Cargo",
    "go.mod": "Go Modules",
    "Gemfile": "Ruby/Bundler",
}

FRAMEWORK_KEYWORDS = {
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "react": "React",
    "next": "Next.js",
    "vue": "Vue.js",
    "express": "Express.js",
    "langchain": "LangChain",
    "langgraph": "LangGraph",
    "sqlalchemy": "SQLAlchemy",
    "torch": "PyTorch",
    "tensorflow": "TensorFlow",
}


async def clone_repository(state: RepoAnalyzerState) -> dict:
    """Clone (or reuse) the target repository to a local working directory."""
    repo_url = state["repo_url"]
    branch = state.get("branch")
    clone_dir = state.get("clone_dir", "./data/repos")

    dest = Path(clone_dir) / str(uuid.uuid4())
    dest.parent.mkdir(parents=True, exist_ok=True)

    logger.info("Cloning %s (branch=%s) into %s", repo_url, branch or "<default>", dest)

    try:
        clone_kwargs = {"depth": 1}
        if branch:
            clone_kwargs["branch"] = branch
        repo = git.Repo.clone_from(repo_url, dest, **clone_kwargs)
        resolved_branch = branch or repo.active_branch.name
        # Release GitPython's handles; Windows cannot delete files that are open.
        repo.close()
    except Exception as exc:  # noqa: BLE001 - surface any clone failure to the graph
        logger.exception("Failed to clone repository %s", repo_url)
        return {"error": f"Failed to clone repository: {exc}"}

    return {"local_path": str(dest), "resolved_branch": resolved_branch}


def _iter_source_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS and not d.startswith(".")]
        for filename in filenames:
            yield Path(dirpath) / filename


async def detect_languages(state: RepoAnalyzerState) -> dict:
    """Walk the repo and compute a language breakdown by file count."""
    if state.get("error"):
        return {}

    root = Path(state["local_path"])
    counts: dict[str, int] = {}
    total_files = 0
    total_lines = 0

    for file_path in _iter_source_files(root):
        ext = file_path.suffix.lower()
        language = EXTENSION_LANGUAGE_MAP.get(ext)
        if language is None:
            continue

        total_files += 1
        counts[language] = counts.get(language, 0) + 1

        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                total_lines += sum(1 for _ in f)
        except OSError:
            continue

    languages: list[LanguageStat] = []
    if total_files > 0:
        for language, count in sorted(counts.items(), key=lambda kv: kv[1], reverse=True):
            languages.append(
                {
                    "language": language,
                    "file_count": count,
                    "percentage": round(100 * count / total_files, 1),
                }
            )

    return {"languages": languages, "total_files": total_files, "total_lines": total_lines}


def _extract_python_imports(file_path: Path) -> set[str]:
    """Return top-level module names imported by a Python file, via the AST (no execution)."""
    try:
        source = file_path.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(source)
    except (SyntaxError, UnicodeDecodeError, OSError):
        return set()

    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                modules.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.level == 0:
                modules.add(node.module.split(".")[0])
    return modules


_JS_IMPORT_RE = re.compile(
    r"""(?:import\s+(?:[\w*{}\s,]+\s+from\s+)?|require\()\s*['"]([^'"]+)['"]"""
)


def _extract_js_imports(file_path: Path) -> set[str]:
    try:
        source = file_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return set()
    return {m.group(1) for m in _JS_IMPORT_RE.finditer(source)}


_STDLIB_LIKE = {
    "os", "sys", "re", "json", "typing", "pathlib", "collections", "itertools",
    "functools", "asyncio", "logging", "datetime", "uuid", "abc", "dataclasses",
}


async def build_dependency_graph(state: RepoAnalyzerState) -> dict:
    """Build a lightweight dependency graph from static import analysis.

    This is intentionally a static, non-executing analysis (AST for Python,
    regex for JS/TS import statements) -- safe to run on untrusted repos.
    """
    if state.get("error"):
        return {}

    root = Path(state["local_path"])
    edges: list[DependencyEdge] = []
    external_deps: set[str] = set()
    top_level_modules: set[str] = set()

    for entry in root.iterdir():
        if entry.is_dir() and entry.name not in IGNORED_DIRS and not entry.name.startswith("."):
            top_level_modules.add(entry.name)

    for file_path in _iter_source_files(root):
        rel = str(file_path.relative_to(root))
        ext = file_path.suffix.lower()

        if ext == ".py":
            imports = _extract_python_imports(file_path)
            for module in imports:
                if module in _STDLIB_LIKE:
                    continue
                kind = "internal" if (root / module).exists() else "import"
                edges.append({"source": rel, "target": module, "kind": kind})
                if kind == "import":
                    external_deps.add(module.lower())
        elif ext in (".js", ".jsx", ".ts", ".tsx"):
            imports = _extract_js_imports(file_path)
            for module in imports:
                kind = "internal" if module.startswith(".") else "import"
                edges.append({"source": rel, "target": module, "kind": kind})
                if kind == "import":
                    external_deps.add(module.split("/")[0].lower())

    notable_frameworks = sorted(
        {name for key, name in FRAMEWORK_KEYWORDS.items() if key in external_deps}
    )

    # Cap edges returned to keep API payloads reasonable; full graph stays
    # available for future "explore full graph" endpoints.
    return {
        "dependency_edges": edges[:500],
        "top_level_modules": sorted(top_level_modules),
        "notable_frameworks": notable_frameworks,
    }


async def summarize_architecture(state: RepoAnalyzerState) -> dict:
    """Produce a human-readable architecture overview.

    Uses the OpenAI API when a key is configured; otherwise falls back to a
    deterministic, template-based summary so the pipeline is always fully
    functional (e.g. in CI, or for users without an API key yet).
    """
    if state.get("error"):
        return {}

    languages = state.get("languages", [])
    total_files = state.get("total_files", 0)
    total_lines = state.get("total_lines", 0)
    frameworks = state.get("notable_frameworks", [])
    modules = state.get("top_level_modules", [])

    from app.core.config import settings

    if settings.OPENAI_API_KEY:
        try:
            overview = await _summarize_with_llm(state)
            return {"overview": overview}
        except Exception:  # noqa: BLE001
            logger.exception("LLM summarization failed, falling back to heuristic summary")

    primary_language = languages[0]["language"] if languages else "unknown"
    framework_str = ", ".join(frameworks) if frameworks else "no widely-known frameworks detected"
    module_str = ", ".join(modules[:8]) if modules else "no top-level modules found"

    overview = (
        f"This repository is primarily written in {primary_language}, spanning "
        f"{total_files} analyzed source files and roughly {total_lines} lines of code. "
        f"It uses {framework_str}. Top-level modules include: {module_str}."
    )
    return {"overview": overview}


async def _summarize_with_llm(state: RepoAnalyzerState) -> str:
    from langchain_openai import ChatOpenAI

    from app.core.config import settings

    llm = ChatOpenAI(model=settings.OPENAI_MODEL, api_key=settings.OPENAI_API_KEY, temperature=0.2)

    prompt = (
        "You are a senior software architect. Given this repository analysis data, "
        "write a concise 3-5 sentence architecture overview for a developer dashboard.\n\n"
        f"Languages: {state.get('languages')}\n"
        f"Total files: {state.get('total_files')}\n"
        f"Total lines: {state.get('total_lines')}\n"
        f"Top-level modules: {state.get('top_level_modules')}\n"
        f"Detected frameworks: {state.get('notable_frameworks')}\n"
    )
    response = await llm.ainvoke(prompt)
    return response.content


def _make_writable_and_retry(func, path, _exc) -> None:
    """Git marks object files read-only, which makes deleting them fail on Windows."""
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except OSError:
        logger.warning("Could not delete %s", path)


def _remove_tree(path: str) -> None:
    # `onerror` was renamed to `onexc` in Python 3.12.
    handler_arg = "onexc" if sys.version_info >= (3, 12) else "onerror"
    shutil.rmtree(path, **{handler_arg: _make_writable_and_retry})


async def cleanup_clone(state: RepoAnalyzerState) -> dict:
    """Remove the cloned working directory now that analysis is complete.

    Left as a distinct node (rather than inline) so a future version can
    choose to keep clones around for the Codebase Indexer agent instead.
    """
    local_path = state.get("local_path")
    if local_path and Path(local_path).exists():
        _remove_tree(local_path)
    return {}
