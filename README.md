# cargo-registry

A Cargo registry for TrogonStack crates, hosted entirely on GitHub.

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

A version can take up to about 10 minutes to show up after its release, while GitHub Pages refreshes its cache. Published versions are never changed or removed, so a `Cargo.lock` that pins one keeps working.

## Documentation

- [Tutorials](docs/tutorials/README.md)
- [How-tos](docs/how-tos/README.md)
- [References](docs/references/README.md)
- [Explanations](docs/explanations/README.md)

To publish a crate here, see [CONTRIBUTING.md](CONTRIBUTING.md).
