# Releases and HACS distribution

## Current distribution

The recommended installation path is a **GitHub release through the HACS custom repository**.
The repository is public, publishes releases and provides a one-click HACS installation link in
the [README](../README.md#installation). It is not in the HACS default catalog.

The [changelog](../CHANGELOG.md) distinguishes published versions from Unreleased changes. A fix
on `main` is not automatically part of the latest release. For example, the timestamp fix in
[PR #4](https://github.com/alsd4git/octi-home-assistant/pull/4) is on `main` but was added after
v0.1.3. Select the intended release when installing through HACS.

This is a Home Assistant custom component. An npm or PyPI package is not required for this
installation path; Home Assistant supplies its runtime dependency environment. Manual copying
remains available for development and systems without HACS.

[Issue #10](https://github.com/alsd4git/octi-home-assistant/issues/10) tracks the next release and
the optional default-catalog proposal. It does not imply that publication or submission has
already happened.

## Repository requirements

The integration should live in a public, dedicated GitHub repository. HACS expects the integration under one directory:

```text
custom_components/octi/
```

That directory must contain all runtime files, including `manifest.json`. The repository should also include a clear README, an explicit software license and a `hacs.json` with the integration name. The `brand/icon.png` and `brand/icon@2x.png` assets use the official Octi icon with written permission from the maintainer; they identify the Octi service and must not be presented as the logo or wordmark of this community integration. Keep the repository focused on this integration; do not bundle unrelated Home Assistant components.

The icon is sourced from the upstream Octi asset at commit [`bc9a226`](https://github.com/d4rken-org/octi/tree/bc9a2264994017b41ee2ce84d61a5337a296a878/fastlane/metadata/android/en-US/images) and is kept at both 512px (`icon@2x.png`) and 256px (`icon.png`) resolutions.

The Home Assistant manifest includes `domain`, `name`, `version`, `documentation`, `issue_tracker`, `codeowners`, `config_flow: true`, `integration_type: "hub"` and `iot_class: "cloud_push"`, matching the authenticated WebSocket listener and HTTP fallback.

## CI before publishing

The repository includes GitHub Actions for:

- Home Assistant Hassfest validation;
- HACS validation, using the `hacs/action` integration category;
- Python formatting/linting and unit tests;
- interop fixture fetching and digest verification.

The CI must not fetch an unpinned `main` branch for crypto vectors. Use the full SHA in [`fixture-lock.json`](../fixture-lock.json) and fail on digest or schema changes.

## Preparing the next release

1. Select the reviewed fixes to include, using the Unreleased changelog and open issues. For
   example, [Italian localization #3](https://github.com/alsd4git/octi-home-assistant/issues/3)
   should be included only after its implementation is accepted.
2. Resolve or explicitly document
   [test dependency maintenance #9](https://github.com/alsd4git/octi-home-assistant/issues/9).
   Keep the Home Assistant/Python compatibility claims aligned with the actual test matrix.
   Passing an old compatibility environment does not establish that its dependencies are current.
3. Prepare the version and release notes on a dedicated issue-linked branch. Keep
   `pyproject.toml`, `custom_components/octi/manifest.json` and `OCTI_VERSION` in
   `custom_components/octi/const.py` consistent; move the accepted changes into a dated changelog
   section and update its comparison links.
4. Run the [documented checks](../README.md#validation-and-development), each supported Home
   Assistant/Python test environment, Hassfest and HACS validation. Record the exact commit and
   results for review; do not ignore failing validation checks.
5. On a disposable Home Assistant instance, test a fresh installation and an upgrade from the
   previous release. Check setup, refresh, reauthentication, registry identities and the
   disabled-by-default clipboard/apps entities. Do not use personal credentials in test fixtures,
   logs or screenshots.
6. After maintainer approval and integration, verify the release commit and create the matching
   semver tag and full GitHub release. Update status documentation only to describe what was
   actually published.

These are preparation steps, not an instruction to merge or publish automatically. Release tags
and published releases require explicit maintainer authorization.

## Optional HACS default-catalog submission

A custom repository is enough for early testers. Default-catalog inclusion can improve discovery
once the release and compatibility work is accepted. It uses the existing GitHub account and
repository; it does not require opening an npm or PyPI account.

Before a submission, recheck the [current HACS requirements](https://www.hacs.xyz/docs/publish/include/).
The owner or a major contributor must submit it. The repository must work as a custom repository,
be public on GitHub, pass HACS validation without errors or ignores, pass Hassfest, and have a
full GitHub release published after the checks pass. A tag alone does not meet the submission
requirement.

After separate approval to submit, follow the current `hacs/default` instructions from a dedicated
branch in the submitter's fork. Check the integration domain, manifest, brand assets, license and
repository metadata, and fill in the submission template accurately. Keep the README's
custom-repository status until catalog inclusion has actually been accepted.

The current HACS display name is **Octi for Home Assistant** so the community integration is not mistaken for a first-party Octi client. The technical domain remains `octi` for existing installations.

## References

- [HACS integration publishing requirements](https://www.hacs.xyz/docs/publish/integration/)
- [HACS general repository requirements](https://www.hacs.xyz/docs/publish/start/)
- [HACS default repository submission](https://www.hacs.xyz/docs/publish/include/)
- [HACS validation action](https://www.hacs.xyz/docs/publish/action/)
- [Home Assistant integration manifest](https://developers.home-assistant.io/docs/creating_integration_manifest/)
- [Home Assistant integration quality scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/)
