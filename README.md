# cargo-registry

A Cargo registry for TrogonStack crates, hosted entirely on GitHub.

- The index is served by GitHub Pages from this repository's `main` branch.
- Each `.crate` archive is attached to a GitHub Release of this repository, tagged `{crate}-{version}`.

## Using a crate

Register the registry once, in your project's `.cargo/config.toml` or in `~/.cargo/config.toml`:

```toml
[registries.trogonstack]
index = "sparse+https://trogonstack.github.io/cargo-registry/"
```

Then depend on a crate with a normal version requirement:

```toml
[dependencies]
embedded_nats_server = { version = "0.1", registry = "trogonstack" }
```

In CI you can skip the config file and set `CARGO_REGISTRIES_TROGONSTACK_INDEX=sparse+https://trogonstack.github.io/cargo-registry/`.

## Publishing a version

Publishing is automatic. When a crate repository cuts a release with a `.crate` attached, it triggers the `publish` workflow here:

```sh
gh workflow run publish.yml -R TrogonStack/cargo-registry \
  -f repository=TrogonStack/embedded_nats_server.rs -f tag=v0.1.0
```

Maintainers publish by hand with the same command. There is no other path, so manual and automatic publishes go through the same checks.

The workflow downloads the `.crate` from the source release and refuses to continue unless:

- there is exactly one `.crate` file
- the crate name is listed in `publishers.json` and maps to the source repository
- the crate version equals the tag without a leading `v`
- `git.sha1` in `.cargo_vcs_info.json` equals the commit the tag points to
- the archive was not built from a dirty tree

It then creates the release `{crate}-{version}` here with the archive attached, and only afterwards commits the index entry, so the archive is downloadable before the index lists it. Index commits go through the GitHub API and run one at a time.

Rerunning a publish is safe. A version already listed with the same checksum is skipped. A version listed or released with a different archive fails the run: published versions are never rewritten, so a `Cargo.lock` that pins one keeps working.

To allow a new crate, add it to `publishers.json` with the only repository that may publish it.

GitHub Pages caches responses, so a new version can take up to about 10 minutes to become visible to Cargo.

## Tests

```sh
python3 -m unittest discover -s tests
```
