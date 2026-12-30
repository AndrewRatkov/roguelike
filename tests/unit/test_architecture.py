"""Архитектурные ограничения: интерфейс работает с игрой только через команды."""

import ast
from pathlib import Path

import pytest

UI_DIR = Path(__file__).resolve().parents[2] / "src" / "roguelike" / "ui"
ALLOWED = ("roguelike.ui", "roguelike.controller.commands")


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


@pytest.mark.parametrize("path", sorted(UI_DIR.glob("*.py")), ids=lambda p: p.name)
def test_ui_depends_only_on_commands_and_view(path: Path) -> None:
    project = {m for m in imported_modules(path) if m.startswith("roguelike")}
    forbidden = {m for m in project if not m.startswith(ALLOWED)}
    assert not forbidden, f"{path.name} обращается к бизнес-логике напрямую: {forbidden}"
