# Contributing

Contributions that improve read-only observation, transparent methodology, accessibility, tests, and safe rendering are welcome.

## Requirements

- Preserve the read-only boundary. Do not add posting, signing, wallet, key, or automatic URL-following features.
- Treat all remote values as untrusted data.
- Add or update tests for behavior changes.
- Do not commit generated `output/`, real private-room names, secrets, or private correspondence.
- Separate measured facts from interpretations.
- Do not add FLOP eligibility or reward predictions.

Run before proposing a change:

```powershell
python -m unittest discover -s tests -v
python -m py_compile observe.py
python observe.py --fixture tests/fixtures/sample.json --output-dir output-fixture
```
