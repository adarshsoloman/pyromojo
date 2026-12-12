# Golden vectors

`golden_cases.json` contains 43 reviewed differential cases generated from exact
CPython 3.12.3. Regenerate or verify it with:

```bash
/usr/bin/python3.12 generate_vectors.py --check
```

The file includes the generator version, fixed seed, reference version, each
case configuration, and the expected JSON-safe result. The library test task
runs the drift check before pytest.
