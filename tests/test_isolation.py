"""Prove that no code in this project can reach a real cloud account.

What it does: checks the hidden credentials and tries to open a lake at a real address.
Who calls it: pytest, on every push.
What it returns: nothing; a failed assertion stops the CI.

    real credentials in the environment -> isolate() -> gone; remote address -> Lake -> LakeError
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The place where credentials would be found.
import os

# Paths work the same on all systems.
from pathlib import Path

# pytest gives parameters and expected errors.
import pytest

# The function that hides the credentials.
from beverage_lakehouse.emulators import DANGEROUS, NOWHERE, isolate

# The lake refuses a remote address.
from beverage_lakehouse.store import Lake, LakeError


# conftest.py must have run before this file was imported.
def test_the_test_run_itself_is_isolated() -> None:
    """Only fake keys and an address that refuses every call are visible."""
    # The invented name, not a real key.
    assert os.environ["AWS_ACCESS_KEY_ID"] == "testing"
    # A client without its own address ends at a closed port.
    assert os.environ["AWS_ENDPOINT_URL"] == NOWHERE
    # The settings files of the user are out of sight.
    assert not Path(os.environ["AWS_SHARED_CREDENTIALS_FILE"]).exists()


# A person may have a profile for work in the same terminal.
def test_isolate_hides_real_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every dangerous setting disappears, and fake values take the place of keys."""
    # Pretend that all of them are set.
    for name in DANGEROUS:
        # monkeypatch restores the old state after the test.
        monkeypatch.setenv(name, "real")
    # A key that looks like a real one, but is only a word.
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "real")
    # The code under test.
    isolate()
    # Nothing that could lead to an account is left.
    assert not [name for name in DANGEROUS if name in os.environ]
    # The fake value won.
    assert os.environ["AWS_SECRET_ACCESS_KEY"] == "testing"


# The library boto3 also reads files, so its own view is tested.
def test_boto3_finds_only_the_fake_keys() -> None:
    """The AWS library sees the invented key and the closed address."""
    # Skipped when the optional package is missing.
    boto3 = pytest.importorskip("boto3", reason="boto3 is not installed; it comes with the extra 'emulators'")
    # A client without any setting, the most dangerous kind.
    client = boto3.session.Session().client("s3")
    # The address that refuses everything.
    assert client.meta.endpoint_url == NOWHERE
    # The key that opens nothing.
    assert boto3.session.Session().get_credentials().access_key == "testing"


# The second wall: even with real credentials, a remote address is refused.
@pytest.mark.parametrize(
    # Address of the lake and its settings.
    ("root", "options"),
    # Every way to reach a real service that we could think of.
    [
        # No endpoint means the real Amazon S3.
        ("s3://company-data", {}),
        # A real endpoint, written explicitly.
        ("s3://company-data", {"AWS_ENDPOINT_URL": "https://s3.eu-west-1.amazonaws.com"}),
        # A host name that only starts like a local one.
        ("s3://company-data", {"AWS_ENDPOINT_URL": "http://localhost.example.com"}),
        # Azure without the switch for the emulator.
        ("az://company-data", {}),
        # Google Cloud has no emulator in this project.
        ("gs://company-data", {}),
    ],
)
# The address alone must be enough to refuse it.
def test_a_lake_outside_this_computer_is_refused(root: str, options: dict[str, str]) -> None:
    """The object cannot even be created, so no request is ever sent."""
    # The error comes from the constructor.
    with pytest.raises(LakeError, match="only a local emulator"):
        # No method is called.
        Lake(root, options)


# The emulator switch can be redirected by one variable.
def test_a_moved_azure_emulator_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """The variable of the storage library may not point to another computer."""
    # A host that is not this one.
    monkeypatch.setenv("AZURITE_BLOB_STORAGE_URL", "http://storage.example.com:10000")
    # The switch alone is not enough.
    with pytest.raises(LakeError, match="only a local emulator"):
        # Refused before the first request.
        Lake("az://lake", {"azure_storage_use_emulator": "true"})


# Messages end in logs, and logs are read by many people.
def test_keys_never_appear_in_the_text_of_a_lake() -> None:
    """The settings are left out when a lake is printed."""
    # A local address with an invented key.
    lake = Lake("s3://lake", {"AWS_ENDPOINT_URL": "http://127.0.0.1:8110", "AWS_SECRET_ACCESS_KEY": "hidden-value"})
    # Neither print nor an error message can show it.
    assert "hidden-value" not in repr(lake)
