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

Warning hysteresis latches are stored per config entry using Home Assistant's
storage helper, written only on state transitions and deleted when the entry is
removed. Restore them before the first poll; never restore temperature readings
or connectivity from this store. A fresh reading in the hysteresis band must not
clear an active warning after a restart.
Serialize poll/option evaluation through the warning-storage write, and use the
latest fetched metrics rather than the coordinator's not-yet-published cache.
An options change during a poll must not clear a newly raised warning.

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

## Brand artwork

The editable source for the SFP+ module icon is
[icon.svg](custom_components/monitor_8311/brand/icon.svg), also used by the README.
Home Assistant and HACS require PNG brand assets, so
[scripts/render_icon.py](scripts/render_icon.py) exports transparent 256px and
512px PNGs from that SVG:

```sh
python -m pip install -e '.[artwork]'
python scripts/render_icon.py
```

Commit the SVG source and both generated images under
[brand/](custom_components/monitor_8311/brand/). They are used for both light
and dark backgrounds and are covered by the project's MIT license.

The test suite re-renders the SVG at both sizes and compares the PNG bytes
against the checked-in exports. The renderer is pinned and system fonts are
disabled for reproducibility. CI runs these tests through its existing `pytest`
step. After editing the SVG, regenerate both PNGs before committing. To check
only artwork:

```sh
pytest -q tests/test_artwork.py
```

### Git LFS and distribution

Keep the small runtime brand PNGs in ordinary Git. HACS installs this integration
from GitHub source archives, with a fallback to downloading individual files;
it does not perform a Git LFS checkout. By default, GitHub source archives
contain LFS pointer files instead of their contents.

If large design assets need LFS later, prefer keeping them outside the runtime
integration directory. LFS-tracked runtime files need additional distribution
work: enable GitHub's
[Include Git LFS objects in archives](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-git-lfs-objects-in-archives-of-your-repository)
setting and verify archive contents, or publish a complete release ZIP built
from an LFS-enabled checkout and configure HACS's
[`zip_release` and `filename`](https://www.hacs.xyz/docs/publish/start/#hacsjson).
Do not assume the source-archive setting also resolves individual-file
downloads. Such a workflow also needs LFS-enabled CI checkout and verification
that distributed assets contain actual PNG data, not pointer text.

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
3. Keep the included brand assets under `custom_components/monitor_8311/brand/`
   consistent with the
   [Home Assistant brand image requirements](https://developers.home-assistant.io/docs/creating_integration_file_structure/#brand-images---brand).
4. Pass the [HACS Action](https://www.hacs.xyz/docs/publish/action/) and
   [Hassfest](https://github.com/home-assistant/actions/tree/master/hassfest)
   jobs in the [distribution workflow](.github/workflows/validate.yml).
   HACS validation must pass without ignored checks before submission.
   These run on PRs targeting `main` and pushes to `main`, independently of the
   lint/test workflow. PR edits also run both validators, so a skipped job cannot
   substitute for a passing validation check. Both workflows must pass for the
   release revision.
5. Update the integration manifest and Python project version together, then
   publish a full GitHub release after validation succeeds. A Git tag alone is
   not a release.
6. Submit a pull request adding the repository to the alphabetically sorted
   `integration` list in `hacs/default`. Follow its template, use a feature branch
   based on `master`, and allow maintainer edits. Only the owner or a major
   contributor may submit.

Publication, releases, and submission require GitHub access and are not performed
by the local test suite. Passing validation does not itself list the repository.

The distribution workflow pins checkout to a commit and runs the official HACS
and Hassfest container images directly by digest. Their wrapper actions reference
mutable images, so pinning only wrapper commits would not pin the executed
validator code. Keep the image digests current through reviewed PRs; resolve new
digests from the official registries and verify the image entrypoints before
updating. HACS receives the same immutable GitHub revision checked by Hassfest,
with no host mounts and only the repository token, category, repository, and
revision passed into its container. Hassfest receives only a read-only workspace
mount, and checkout does not persist credentials there. Neither validator receives
the runner's Docker socket or Actions runtime environment.
