"""Prove that a person can use the project: the command line and a normal install.

What it does: calls the commands in order and builds the package that a stranger would install.
Who calls it: pytest, on every push.
What it returns: nothing; a failed assertion stops the CI.

    up -> ask -> load (refused) -> clean        pyproject.toml -> wheel -> contract and SQL inside?
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The environment of the second Python.
import os

# The build works on a copy of the source.
import shutil

# A second Python checks the installed form.
import subprocess

# The path of the Python that runs the tests.
import sys

# A wheel is a zip file.
import zipfile

# Paths work the same on all systems.
from pathlib import Path

# pytest gives the fixture that captures what was printed.
import pytest

# The command line without a new process.
from beverage_lakehouse.__main__ import main

# The repository is the folder above tests/.
ROOT = Path(__file__).resolve().parents[1]


# The first five minutes of a newcomer.
def test_the_tour_works_from_an_empty_folder(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """`up` publishes, `ask` answers, `clean` finds nothing to delete yet."""
    # The same option as on the command line.
    root = ["--root", str(tmp_path)]
    # Zero means success.
    assert main([*root, "up"]) == 0
    # The number that the README prints.
    assert "20,100 = 19,900 valid + 100 quarantined + 100 duplicates" in capsys.readouterr().out
    # A question by its name.
    assert main([*root, "ask", "03_lowest_brand_by_region"]) == 0
    # The weakest brand of the synthetic data.
    assert "Cobalto" in capsys.readouterr().out
    # Files younger than seven days stay.
    assert main([*root, "clean"]) == 0
    # Nothing was deleted.
    assert "0 files deleted" in capsys.readouterr().out


# A scheduler reads the exit code, a person reads the message.
def test_a_known_failure_is_one_clear_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A missing file gives exit code 1 and no stack trace."""
    # The landing folder does not exist.
    assert main(["--root", str(tmp_path), "load", "2025-07-02"]) == 1
    # Everything the operator needs is in one line.
    error = capsys.readouterr().err
    # The kind of error comes first.
    assert error.startswith("SourceError: ")
    # One line only.
    assert error.count("\n") == 1


# Windows with Python 3.12 still uses a code page without line characters.
def test_the_answers_print_on_an_old_code_page(tmp_path: Path) -> None:
    """The tour ends well when the output starts as cp1252."""
    # The same environment, with the old code page.
    environment = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    # A new process, because the encoding is chosen at its start.
    command = [sys.executable, "-m", "beverage_lakehouse", "--root", str(tmp_path), "up"]
    # Bytes, so this test does not decode anything itself.
    done = subprocess.run(command, capture_output=True, env=environment, check=False)
    # A character that cannot be printed would end with code 1.
    assert done.returncode == 0, done.stderr


# The old version worked only from the folder of the author.
def test_a_normal_install_contains_the_contract_and_the_sql(tmp_path: Path) -> None:
    """The wheel runs without the repository, in a Python that cannot see the source."""
    # A copy, because a build leaves folders behind and old files there would hide a missing one.
    source = tmp_path / "source"
    # Only what belongs to the package.
    shutil.copytree(ROOT / "src", source / "src", ignore=shutil.ignore_patterns("*.egg-info", "__pycache__"))
    # The definition, the description and the licence.
    for name in ("pyproject.toml", "README.md", "LICENSE"):
        # Same names, same content.
        shutil.copy(ROOT / name, source)
    # The same command as `pip install .`, without the network.
    build = [
        # The Python that runs the tests has pip and setuptools.
        sys.executable,
        # A module, so the PATH of the system does not matter.
        "-m",
        # The tool that a stranger would use.
        "pip",
        # Build only; the environment stays as it is.
        "wheel",
        # Dependencies are here already.
        "--no-deps",
        # Isolation would download setuptools again.
        "--no-build-isolation",
        # The result must not land in the repository.
        "--wheel-dir",
        # pytest deletes this folder later.
        str(tmp_path),
        # The project to build.
        str(source),
    ]
    # The output is kept for the message of a failure.
    done = subprocess.run(build, capture_output=True, encoding="utf-8", check=False)
    # pip explains itself on stderr.
    assert done.returncode == 0, done.stderr
    # Unpacking a wheel is what an install does.
    with zipfile.ZipFile(next(tmp_path.glob("*.whl"))) as wheel:
        # Into a folder that is not the repository.
        wheel.extractall(tmp_path / "installed")
    # The path is set inside the program, so it comes before the linked source.
    program = f"import sys; sys.path.insert(0, {str(tmp_path / 'installed')!r}); import runpy; "
    # Print where the package came from, then run the tour.
    program += "import beverage_lakehouse as b; print(b.__file__); sys.argv[1:] = ['--root', 'work', 'up']; "
    # The same entry point as the command line.
    program += "runpy.run_module('beverage_lakehouse', run_name='__main__')"
    # The second Python with the program above.
    command = [sys.executable, "-c", program]
    # A working folder far from the repository.
    done = subprocess.run(command, cwd=tmp_path, capture_output=True, encoding="utf-8", check=False)
    # A missing contract or SQL file would end here.
    assert done.returncode == 0, done.stderr
    # Proof that the source tree was not used.
    assert str(tmp_path / "installed") in done.stdout.splitlines()[0]
