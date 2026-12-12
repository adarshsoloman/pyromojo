# Python compatibility tests

These tests run under the Pixi Python but delegate every oracle operation to a
separate exact **CPython 3.12.3** process (`/usr/bin/python3.12` by default, or
`PYROMOJO_DIFFLIB_ORACLE`). The oracle runner never imports the Mojo library.

The suite covers golden vectors, seeded core/autojunk/text/close/callback
campaigns, setters, Unicode text, and native error contracts. See the library
README compatibility matrix for measured boundaries.
