"""Fixtures for Repository Analyzer agent tests.

We build a small, real git repository on local disk (not a mock) so the
clone_repository node exercises actual GitPython clone logic against a
`file://` remote, and the language/dependency nodes run against real files.
"""
import textwrap
from pathlib import Path

import git
import pytest


@pytest.fixture
def sample_git_repo(tmp_path: Path) -> str:
    """Create a small multi-language git repo and return its file:// URL."""
    repo_dir = tmp_path / "sample_repo"
    repo_dir.mkdir()

    repo = git.Repo.init(repo_dir, initial_branch="main")
    repo.config_writer().set_value("user", "name", "Test Bot").release()
    repo.config_writer().set_value("user", "email", "test@example.com").release()

    (repo_dir / "app").mkdir()
    (repo_dir / "app" / "__init__.py").write_text("")
    (repo_dir / "app" / "main.py").write_text(
        textwrap.dedent(
            """
            import os
            import json
            from fastapi import FastAPI
            from app.services import helper

            app = FastAPI()
            """
        ).strip()
    )
    (repo_dir / "app" / "services.py").write_text(
        textwrap.dedent(
            """
            import sqlalchemy
            from app.utils import formatting
            """
        ).strip()
    )
    (repo_dir / "app" / "utils.py").write_text("import re\n")

    (repo_dir / "frontend").mkdir()
    (repo_dir / "frontend" / "index.tsx").write_text(
        textwrap.dedent(
            """
            import React from 'react';
            import { helper } from './helper';
            """
        ).strip()
    )

    (repo_dir / "README.md").write_text("# Sample Repo\n\nA test fixture repository.\n")
    (repo_dir / "requirements.txt").write_text("fastapi\nsqlalchemy\n")

    repo.index.add(
        [
            "app/__init__.py",
            "app/main.py",
            "app/services.py",
            "app/utils.py",
            "frontend/index.tsx",
            "README.md",
            "requirements.txt",
        ]
    )
    repo.index.commit("Initial commit")

    return f"file://{repo_dir}"
