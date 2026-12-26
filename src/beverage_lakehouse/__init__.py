"""A small lakehouse where a reader sees a whole, checked load or the previous one.

What it does: loads sales files into Delta tables, audits them, and only then publishes them.
Who calls it: the command line (`python -m beverage_lakehouse`), the demo and the tests.
What it returns: the public names live in the modules; nothing runs on import.

    landing file -> bronze -> silver -> gold -> audit -> release -> reader
"""
