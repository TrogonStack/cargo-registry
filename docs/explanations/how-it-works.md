# How the registry works

The registry is two things GitHub already hosts: a static index and release assets.

The index is Cargo's sparse format, files under `1/`, `2/`, `3/` and two-letter directories, plus `config.json`. They live in `index/`, and GitHub Pages serves them from `main` at the site root, alongside the landing page in `site/`. Nothing else in the repository is deployed.

Each archive is attached to a release of this repository tagged `{crate}-{version}`, and `config.json` points Cargo's downloads there. There is no API, so `cargo publish` is not used; the publish workflow is the only way in.

A publish creates the release before it commits the index entry, so Cargo never sees a version it cannot download. Index commits go through the GitHub contents API, which signs them, and run one at a time so two publishes cannot race on the same file.

Published versions are never rewritten. A lockfile records each archive's checksum, and changing an archive under a published version would break every build that pinned it.

GitHub Pages caches responses for about 10 minutes, so a new version can take that long to reach Cargo.
