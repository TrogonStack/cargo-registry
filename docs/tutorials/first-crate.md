# Depend on your first crate

This walks through adding `embedded_nats_server` from the TrogonStack registry to a new project.

1. Create a project:

   ```sh
   cargo new hello-trogonstack
   cd hello-trogonstack
   ```

2. Register the registry in `.cargo/config.toml`:

   ```toml
   [registries.trogonstack]
   index = "sparse+https://trogonstack.github.io/cargo-registry/"
   ```

3. Add the dependency to `Cargo.toml`:

   ```toml
   [dependencies]
   embedded_nats_server = { version = "0.1", registry = "trogonstack" }
   ```

4. Build:

   ```sh
   cargo build
   ```

   Cargo fetches the index from GitHub Pages and downloads the archive from a GitHub Release of this repository. `Cargo.lock` records `registry+sparse+https://trogonstack.github.io/cargo-registry/` as the source.
