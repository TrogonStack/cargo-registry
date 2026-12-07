# Register the registry in a project

This walks through registering the TrogonStack registry in a new project and depending on a crate from it. Replace `my_crate` and its version with the crate you want.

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
   my_crate = { version = "1", registry = "trogonstack" }
   ```

4. Build:

   ```sh
   cargo build
   ```

   Cargo fetches the index from GitHub Pages and downloads the archive from a GitHub Release of this repository. `Cargo.lock` records `registry+sparse+https://trogonstack.github.io/cargo-registry/` as the source.

To learn more about how Cargo works with registries like this one, read [Registries](https://doc.rust-lang.org/cargo/reference/registries.html) in the Cargo Book.
