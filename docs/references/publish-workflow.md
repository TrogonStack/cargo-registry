# Publish workflow

`.github/workflows/publish.yml`, started with `workflow_dispatch`.

## Inputs

| Input        | Example                | Meaning                                  |
| ------------ | ---------------------- | ---------------------------------------- |
| `repository` | `TrogonStack/my_crate` | Repository whose release holds the crate |
| `tag`        | `v1.2.3`               | Release tag in that repository           |

## Checks

The workflow refuses to continue unless:

- the source release has exactly one `.crate` file
- the `.crate` has a provenance attestation from `repository`, made on a GitHub-hosted runner at the commit `tag` points to
- the crate name is listed in `publishers.json` and maps to `repository`
- the crate version equals `tag` without a leading `v`
- `git.sha1` in `.cargo_vcs_info.json` equals the commit `tag` points to
- the archive was not built from a dirty tree
- the file name matches the name and version in the manifest

## Outcomes

| Situation                                        | Result                                   |
| ------------------------------------------------ | ---------------------------------------- |
| New version                                      | Released, attested here, and indexed     |
| Version already indexed with the same checksum   | Nothing changes, success                 |
| Version indexed or released with another archive | Fails, nothing changes                   |
| Missing or mismatched attestation                | Fails, nothing changes                   |
