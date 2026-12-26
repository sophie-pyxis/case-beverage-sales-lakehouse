"""Start a cloud storage emulator on this computer, so no real account can ever be involved.

What it does: runs moto (Amazon S3) or Azurite (Azure Blob) and gives back a `Lake` that uses it.
Who calls it: `python -m beverage_lakehouse up --on s3|azure` and the integration tests.
What it returns: a context manager with a `Lake`; the emulator stops when the block ends.

    isolate() -> remove real credentials -> start emulator on 127.0.0.1 -> Lake -> stop
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# logging silences one line per request from the S3 emulator.
import logging

# The environment is where real credentials would be found.
import os

# which() finds npx, also under its Windows name.
import shutil

# socket tells whether a port is free.
import socket

# Azurite is a Node program, so it runs as a separate process.
import subprocess

# The emulator keeps its files in a folder that disappears afterwards.
import tempfile

# Waiting for a server needs small pauses.
import time

# Iterator is the return type of a context manager.
from collections.abc import Iterator

# The block of the caller sits between start and stop.
from contextlib import contextmanager

# A path that does not exist hides the real settings files.
from pathlib import Path

# The rest of the project only knows a lake, not the emulator behind it.
from .store import Lake

# These ports are free on most computers and easy to recognise.
S3_PORTS = range(8110, 8120)
# The storage library looks for Azurite on this port and offers no other setting without a key.
AZURE_PORT = 10000
# A fixed version, because the newest one of tomorrow was not tested.
AZURITE = "azurite@3.38.0"
# The name of the bucket and of the container.
BUCKET = "lake"
# Settings that could lead to a real account, or to an emulator somewhere else.
DANGEROUS: tuple[str, ...] = (
    # Chooses a named account.
    "AWS_PROFILE",
    # The older name of the same setting.
    "AWS_DEFAULT_PROFILE",
    # A temporary key of a real account.
    "AWS_SESSION_TOKEN",
    # A role that a library could take on.
    "AWS_ROLE_ARN",
    # The identity of a cloud machine.
    "AWS_WEB_IDENTITY_TOKEN_FILE",
)
# The same for Azure; the last one would move the address of the emulator.
DANGEROUS += ("AZURE_STORAGE_CONNECTION_STRING", "AZURE_STORAGE_KEY", "AZURE_CLIENT_SECRET", "AZURITE_BLOB_STORAGE_URL")
# Nothing listens on port 9, so a client that ignores its settings fails at once.
NOWHERE = "http://127.0.0.1:9"


# A named error becomes the reason of a skipped test.
class EmulatorError(RuntimeError):
    """The emulator cannot run on this computer; the message says what is missing."""


# This computer may hold real credentials, and a library would use them without asking.
def isolate() -> None:
    """Hide every real cloud credential from this process and from its children."""
    # Remove what cannot be replaced by a harmless value.
    for name in DANGEROUS:
        # A missing variable is already safe.
        os.environ.pop(name, None)
    # A file that does not exist replaces the real settings files.
    nothing = str(Path(tempfile.gettempdir()) / "no-cloud-settings-here")
    # Fake values win over any other place where a library would look.
    os.environ.update(
        # An invented name; the emulator accepts any.
        AWS_ACCESS_KEY_ID="testing",
        # Not a secret: it opens nothing.
        AWS_SECRET_ACCESS_KEY="testing",
        # Hides the profiles of the user.
        AWS_CONFIG_FILE=nothing,
        # Hides the keys of the user.
        AWS_SHARED_CREDENTIALS_FILE=nothing,
        # Stops the search for the identity of a cloud machine.
        AWS_EC2_METADATA_DISABLED="true",
        # The default address refuses every call; each emulator gives its own explicitly.
        AWS_ENDPOINT_URL=NOWHERE,
        # A region is required, although nothing is stored in it.
        AWS_REGION="us-east-1",
    )


# A busy port would send the data to somebody else's program.
def is_free(port: int) -> bool:
    """Say whether nothing listens on a local port."""
    # The socket is closed at the end of the block.
    with socket.socket() as probe:
        # A short limit, because a local answer takes no time.
        probe.settimeout(0.5)
        # Zero means that something answered.
        return probe.connect_ex(("127.0.0.1", port)) != 0


# moto is a Python package, so this emulator needs no other program.
@contextmanager
def s3() -> Iterator[Lake]:
    """Run an S3 emulator inside this process and give a lake on it."""
    # Real credentials disappear before any cloud library is imported.
    isolate()
    # The emulator is an optional package.
    try:
        # boto3 creates the bucket; deltalake cannot.
        import boto3

        # The server version of moto listens on a real port, which the Rust client needs.
        from moto.server import ThreadedMotoServer
    # A plain install of the project does not include it.
    except ImportError as error:
        # Say how to get it.
        raise EmulatorError("the S3 emulator needs: pip install 'beverage-lakehouse[emulators]'") from error
    # The first free port of the range.
    port = next((port for port in S3_PORTS if is_free(port)), None)
    # All ten in use is unlikely, but it must not end in a strange error.
    if port is None:
        # Name the range, so the user can free one.
        raise EmulatorError(f"no free port between {S3_PORTS.start} and {S3_PORTS.stop - 1}")
    # One log line per request would hide the messages of the pipeline.
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    # Only this computer can reach the address.
    server = ThreadedMotoServer(ip_address="127.0.0.1", port=port, verbose=False)
    # Runs in a thread beside the pipeline.
    server.start()
    # Stop the server even when the block fails.
    try:
        # The address is passed explicitly to every client.
        endpoint = f"http://127.0.0.1:{port}"
        # Explicit fake keys, so the client never looks for others.
        keys = {"aws_access_key_id": "testing", "aws_secret_access_key": "testing", "region_name": "us-east-1"}
        # The bucket must exist before the first table.
        boto3.client("s3", endpoint_url=endpoint, **keys).create_bucket(Bucket=BUCKET)
        # The same facts under the names that deltalake uses.
        options = {"AWS_ENDPOINT_URL": endpoint, "AWS_ALLOW_HTTP": "true", "AWS_REGION": "us-east-1"}
        # The block of the caller runs here.
        yield Lake(f"s3://{BUCKET}", {**options, "AWS_ACCESS_KEY_ID": "testing", "AWS_SECRET_ACCESS_KEY": "testing"})
    # Runs after success and after failure.
    finally:
        # Free the port and the memory.
        server.stop()


# Azurite is the emulator that Microsoft publishes; it needs Node, but no Docker.
@contextmanager
def azure(download: bool = False) -> Iterator[Lake]:
    """Run Azurite and give a lake on it; without `download` it must be in the npm cache."""
    # Real credentials disappear before any cloud library is imported.
    isolate()
    # The container is created with the library of Microsoft.
    try:
        # deltalake writes blobs, but does not create a container.
        from azure.storage.blob import BlobServiceClient
    # A plain install of the project does not include it.
    except ImportError as error:
        # Say how to get it.
        raise EmulatorError("the Azure emulator needs: pip install 'beverage-lakehouse[emulators]'") from error
    # npx comes with Node.
    npx = shutil.which("npx")
    # Without Node this part of the project is skipped, and nothing else is lost.
    if npx is None:
        # The reason appears in the test report.
        raise EmulatorError("the Azure emulator needs Node.js, and npx was not found")
    # Another Azurite may be running with somebody else's data.
    if not is_free(AZURE_PORT):
        # Never write into it.
        raise EmulatorError(f"port {AZURE_PORT} is in use, and the storage library accepts no other port for Azurite")
    # A test must not download anything, so it uses only what is already there.
    source = [] if download else ["--offline"]
    # --yes answers the question of npx, which would wait for ever in a script.
    command = [npx, "--yes", *source, "--package", AZURITE, "azurite-blob", "--blobHost", "127.0.0.1", "--silent"]
    # The files of the emulator live in a temporary folder.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        # Newer clients than the emulator are accepted, since only basic calls are used.
        command += ["--blobPort", str(AZURE_PORT), "--location", folder, "--skipApiVersionCheck"]
        # The output is hidden, because a missing package is reported below.
        process = subprocess.Popen(
            # The words prepared above.
            command,
            # No input, so npx can never wait for an answer.
            stdin=subprocess.DEVNULL,
            # Its messages would mix with those of the pipeline.
            stdout=subprocess.DEVNULL,
            # Errors are reported below in our own words.
            stderr=subprocess.DEVNULL,
        )
        # Stop the process even when the block fails.
        try:
            # The first start may have to download the package.
            deadline = time.monotonic() + (120 if download else 30)
            # Wait until something answers on the port.
            while is_free(AZURE_PORT):
                # The process ended, or it takes too long.
                if process.poll() is not None or time.monotonic() > deadline:
                    # The most likely cause is a package that was never downloaded.
                    raise EmulatorError(f"{AZURITE} did not start; run once: python3 tasks.py azure")
                # Ask again soon.
                time.sleep(0.2)
            # This text is a documented shortcut: the library knows the public test account, so no key is written here.
            service = BlobServiceClient.from_connection_string("UseDevelopmentStorage=true")
            # The container must exist before the first table.
            service.create_container(BUCKET)
            # The same shortcut for deltalake: test account, 127.0.0.1 and port 10000.
            yield Lake(f"az://{BUCKET}", {"azure_storage_use_emulator": "true"})
        # Runs after success and after failure.
        finally:
            # Ask the process to end; npx passes the signal on to Azurite.
            process.terminate()
            # Wait, so the port is free for the next test.
            process.wait(timeout=20)


# The command line and the tests choose by name.
EMULATORS = {"s3": s3, "azure": azure}
