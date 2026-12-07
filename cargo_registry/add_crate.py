#!/usr/bin/env python3
"""Add a packaged .crate file to this sparse Cargo registry index.

Usage: python3 -m cargo_registry.add_crate path/to/name-version.crate [--index-root DIR]

The index root defaults to `index/`, the directory GitHub Pages serves the index from.

The script reads the normalized manifest inside the archive with
`cargo metadata`, builds the index line Cargo expects, and appends it to
the crate's index file. Published versions are never rewritten: a version
already listed with the same cksum is a no-op (exit 0), and one listed with a
different cksum is an error. Uploading the archive itself to the matching
GitHub Release (tag `{crate}@v{version}`) is a separate step.

When GITHUB_OUTPUT is set, the script writes `name`, `version`, `path`
(the index file, joined to the index root) and `changed` (true or false).
"""

import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tarfile
import tempfile

CRATES_IO_INDEX = "https://github.com/rust-lang/crates.io-index"
SELF_INDEX = "https://trogonstack.github.io/cargo-registry"


def normalize_registry(url: str) -> str:
    return url.removeprefix("sparse+").rstrip("/")


def index_path(name: str) -> pathlib.Path:
    lower = name.lower()
    if len(lower) == 1:
        return pathlib.Path("1", lower)
    if len(lower) == 2:
        return pathlib.Path("2", lower)
    if len(lower) == 3:
        return pathlib.Path("3", lower[0], lower)
    return pathlib.Path(lower[0:2], lower[2:4], lower)


def read_package(crate_file: pathlib.Path) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(crate_file, "r:gz") as tar:
            tar.extractall(tmp, filter="data")
        roots = [p for p in pathlib.Path(tmp).iterdir() if p.is_dir()]
        if len(roots) != 1:
            sys.exit(f"expected one top-level directory in {crate_file}")
        out = subprocess.run(
            [
                "cargo",
                "metadata",
                "--no-deps",
                "--format-version",
                "1",
                "--manifest-path",
                str(roots[0] / "Cargo.toml"),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
    packages = json.loads(out.stdout)["packages"]
    if len(packages) != 1:
        sys.exit(f"expected one package in {crate_file}")
    return packages[0]


def dep_registry(registry):
    # null means "this registry" in the index, so crates.io needs its URL
    # spelled out and a dependency on this registry must be null.
    if not registry:
        return CRATES_IO_INDEX
    if normalize_registry(registry) == SELF_INDEX:
        return None
    return registry


def index_dep(dep: dict) -> dict:
    if dep.get("path"):
        sys.exit(f"path dependency {dep['name']} cannot be published")
    entry = {
        "name": dep["rename"] or dep["name"],
        "req": dep["req"],
        "features": dep["features"],
        "optional": dep["optional"],
        "default_features": dep["uses_default_features"],
        "target": dep["target"],
        "kind": dep["kind"] or "normal",
        "registry": dep_registry(dep["registry"]),
    }
    if dep["rename"]:
        entry["package"] = dep["name"]
    return entry


def build_entry(pkg: dict, cksum: str) -> dict:
    features, features2 = {}, {}
    for feature, values in pkg["features"].items():
        uses_v2 = any(v.startswith("dep:") or "?/" in v for v in values)
        (features2 if uses_v2 else features)[feature] = values
    entry = {
        "name": pkg["name"],
        "vers": pkg["version"],
        "deps": [index_dep(d) for d in pkg["dependencies"]],
        "cksum": cksum,
        "features": features,
        "yanked": False,
        "links": pkg.get("links"),
    }
    if features2:
        entry["features2"] = features2
        entry["v"] = 2
    if pkg.get("rust_version"):
        entry["rust_version"] = pkg["rust_version"]
    return entry


def find_existing(target: pathlib.Path, version: str):
    if not target.exists():
        return None
    for line in target.read_text().splitlines():
        if line.strip():
            entry = json.loads(line)
            if entry["vers"] == version:
                return entry
    return None


def write_outputs(**values) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a") as f:
            for key, value in values.items():
                f.write(f"{key}={value}\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("crate_file", type=pathlib.Path)
    parser.add_argument("--index-root", type=pathlib.Path, default=pathlib.Path("index"))
    args = parser.parse_args()

    cksum = hashlib.sha256(args.crate_file.read_bytes()).hexdigest()
    pkg = read_package(args.crate_file)
    expected = f"{pkg['name']}-{pkg['version']}.crate"
    if args.crate_file.name != expected:
        sys.exit(f"file is named {args.crate_file.name}, expected {expected}")

    rel = index_path(pkg["name"])
    target = args.index_root / rel
    outputs = {"name": pkg["name"], "version": pkg["version"], "path": target.as_posix()}

    existing = find_existing(target, pkg["version"])
    if existing is not None:
        if existing["cksum"] != cksum:
            sys.exit(
                f"{pkg['name']} {pkg['version']} is already in the index with a "
                f"different cksum ({existing['cksum']} != {cksum}); refusing to rewrite"
            )
        write_outputs(changed="false", **outputs)
        print(f"{pkg['name']} {pkg['version']} is already in the index with the same cksum; nothing to do")
        return

    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a") as f:
        f.write(json.dumps(build_entry(pkg, cksum), separators=(",", ":")) + "\n")
    write_outputs(changed="true", **outputs)
    print(f"added {pkg['name']} {pkg['version']} to {target}")


if __name__ == "__main__":
    main()
