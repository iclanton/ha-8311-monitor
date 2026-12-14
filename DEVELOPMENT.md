# Development guide

## Local setup and validation

Use Python 3.14:

```sh
python3.14 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
ruff check .
ruff format --check .
pytest -q
```

Tests use Home Assistant's custom-component fixtures and mocked HTTP; they do not
need an ONT or network credentials. The [test workflow](.github/workflows/test.yml)
runs the same checks.

## Protocol and entity behavior

Each poll makes one read-only request to `/cgi-bin/luci/8311/metrics`.
No authentication or ONT writes are performed.

The endpoint exposes no immutable device identifier. Device identity belongs to
the config entry, so reconfiguration must preserve the entry when its address
changes. Do not silently take over or delete another integration's entities.

PON state is a translated enum. Code `51` maps to `associated`, displayed in
English as "O5.1: Operational (associated)". The `raw_state_code` attribute retains
the original code. Unrecognized codes have an explicit `unrecognized` state and
must not imply a working link. Non-finite optical power, such as `"-inf"` with no
signal, is unavailable rather than reported as zero.

Temperatures are rounded before publication, and unchanged values do not force
history events. Only the three temperature sensors advertise long-term
measurement statistics. Do not change global recorder configuration or retention.
Threshold changes evaluate the latest cached measurements without forcing an
extra poll or making stale measurements available after a connection failure.

## Internationalization

Entity names, enum states, setup/options forms, setup errors, and notification
templates use Home Assistant translation resources. English is included as the
fallback. Add translations under
[translations/](custom_components/monitor_8311/translations/) using the structure
of [strings.json](custom_components/monitor_8311/strings.json).

Keep machine enum values and placeholder names unchanged. Update the English
catalog alongside the source strings; the tests check their consistency.
Notification templates use the translated `issues` title/description catalog
without creating Repairs entries. Home Assistant's temperature and binary-sensor
device classes supply localized units and standard connected/problem labels.

## Consumer documentation

Keep the [README](README.md) focused on installation, configuration, supported
features, and day-to-day use. Put architecture, testing, translation contribution,
release preparation, and maintainer instructions in this guide.

## HACS distribution and releases

HACS custom repositories and default-catalog inclusion are separate:

- A public GitHub repository meeting the
  [general](https://www.hacs.xyz/docs/publish/start/) and
  [integration requirements](https://www.hacs.xyz/docs/publish/integration/) can
  be installed by adding its URL as a custom **Integration** repository.
- To appear in the default catalog without users adding a repository URL, submit
  it to [hacs/default](https://github.com/hacs/default) and obtain approval.
  See the [submission requirements](https://www.hacs.xyz/docs/publish/include/).
  Local HACS metadata alone does not provide default-catalog inclusion.

Before submitting:

1. Publish the repository publicly with a description, relevant topics, and
   issues enabled. Verify the repository URLs in the integration manifest and
   README match the published location.
2. Keep one integration under `custom_components/` and its runtime files inside
   that integration's directory. Keep [hacs.json](hacs.json) in the repository
   root and maintain the required
   [manifest fields](custom_components/monitor_8311/manifest.json).
3. Add brand assets under `custom_components/monitor_8311/brand/`, including at
   least `icon.png`, following the
   [Home Assistant brand image requirements](https://developers.home-assistant.io/docs/creating_integration_file_structure/#brand-images---brand).
4. Add and pass the [HACS Action](https://www.hacs.xyz/docs/publish/action/) and
   [Hassfest](https://github.com/home-assistant/actions/tree/master/hassfest)
   workflows. HACS validation must pass without ignored checks before submission.
   The test workflow does not replace these distribution checks.
5. Update the integration manifest and Python project version together, then
   publish a full GitHub release after validation succeeds. A Git tag alone is
   not a release.
6. Submit a pull request adding the repository to the alphabetically sorted
   `integration` list in `hacs/default`. Follow its template, use a feature branch
   based on `master`, and allow maintainer edits. Only the owner or a major
   contributor may submit.

Brand assets and the two distribution-validation workflows are prerequisites
still to complete before default-catalog submission. Publication, releases, and
submission require GitHub access and are not performed by the local test suite.
