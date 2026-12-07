# Publish from a crate repository

1. Allow the crate here. Add it to `publishers.json` with the only repository that may publish it, and merge that change:

   ```json
   {
     "embedded_nats_server": "TrogonStack/embedded_nats_server.rs"
   }
   ```

2. In the crate's `Cargo.toml`, keep it off every other registry:

   ```toml
   [package]
   publish = ["trogonstack"]
   ```

3. Give the crate repository's releaser app `Actions: Read and write` on this repository, so it can start the publish workflow.

4. After the crate repository creates a release, package the crate from the tag, attach the `.crate` to that release, and start the publish workflow:

   ```sh
   cargo package
   gh release upload "$TAG" target/package/*.crate --clobber
   gh workflow run publish.yml -R TrogonStack/cargo-registry \
     -f repository="$GITHUB_REPOSITORY" -f tag="$TAG"
   ```

   [embedded_nats_server.rs](https://github.com/TrogonStack/embedded_nats_server.rs/blob/main/.github/workflows/release-please.yml) runs these steps in its release-please workflow.
