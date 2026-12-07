# How the registry works

The registry is two things GitHub already hosts: a static index and release assets.

The index is Cargo's sparse format, files under `1/`, `2/`, `3/` and two-letter directories, plus `config.json`. They live in `index/`, and GitHub Pages serves them from `main` at the site root, alongside the landing page in `site/`. Nothing else in the repository is deployed.

Each archive is attached to a release of this repository tagged `{crate}@v{version}` (the [tag format](https://github.com/straw-hat-team/adr/blob/main/src/adrs/6193134117/README.md) the crate repository uses too), and `config.json` points Cargo's downloads there. There is no API, so `cargo publish` is not used; the publish workflow is the only way in.

Every archive carries two provenance attestations, signed through Sigstore and bound to its SHA-256. The crate repository attests that its workflow built it from the tagged commit, and the publish workflow refuses an archive without that. This registry then attests its own copy once it has checked it. The index records the same SHA-256, and Cargo rejects any download that does not match.

A publish creates the release before it commits the index entry, so Cargo never sees a version it cannot download. Index commits go through the GitHub contents API, which signs them, and run one at a time so two publishes cannot race on the same file.

Published versions are never rewritten. A lockfile records each archive's checksum, and changing an archive under a published version would break every build that pinned it.

GitHub Pages caches responses for about 10 minutes, so a new version can take that long to reach Cargo.
