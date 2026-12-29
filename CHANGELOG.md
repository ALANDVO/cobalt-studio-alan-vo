# Changelog

## 1.11.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.10.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.9.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.8.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.7.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.6.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.5.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.4.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.3.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

### Fixes since last checkpoint

- Binary compatibility check now integrated into resolution creation: when `base_path` is provided, the resolver checks installed Node binaries and reports `incompatible` status if the matched binary cannot start (missing file, wrong architecture, non-executable)
- Added `base_path` field to `ResolutionIn` schema and frontend `ResolutionInput` type
- Fixed `BinaryInfo` serialization in `_insert_resolution` to use the version key instead of non-existent `info.version` attribute

### Tests

- Added resolver tests for binary compatibility: `test_incompatible_binary_returns_incompatible_status`, `test_compatible_binary_returns_satisfied_status`, `test_binary_info_not_provided_returns_satisfied`
- Added API tests for binary check endpoint: `test_binary_check_endpoint_returns_compatibility_info`, `test_binary_check_endpoint_reports_missing_binary`
- Added API tests for resolution with binary compatibility: `test_resolution_with_incompatible_binary_returns_incompatible_status`, `test_resolution_with_compatible_binary_returns_satisfied_status`


## 1.2.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

### Fixes since last checkpoint

- Binary compatibility check now integrated into resolution creation: when `base_path` is provided, the resolver checks installed Node binaries and reports `incompatible` status if the matched binary cannot start (missing file, wrong architecture, non-executable)
- Added `base_path` field to `ResolutionIn` schema and frontend `ResolutionInput` type
- Fixed `BinaryInfo` serialization in `_insert_resolution` to use the version key instead of non-existent `info.version` attribute
## 1.1.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

### Enhancements since last checkpoint

- Binary compatibility check: user-configurable Node binaries base path (default `/home/node/.nvm/versions/node`)
- Binary check results now display inline in a table instead of an alert dialog
- Added CSS styles for binary check results table

## 1.0.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.0.0

First checkpoint of Cobalt Studio.

- Resolve a Node pin from `.node-version`, then `.nvmrc`, then `package.json` `engines.node`.
- Select the highest installed release that satisfies an exact version, partial version, comparator range, `lts/*`, or `lts/<codename>`.
- Store a missing install with caller exit code 0, and store an unreadable pin as invalid without falling through.
- Persist projects, resolutions, and an audit row in SQLite, with search and pagination.
- Add a local web UI to create a project, search, resolve, and export the API record.
- Score the resolver against the hand-labeled cases in `backend/app/data/pin_cases.json`.

---

Alan Vo · [alanvo.net](https://alanvo.net) · [X: @alanvoasi](https://x.com/alanvoasi)
