import subprocess
import sys
from pathlib import Path

import pytest

from roguelike import __version__
from roguelike.app import main


def test_requires_terminal(capsys: pytest.CaptureFixture[str]) -> None:
    # Под pytest stdin не терминал: игра не запускается и сообщает почему.
    assert main([]) == 1
    assert "терминал" in capsys.readouterr().err


def test_reports_broken_content(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--content", str(tmp_path)]) == 2
    assert "mobs.toml" in capsys.readouterr().err


def test_version_flag(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_runs_as_module() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "roguelike", "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert __version__ in result.stdout
