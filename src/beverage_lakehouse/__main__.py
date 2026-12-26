"""The command line: `python -m beverage_lakehouse up | load | ask | clean`.

What it does: turns words typed by a person into calls of the pipeline and the reader.
Who calls it: a person, `python tasks.py up`, or a scheduler.
What it returns: exit code 0, or 1 with one clear line when a load was refused.

    up -> generate a batch -> pipeline.load() -> answers to three questions
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# argparse checks the words and writes the help text.
import argparse

# sys receives the exit code.
import sys

# nullcontext does nothing, for a lake in a plain folder; the other name is the common type.
from contextlib import AbstractContextManager, nullcontext

# The type of a normal output; a test may put something else in its place.
from io import TextIOWrapper

# Paths work the same on all systems.
from pathlib import Path

# The loading side.
from . import emulators, generate, pipeline, reader

# Every error that a person can solve; anything else is a defect and keeps its stack trace.
from .audit import AuditError

# A contract that the code cannot obey.
from .contract import ContractError

# Emulator missing or port in use.
from .emulators import EmulatorError

# Bad batch name or bad file.
from .pipeline import SourceError

# Two loads at the same time, and the cleaning of old files.
from .release import ReleaseConflict, clean

# The lake and its own error.
from .store import Lake, LakeError

# Shown as one line, without a stack trace.
KNOWN = (AuditError, ContractError, EmulatorError, LakeError, ReleaseConflict, SourceError)
# The day of the first synthetic batch.
FIRST_BATCH = "2025-07-01"


# The tour for a newcomer: data, checks and answers in one screen.
def up(root: Path, place: str) -> None:
    """Generate a batch, load it and print every answer."""
    # Files arrive in a folder, wherever the lake is.
    landing = root / "landing" / FIRST_BATCH
    # Known faults let the reader compare the result with the truth.
    print("Synthetic batch:", generate.generate(landing))
    # An emulator lives as long as this block; a folder needs nothing.
    if place == "folder":
        # The lake stays on disk for the other commands.
        target: AbstractContextManager[Lake] = nullcontext(Lake(str(root / "lake")))
    # An emulator was asked for by name.
    elif place == "s3":
        # In this process, without a download.
        target = emulators.s3()
    # The only other choice.
    else:
        # A person asked for it, so the first download is allowed.
        target = emulators.azure(download=True)
    # The same code runs on all three.
    with target as lake:
        # Everything up to the publication.
        outcome = pipeline.load(lake, FIRST_BATCH, landing)
        # The evidence comes before the answers.
        for check in outcome.checks:
            # Name and numbers of the check.
            print(f"[ok] {check.name}: {check.detail}")
        # From here on this is a reader like any other.
        print(f"\nRelease {outcome.release.number} is published in {lake.root}")
        # One connection for the three questions, so all answers come from one release.
        with reader.open_release(lake) as connection:
            # In the order of their numbers.
            for path in sorted(reader.QUESTIONS.glob("*.sql")):
                # The name of the file is the question.
                print(f"\n{path.stem}\n{reader.ask(connection, path.stem)}")


# The words of the command line in one place.
def _parser() -> argparse.ArgumentParser:
    """Describe the commands and their options."""
    # The first line of this file is the help text.
    parser = argparse.ArgumentParser(prog="beverage-lakehouse", description="Load, audit, publish and read sales.")
    # `var` is ignored by Git and removed by the clean task.
    parser.add_argument("--root", type=Path, default=Path("var"), help="folder for landing files and lake")
    # One command per call.
    commands = parser.add_subparsers(dest="command", required=True)
    # The tour.
    # The tour is the first command that a newcomer needs.
    tour = commands.add_parser("up", help="generate one batch, load it and answer three questions")
    # The storage changes, the pipeline does not.
    tour.add_argument("--on", choices=["folder", "s3", "azure"], default="folder", help="where the lake lives")
    # A real feed would call this once a day.
    loading = commands.add_parser("load", help="load the batch in <root>/landing/<batch>")
    # The batch is also the name of its folder.
    loading.add_argument("batch", help="day of the batch, for example 2025-07-02")
    # Reading needs only the name of a question.
    asking = commands.add_parser("ask", help="answer one question from the current release")
    # The list comes from the folder, so a new file is a new question.
    asking.add_argument("question", choices=sorted(path.stem for path in reader.QUESTIONS.glob("*.sql")))
    # An older release answers "what did we say last week?".
    asking.add_argument("--release", type=int, help="number of an older release")
    # Housekeeping.
    # Housekeeping has no options, because the safe values are built in.
    commands.add_parser("clean", help="delete files that the last two releases do not use")
    # The caller parses with it.
    return parser


# Returns a code and never calls exit, so a test can call it.
def main(arguments: list[str] | None = None) -> int:
    """Run one command and return the exit code."""
    # DuckDB draws tables with line characters, which an old Windows code page cannot print.
    if isinstance(sys.stdout, TextIOWrapper):
        # UTF-8 holds every character, on every system.
        sys.stdout.reconfigure(encoding="utf-8")
    # Wrong words end here with a help text.
    options = _parser().parse_args(arguments)
    # Delta needs an absolute path, because a relative one could mean two folders.
    root = options.root.resolve()
    # The lake in the folder; `up` may choose another place.
    lake = Lake(str(root / "lake"))
    # Known failures become one line.
    try:
        # The tour.
        # One branch per command; the parser has already refused other words.
        if options.command == "up":
            # Prints as it goes.
            up(root, options.on)
        # One batch, from its landing folder.
        elif options.command == "load":
            # The release number tells the operator that readers have the new data.
            print(pipeline.load(lake, options.batch, root / "landing" / options.batch).release)
        # One question, from the current or an older release.
        elif options.command == "ask":
            # The connection closes after the answer is printed.
            with reader.open_release(lake, options.release) as connection:
                # DuckDB draws the table.
                print(reader.ask(connection, options.question))
        # Only "clean" is left.
        else:
            # Files of the last two releases stay.
            print(f"{clean(lake)} files deleted")
    # Something that a person can solve.
    except KNOWN as error:
        # stderr keeps the message out of a file with results.
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        # A scheduler sees the failure.
        return 1
    # Success for the shell.
    return 0


# Runs only as a program, never on import.
if __name__ == "__main__":
    # An installed command does the same through pyproject.toml.
    sys.exit(main())
