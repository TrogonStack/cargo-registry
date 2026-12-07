# Verify a crate

Download the archive from this repository's release and check both attestations with the [GitHub CLI](https://cli.github.com/):

```sh
gh release download my_crate@v1.2.3 -R TrogonStack/cargo-registry -p '*.crate'
gh attestation verify my_crate-1.2.3.crate --repo TrogonStack/my_crate
gh attestation verify my_crate-1.2.3.crate --repo TrogonStack/cargo-registry
```

The first proves the crate repository's workflow built the archive. The second proves this registry checked and published it. Compare the SHA-256 in the release notes with the `cksum` in the crate's index file to confirm Cargo downloads the same bytes.
