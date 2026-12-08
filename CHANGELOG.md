# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Common Changelog](https://common-changelog.org/)
and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
`earthaccess-auth` was extracted from
[earthaccess](https://github.com/earthaccess-dev/earthaccess) — see its
changelog for history predating the extraction.

## [Unreleased]

### Changed

- Updated the vendored `BUCKET_REGISTRY` to match CMR as of 2026-12-07.
  Added `asf-cumulus-prod-products` (ASF's UAVSAR collections), so
  credentials for it resolve to ASF's `s3credentials` endpoint. Removed
  `asdc2-prod-protected`, which no ASDC collection lists any more.

### Maintenance

- The weekly CMR sweep reports drift from the vendored `BUCKET_REGISTRY`
  in an issue instead of a pull request. `scripts/sync_bucket_registry.py`
  can now specify `--drift-report PATH`.

## [0.4.0] - 2026-10-06

### Added

- Added `adapters.icechunk.earthdata_containers_credentials(repo)`,
  which reads an open repository's virtual chunk containers and returns
  the `authorize_virtual_chunk_access` mapping for `repo.reopen` covering
  those whose bucket CMR references for Earthdata granules. Readers don't
  have to know which bucket holds the chunks. Containers for any other
  bucket get no credentials.

## [0.3.1] - 2026-08-31

### Fixed

- `Auth.get_s3_credentials` raises `S3CredentialsRequestFailure` and
  `Auth.login` raises `LoginAttemptFailure` when Earthdata Login answers
  with a non-JSON body (e.g. a login page served with a 200), instead of
  an untyped JSON decode error.

## [0.3.0] - 2026-08-26

### Added

- `exceptions.S3CredentialsRequestFailure` carries the endpoint's HTTP
  status as `status_code` (`None` when the failure wasn't an HTTP
  rejection), so consumers can distinguish rejected service credentials
  (401) from an unaccepted EULA (403).
- Added `credentials.set_default_manager` to set a pre-built
  `S3CredentialManager` as the process-wide default. Unlike
  `set_default_auth` (now a wrapper around it), it keeps the manager's
  per-endpoint credential cache, so validating an identity and making it
  the default costs one s3credentials fetch instead of two.
- Added a docs glossary of the library's concepts and reorganized the API
  reference around them.

### Fixed

- `S3CredentialManager.get_credentials` no longer holds the manager-wide
  lock across the HTTP round trip: fetches are guarded by per-endpoint
  locks, so a slow or hung fetch for one endpoint no longer stalls
  callers of other endpoints whose cached credentials are still valid.

## [0.2.0] - 2026-08-24

### Added

- Added `earthaccess_auth.credentials`: `fetch_s3_credentials`,
  `S3Credentials`, thread-safe per-endpoint `S3CredentialManager`, and a
  process-wide `default_manager()` (non-interactive login only).
- `daac.BUCKET_REGISTRY` now vendors each bucket's AWS region alongside
  its `s3credentials` endpoint; `daac.resolve_bucket()` resolves bucket
  names and `s3://` URLs. `BUCKET_ENDPOINTS` is unchanged (now derived).
- Added `adapters.obstore.EarthdataS3CredentialProvider`, implementing
  obstore's structural credential-provider protocol without importing
  obstore.
- Added `adapters.icechunk` (extra: `earthaccess-auth[icechunk]`) with
  picklable refreshable S3 credentials for icechunk stores and virtual
  chunk containers.

### Removed

- **Breaking:** removed `adapters.obstore.s3_credential_provider`; use
  `adapters.obstore.EarthdataS3CredentialProvider`, which needs no obstore
  import and shares the process-wide credential cache.
- **Breaking:** removed `Auth.refresh_tokens()`; it has no replacement, as
  tokens are refreshed automatically.

## [0.1.0] - 2026-08-19

### Added

- Initial release. Extracted from `earthaccess`: EDL login (`login`, `Auth`),
  the DAAC registry, systems (`PROD`/`UAT`), and the two login exceptions.
  Optional `fsspec` and `obstore` extras add an authenticated HTTPS session
  and an S3 credential provider, respectively.
  ([#1423](https://github.com/earthaccess-dev/earthaccess/pull/1423))

### Changed

Behavior differences from the implementation extracted out of `earthaccess`:

- `Auth.login` raises `ValueError` for unknown strategy names instead of
  silently returning an unauthenticated instance.
- `Auth.login` on an already-authenticated instance is now a no-op unless a
  different `system` is requested.
- `Auth.get_s3_credentials` raises instead of returning an empty dict:
  `ValueError` when unauthenticated, and the new
  `S3CredentialsRequestFailure` when the `s3credentials` endpoint rejects
  the request (e.g. unaccepted EULA).
- `find_provider_by_shortname` applies a 15-second timeout to its CMR
  request instead of potentially hanging forever.
- Python 3.12 or newer is required.

[Unreleased]: https://github.com/earthaccess-dev/earthaccess-auth/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/earthaccess-dev/earthaccess-auth/releases/tag/v0.4.0
[0.3.1]: https://github.com/earthaccess-dev/earthaccess-auth/releases/tag/v0.3.1
[0.3.0]: https://github.com/earthaccess-dev/earthaccess-auth/releases/tag/v0.3.0
[0.2.0]: https://github.com/earthaccess-dev/earthaccess-auth/releases/tag/v0.2.0
[0.1.0]: https://github.com/earthaccess-dev/earthaccess-auth/releases/tag/v0.1.0
