**English** | [Português](../pt-BR/adr/0009-emulators-only.md)

# 0009: Emulated cloud storage only

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

A lakehouse usually lives on object storage, and a folder hides its problems. But a teaching case must not need an account, and a computer with real credentials must not be able to use them by accident.

## Decision

Amazon S3 runs on moto and Azure Blob on Azurite, both on 127.0.0.1. Before any cloud library is imported, `isolate()` removes real credentials and puts fake ones in their place. `Lake` refuses every remote address whose endpoint is not on this computer. The public test key of Azurite is not written anywhere here: both libraries know it and need only the switch for the emulator.

## Options refused

- Docker images: one more program to install.
- Google Cloud Storage: Google publishes a test bench for the maintainers of its libraries, not a package for users. The emulator on PyPI is the work of one person and marks itself as alpha.
- A free cloud account: needs a card, and the numbers would change.

## Consequences

- The same integration test runs on both emulators.
- The S3 test is part of the normal suite. The Azure test is skipped with its reason when Node.js, the package or port 10000 is missing.
- Permissions, limits, latency and cost of a real cloud stay untested.

## The sign that it is time to change

Somebody wants to run it on a real account. Then replace the wall in `Lake` by an allowlist, in a change of its own, and start in a test account.

## Sources

- Moto. *Server mode*. Official documentation. [Link](https://docs.getmoto.org/en/latest/docs/server_mode.html)
- Microsoft. *Install and run the Azurite emulator*. Microsoft Learn. [Link](https://learn.microsoft.com/en-us/azure/storage/common/storage-install-azurite)
- Google. *storage-testbench*. Official repository. [Link](https://github.com/googleapis/storage-testbench)
