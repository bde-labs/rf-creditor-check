Check one saved ISO 11649 RF creditor reference offline.

[![Checks](https://github.com/bde-labs/rf-creditor-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/rf-creditor-check/actions/workflows/checks.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![dependencies](https://img.shields.io/badge/dependencies-none-green)
![License](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```bash
uvx --from git+https://github.com/bde-labs/rf-creditor-check rf-creditor-check samples/clean.txt
```

```bash
pipx install git+https://github.com/bde-labs/rf-creditor-check
rf-creditor-check samples/clean.txt
```

```bash
python3 -B -m rf_creditor_check samples/clean.txt
```

## Example

```bash
python3 -B -m rf_creditor_check samples/clean.txt
```

```text
rf-creditor-check RF712348231
```

`samples/fail.txt` prints `error bad-check` and exits 1.

## What it checks

The saved text is one RF creditor reference. ASCII spaces are removed. What remains is the letters RF, two digits, and up to 21 letters or digits. Letters convert as A = 10 through Z = 35, and a lower-case letter uses the same number. The first four characters move to the end. The reference passes only when that integer leaves a remainder of 1 when divided by 97.

A print form such as `RF71 2348 231` is the same reference as `RF712348231`.

## Scope and non-goals

The tool reads one local file, or standard input when the file name is `-`. It does not send a payment, look up a creditor, or repair a reference. A second value in the same file is out of scope. Check digits 00, 01, and 99 stay when they leave a remainder of 1. The tool does not rewrite them.

## Contributing

Issues, extra fixtures, and pull requests are welcome at https://github.com/bde-labs/rf-creditor-check/issues.
