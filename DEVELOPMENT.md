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
templates use Home Assistant translation resources. Custom integrations ship
complete runtime catalogs under
[translations/](custom_components/monitor_8311/translations/); Home Assistant
does not read [strings.json](custom_components/monitor_8311/strings.json) at
runtime. Keep `translations/en.json` complete because English is the fallback for
every other language. Other translation files use BCP 47 language codes and the
same structure.

Keep machine enum values and placeholder names unchanged. Update the English
runtime catalog and its checked-in `strings.json` mirror together; the tests
check their consistency. The mirror supports this repository's validation, but
`translations/en.json` is the file Home Assistant loads.
Notification templates use the translated `issues` title/description catalog
without creating Repairs entries. Home Assistant's temperature and binary-sensor
device classes supply localized units and standard connected/problem labels.

## Brand artwork

The editable source for the SFP+ module icon is
[icon.svg](custom_components/monitor_8311/brand/icon.svg), also used by the README.
Home Assistant and Marketplace use PNG
[brand assets](https://contributors.home-assistant.io/core/integrations/brands/#brand-images-for-custom-integrations),
so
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

Keep the small runtime brand PNGs in ordinary Git. Marketplace catalog versions
install from a GitHub release asset or source archive; custom repositories and
non-default versions use the GitHub API. None of these paths performs a Git LFS
checkout. By default, generated source archives can contain LFS pointer files
instead of their contents.

If large design assets need LFS later, prefer keeping them outside the runtime
integration directory. LFS-tracked runtime files need additional distribution
work: enable GitHub's
[Include Git LFS objects in archives](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-git-lfs-objects-in-archives-of-your-repository)
setting and verify archive contents, or publish a complete release ZIP built
from an LFS-enabled checkout and configure Marketplace's
[`zip_release` and `filename`](https://contributors.home-assistant.io/marketplace/guides/releases/#ship-a-zip-file).
Do not assume the source-archive setting also resolves individual-file
downloads. Such a workflow also needs LFS-enabled CI checkout and verification
that distributed assets contain actual PNG data, not pointer text.

## Consumer documentation

Keep the [README](README.md) focused on installation, configuration, supported
features, and day-to-day use. Put architecture, testing, translation contribution,
release preparation, and maintainer instructions in this guide.

Wrap GitHub-only installation guidance in
`<!-- ha-marketplace:exclude-start -->` and
`<!-- ha-marketplace:exclude-end -->` comments. Home Assistant 2026.12 and
later removes marked sections from the Marketplace's rendered README because
the repository page already has an **Install** button. GitHub still renders the
installation guidance for repository visitors.

## Marketplace distribution and releases

[Marketplace](https://www.home-assistant.io/integrations/marketplace/) is built
into Home Assistant starting with 2026.11. It grew out of HACS, so several
required publishing interfaces retain their old names:

- [hacs.json](hacs.json) is the Marketplace repository manifest. Marketplace
  reads it for every version it installs.
- The Marketplace validation action is still published as
  [hacs/action](https://github.com/hacs/action).
- The shared Marketplace catalog is still maintained in
  [hacs/default](https://github.com/hacs/default).

Do not describe those compatibility names as a separate installer. Marketplace
custom repositories and default-catalog inclusion are separate:

- A public GitHub repository meeting the
  [repository structure](https://contributors.home-assistant.io/marketplace/reference/repository-structure/#integrations)
  and
  [custom-integration requirements](https://contributors.home-assistant.io/marketplace/guides/integrations/)
  can be installed under **Settings > Marketplace > Add from link** as a custom
  repository. Only administrators can add one, and a GitHub connection is
  required to read and update it.
- To appear in the default catalog without users adding a repository URL,
  submit it to `hacs/default` and obtain approval. See the
  [catalog submission guide](https://contributors.home-assistant.io/marketplace/guides/catalog/).
  Local Marketplace metadata alone does not provide catalog inclusion.

Before submitting:

1. Publish the repository publicly with a description, relevant topics, and
   issues enabled. Verify the repository URLs in the integration manifest and
   README match the published location.
2. Keep one integration under `custom_components/` and all of its runtime files
   inside that integration's directory. Keep [hacs.json](hacs.json) in the
   repository root and maintain the required
   [manifest fields](custom_components/monitor_8311/manifest.json). Add valid
   manifest `categories` and `connectivity` values when they apply so users can
   filter the Marketplace catalog by purpose and connection type.
3. Keep the included brand assets under `custom_components/monitor_8311/brand/`
   consistent with Home Assistant's
   [custom-integration brand requirements](https://contributors.home-assistant.io/core/integrations/brands/#brand-images-for-custom-integrations).
4. Pass the
   [Marketplace validation action](https://contributors.home-assistant.io/marketplace/reference/validation/)
   and
   [Hassfest](https://github.com/home-assistant/actions/tree/master/hassfest)
   jobs in the [distribution workflow](.github/workflows/validate.yml).
   Marketplace validation must pass without ignored checks before submission.
   These jobs run on PRs targeting `main` and pushes to `main`, independently of
   the lint/test workflow. PR edits also run both validators, so a skipped job
   cannot substitute for a passing validation check. Both workflows must pass
   for the release revision.
5. Update the integration manifest and Python project version together, then
   publish a full GitHub release after validation succeeds. The release tag and
   manifest version must match, and the release body should explain user-visible
   changes and any required action. A Git tag alone is not a release. Set
   [`homeassistant`](https://contributors.home-assistant.io/marketplace/reference/hacs-json/#keys)
   only when that release actually needs a newer Home Assistant version.
6. Submit a pull request adding the repository to the alphabetically sorted
   `integration` list in `hacs/default`. Follow its template, use a feature branch
   based on `master`, and allow maintainer edits. Only the owner or a major
   contributor may submit.

Publication, releases, and submission require GitHub access and are not
performed by the local test suite. Passing validation does not itself list the
repository. After publication, the catalog and Marketplace each refresh on
their own schedules, so a release can take several hours to appear under
**Settings > Updates**.

The distribution workflow pins checkout to a commit and runs the official
Marketplace validation and Hassfest container images directly by digest. Their
wrapper actions reference mutable images, so pinning only wrapper commits would
not pin the executed validator code. Keep the image digests current through
reviewed PRs; resolve new digests from the official registries and verify the
image entrypoints before updating. The Marketplace validation container retains
its upstream `hacs/action` name and receives the same immutable GitHub revision
checked by Hassfest, with no host mounts and only the repository token, category,
repository, and revision passed into its container. Hassfest receives only a
read-only workspace mount, and checkout does not persist credentials there.
Neither validator receives the runner's Docker socket or Actions runtime
environment.
