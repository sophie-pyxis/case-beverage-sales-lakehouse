"""Read and write Delta tables; the only module that knows where the files are.

What it does: hides the table format and the storage (folder, S3 or Blob emulator) behind few methods.
Who calls it: pipeline.py writes, release.py points, reader.py reads.
What it returns: a write returns the version it created; a read fills a table in DuckDB.

    DuckDB relation -> Lake.write() -> Delta commit -> version number
    version number  -> Lake.read()  -> DuckDB table
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The address of the Azure emulator can be moved by an environment variable.
import os

# suppress marks a failure that is expected and harmless.
from contextlib import suppress

# Frozen, because a lake that changes its address in mid-load would split the data.
from dataclasses import dataclass, field

# urlsplit reads the host of an endpoint without guessing.
from urllib.parse import urlsplit

# DuckDB is the engine that runs the SQL, inside this process.
import duckdb

# deltalake writes the open Delta format from Rust, so no Java is needed.
from deltalake import DeltaTable, QueryBuilder, write_deltalake

# "Not there yet" and "a rival was faster" are normal; a broken disk is not.
from deltalake.exceptions import CommitFailedError, TableNotFoundError

# Short table name to folder; the layer is visible in the path.
TABLES: dict[str, str] = {
    # The sales file as it arrived, all text.
    "bronze_sales": "bronze/sales",
    # The channel reference file as it arrived.
    "bronze_channels": "bronze/channels",
    # One clean row per sale.
    "silver_sales": "silver/sales",
    # Rows that broke the contract, with every reason.
    "silver_quarantine": "silver/quarantine",
    # Rows replaced by another copy, with a pointer to the copy that stayed.
    "silver_duplicates": "silver/duplicates",
    # One row per channel.
    "silver_channels": "silver/channels",
    # Every day between the first and the last sale.
    "dim_date": "gold/dim_date",
    # One row per product.
    "dim_product": "gold/dim_product",
    # One row per channel seen in the sales or in the reference file.
    "dim_channel": "gold/dim_channel",
    # One row per region.
    "dim_region": "gold/dim_region",
    # One row per valid sale.
    "fct_sales": "gold/fct_sales",
    # Net sales by month, region, channel group and brand.
    "agg_sales_month": "gold/agg_sales_month",
}
# The table that points to one version of each table above.
POINTER = "release"
# Delta forgets old log entries after 30 days by default; a release must stay readable for longer.
SETTINGS: dict[str, str | None] = {"delta.logRetentionDuration": "interval 3650 days"}
# Addresses of this computer; any other host is refused below.
LOCAL_HOSTS = {"127.0.0.1", "localhost"}


# A named error, so a wrong address is not mistaken for missing data.
class LakeError(RuntimeError):
    """The lake is not where the settings say, or it may not be used."""


# The address and the access settings of one lake.
@dataclass(frozen=True)
class Lake:
    """A folder or a bucket that holds the Delta tables."""

    # A local path, or an s3:// or az:// address of an emulator.
    root: str
    # Settings for the storage client; empty for a local folder. Hidden from repr, as keys may be inside.
    options: dict[str, str] = field(default_factory=dict, repr=False)

    # This project must never reach a cloud account by accident, so remote means emulator.
    def __post_init__(self) -> None:
        """Refuse a remote address whose endpoint is not on this computer."""
        # A local folder has no endpoint and nothing to protect.
        if "://" not in self.root:
            # Leave before the check of the endpoint.
            return
        # Azurite is chosen by a switch; its address can be moved only by this variable.
        if self.options.get("azure_storage_use_emulator") == "true":
            # Without the variable the storage library uses this computer.
            endpoint = os.environ.get("AZURITE_BLOB_STORAGE_URL", "http://127.0.0.1")
        # Everything else must name its endpoint, or the client would call the real service.
        else:
            # A missing endpoint gives an empty text, which has no host.
            endpoint = self.options.get("AWS_ENDPOINT_URL", "")
        # Only an emulator on this computer may answer.
        if urlsplit(endpoint).hostname not in LOCAL_HOSTS:
            # The message says what to change, and does not print the options.
            raise LakeError(f"{self.root}: only a local emulator is allowed, but the endpoint is {endpoint!r}")

    # One place joins the root and the name, so no module builds a path by hand.
    def uri(self, name: str) -> str:
        """Return the address of a table."""
        # The pointer sits beside the layers, not inside one.
        return f"{self.root}/{TABLES.get(name, name)}"

    # None is a normal answer on the first run, so it is not an exception.
    def open(self, name: str, version: int | None = None) -> DeltaTable | None:
        """Open a table at a version, or at the newest one; None when it does not exist."""
        # Only "not there" becomes None; any other failure must be seen.
        try:
            # The version travels to Delta, which rebuilds the list of files of that moment.
            return DeltaTable(self.uri(name), version=version, storage_options=self.options)
        # A new lake has no tables yet.
        except TableNotFoundError:
            # The caller decides what a missing table means.
            return None

    # Every write in the project goes through here, so a test can break any of them.
    def write(
        # The lake that holds the table.
        self,
        # Short name, a key of TABLES or the pointer.
        name: str,
        # The new content, still in DuckDB.
        rows: duckdb.DuckDBPyRelation,
        # Without a batch the whole table is replaced.
        batch_id: str = "",
        # Without a base the newest version is replaced.
        base: DeltaTable | None = None,
    ) -> int:
        """Replace a table, or one batch of it, in one commit; return the new version."""
        # With an open table Delta notices a rival writer; an address alone creates the table.
        target = base or self.open(name) or self.uri(name)
        # Settings can only be given when the table is created.
        configuration = None if isinstance(target, DeltaTable) else SETTINGS
        # The new files are invisible until the last step, which adds one entry to the log.
        write_deltalake(
            # The open table, or the address of a new one.
            target,
            # Rows stream from DuckDB in Arrow format, without a copy through Python objects.
            rows,
            # Old files stay on disk, so an older version can still be read.
            mode="overwrite",
            # Only the partition of this batch is replaced when a batch is given.
            predicate=f"batch_id = '{batch_id}'" if batch_id else None,
            # One folder per batch in bronze makes that replacement cheap.
            partition_by=["batch_id"] if name.startswith("bronze") else None,
            # See SETTINGS for the reason.
            configuration=configuration,
            # Address and fake keys of the emulator, when there is one.
            storage_options=self.options,
        )
        # An open table already knows its new version; a new table has to be opened once.
        written = target if isinstance(target, DeltaTable) else DeltaTable(self.uri(name), storage_options=self.options)
        # This number is what the release will point to.
        return written.version()

    # Two first loads may arrive together; both need the table, and neither may erase it.
    def create(self, name: str, rows: duckdb.DuckDBPyRelation) -> None:
        """Create a table when it is missing; leave an existing one alone."""
        # Losing this race is fine, because the table then exists.
        with suppress(CommitFailedError):
            # "ignore" keeps the rows of whoever came first.
            write_deltalake(self.uri(name), rows, mode="ignore", configuration=SETTINGS, storage_options=self.options)

    # Reading copies the rows into DuckDB, so later SQL needs no storage at all.
    def read(self, connection: duckdb.DuckDBPyConnection, name: str, version: int, into: str = "") -> None:
        """Load one version of a table into DuckDB, under its short name or another one."""
        # A version that a release points to must exist.
        table = self.open(name, version)
        # A missing one means that somebody deleted files by hand.
        if table is None:
            # Stop with the name, because an empty table would look like zero sales.
            raise LakeError(f"{self.uri(name)}: version {version} is not there")
        # The Rust engine reads the files and gives back a stream of rows.
        rows = QueryBuilder().register("source", table).execute("select * from source")
        # DuckDB finds the stream through this name.
        connection.register("incoming", rows)
        # A stream can be read only once, so the rows are stored as a table.
        connection.execute(f"create or replace table {into or name} as select * from incoming")
        # The used stream must not be read again by mistake.
        connection.unregister("incoming")
