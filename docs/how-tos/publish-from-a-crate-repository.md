# Publish from a crate repository

1. Allow the crate here. Add it to `publishers.json` with the only repository that may publish it, and merge that change:

   ```json
   {
     "my_crate": "TrogonStack/my_crate"
   }
   ```

2. In the crate's `Cargo.toml`, keep it off every other registry:

   ```toml
   [package]
   publish = ["trogonstack"]
   ```

3. Give the crate repository's releaser app `Actions: Read and write` on this repository, so it can start the publish workflow.

4. After the crate repository creates a release tagged `<crate>@v<version>` (see the [tag ADR](https://github.com/straw-hat-team/adr/blob/main/src/adrs/6193134117/README.md)), package the crate from the tag, attest it, attach the `.crate` to that release, and start the publish workflow. The job needs `id-token: write` and `attestations: write`, and must run on a GitHub-hosted runner at the commit the tag points to:

   ```sh
   cargo package
   # actions/attest-build-provenance with subject-path: target/package/*.crate
   gh release upload "$TAG" target/package/*.crate --clobber
   gh workflow run publish.yml -R TrogonStack/cargo-registry \
     -f repository="$GITHUB_REPOSITORY" -f tag="$TAG"
   ```
