#!/usr/bin/env python3
"""Check that a .crate file may be published to this registry.

Usage: python3 -m cargo_registry.verify_crate DIR --repository OWNER/REPO --tag TAG
           --commit SHA [--publishers publishers.json]

DIR must hold exactly one .crate file. Checks, in order:
  - the crate name is listed in publishers.json for the given repository
  - the archive file name matches the name and version in its manifest
  - the version equals the tag minus a leading "v"
  - git.sha1 in .cargo_vcs_info.json equals --commit (the commit the tag
    points to, resolved by the caller)
  - the archive was not built from a dirty tree

Exits non-zero with a message on the first failure. Prints `name version`
on success. The archive is read in memory and never extracted.
"""

import argparse
import json
import pathlib
import sys
import tarfile
import tomllib

MAX_MEMBER_BYTES = 4 * 1024 * 1024


class VerifyError(Exception):
    pass


def read_member(tar: tarfile.TarFile, suffix: str) -> bytes:
    matches = [
        m for m in tar.getmembers() if m.isfile() and m.name.count("/") == 1 and m.name.endswith("/" + suffix)
    ]
    if len(matches) != 1:
        raise VerifyError(f"expected exactly one {suffix} in the archive, found {len(matches)}")
    if matches[0].size > MAX_MEMBER_BYTES:
        raise VerifyError(f"{suffix} is unreasonably large")
    return tar.extractfile(matches[0]).read()


def verify(crate_dir: pathlib.Path, repository: str, tag: str, commit: str, publishers: dict) -> tuple:
    crates = sorted(crate_dir.glob("*.crate"))
    if len(crates) != 1:
        raise VerifyError(f"expected exactly one .crate file, found {len(crates)}")
    crate = crates[0]

    try:
        with tarfile.open(crate, "r:gz") as tar:
            manifest = tomllib.loads(read_member(tar, "Cargo.toml").decode())
            vcs_raw = read_member(tar, ".cargo_vcs_info.json")
    except (tarfile.TarError, OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        raise VerifyError(f"cannot read {crate.name}: {e}") from e

    package = manifest.get("package", {})
    name, version = package.get("name"), package.get("version")
    if not isinstance(name, str) or not isinstance(version, str):
        raise VerifyError("manifest has no literal package name and version")

    if crate.name != f"{name}-{version}.crate":
        raise VerifyError(f"file is named {crate.name}, expected {name}-{version}.crate")

    allowed = publishers.get(name)
    if allowed is None:
        raise VerifyError(f"crate {name} is not listed in publishers.json")
    if allowed != repository:
        raise VerifyError(f"crate {name} may only be published from {allowed}, not {repository}")

    expected_version = tag[1:] if tag.startswith("v") else tag
    if version != expected_version:
        raise VerifyError(f"crate version {version} does not match tag {tag}")

    try:
        vcs = json.loads(vcs_raw)
    except json.JSONDecodeError as e:
        raise VerifyError(f".cargo_vcs_info.json is not valid JSON: {e}") from e
    sha1 = (vcs.get("git") or {}).get("sha1")
    if not sha1 or sha1.lower() != commit.lower():
        raise VerifyError(f"archive was built from commit {sha1}, but tag {tag} points to {commit}")
    if vcs.get("dirty") not in (None, False):
        raise VerifyError("archive was built from a dirty working tree")

    return name, version


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("crate_dir", type=pathlib.Path)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--publishers", type=pathlib.Path, default=pathlib.Path("publishers.json"))
    args = parser.parse_args()
    try:
        publishers = json.loads(args.publishers.read_text())
        name, version = verify(args.crate_dir, args.repository, args.tag, args.commit, publishers)
    except VerifyError as e:
        sys.exit(f"verify failed: {e}")
    print(f"{name} {version}")


if __name__ == "__main__":
    main()
