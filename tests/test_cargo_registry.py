import io
import json
import os
import pathlib
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cargo_registry import add_crate, verify_crate  # noqa: E402

SHA = "a" * 40
MANIFEST = """[package]
name = "demo"
version = "0.1.0"
edition = "2021"

[dependencies]
serde = { version = "1", optional = true }
"""


def make_crate(directory, vcs=None, name="demo", version="0.1.0", manifest=MANIFEST, filename=None):
    vcs = {"git": {"sha1": SHA}, "path_in_vcs": ""} if vcs is None else vcs
    path = pathlib.Path(directory) / (filename or f"{name}-{version}.crate")
    root = f"{name}-{version}"
    files = {"Cargo.toml": manifest.encode(), "src/lib.rs": b""}
    if vcs is not False:
        files[".cargo_vcs_info.json"] = json.dumps(vcs).encode()
    with tarfile.open(path, "w:gz") as tar:
        for rel, data in files.items():
            info = tarfile.TarInfo(f"{root}/{rel}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return path


class VerifyTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self._tmp.name)
        self.publishers = {"demo": "Org/demo.rs"}

    def tearDown(self):
        self._tmp.cleanup()

    def run_verify(self, tag="demo@v0.1.0", repo="Org/demo.rs", commit=SHA):
        return verify_crate.verify(self.dir, repo, tag, commit, self.publishers)

    def test_ok(self):
        make_crate(self.dir)
        self.assertEqual(self.run_verify(), ("demo", "0.1.0"))

    def test_tag_without_crate_name(self):
        make_crate(self.dir)
        with self.assertRaisesRegex(verify_crate.VerifyError, "expected demo@v0.1.0"):
            self.run_verify(tag="v0.1.0")

    def test_tag_without_v(self):
        make_crate(self.dir)
        with self.assertRaisesRegex(verify_crate.VerifyError, "expected demo@v0.1.0"):
            self.run_verify(tag="demo@0.1.0")

    def test_tag_with_other_crate_name(self):
        make_crate(self.dir)
        with self.assertRaisesRegex(verify_crate.VerifyError, "expected demo@v0.1.0"):
            self.run_verify(tag="other@v0.1.0")

    def test_no_crate(self):
        with self.assertRaisesRegex(verify_crate.VerifyError, "exactly one .crate"):
            self.run_verify()

    def test_two_crates(self):
        make_crate(self.dir)
        make_crate(self.dir, version="0.2.0")
        with self.assertRaisesRegex(verify_crate.VerifyError, "exactly one .crate"):
            self.run_verify()

    def test_unlisted_name(self):
        make_crate(self.dir)
        self.publishers = {}
        with self.assertRaisesRegex(verify_crate.VerifyError, "not listed"):
            self.run_verify()

    def test_wrong_repository(self):
        make_crate(self.dir)
        with self.assertRaisesRegex(verify_crate.VerifyError, "may only be published from"):
            self.run_verify(repo="Org/other.rs")

    def test_version_mismatch(self):
        make_crate(self.dir)
        with self.assertRaisesRegex(verify_crate.VerifyError, "expected demo@v0.1.0"):
            self.run_verify(tag="demo@v0.2.0")

    def test_commit_mismatch(self):
        make_crate(self.dir)
        with self.assertRaisesRegex(verify_crate.VerifyError, "points to"):
            self.run_verify(commit="b" * 40)

    def test_missing_vcs_info(self):
        make_crate(self.dir, vcs=False)
        with self.assertRaisesRegex(verify_crate.VerifyError, "cargo_vcs_info"):
            self.run_verify()

    def test_dirty(self):
        make_crate(self.dir, vcs={"git": {"sha1": SHA}, "dirty": True})
        with self.assertRaisesRegex(verify_crate.VerifyError, "dirty"):
            self.run_verify()

    def test_dirty_false_is_fine(self):
        make_crate(self.dir, vcs={"git": {"sha1": SHA}, "dirty": False})
        self.assertEqual(self.run_verify(), ("demo", "0.1.0"))

    def test_filename_mismatch(self):
        make_crate(self.dir, filename="other-0.1.0.crate")
        with self.assertRaisesRegex(verify_crate.VerifyError, "expected demo-0.1.0.crate"):
            self.run_verify()


class AddCrateTest(unittest.TestCase):
    """Runs the real script, which calls `cargo metadata` on the archive."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self._tmp.name)
        self.index = self.dir / "index"
        self.index.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def add(self, crate):
        env = {k: v for k, v in os.environ.items() if k != "GITHUB_OUTPUT"}
        return subprocess.run(
            [sys.executable, "-m", "cargo_registry.add_crate", str(crate), "--index-root", str(self.index)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            env=env,
        )

    def lines(self):
        return (self.index / "de" / "mo" / "demo").read_text().splitlines()

    def test_add_then_noop_then_conflict(self):
        crate = make_crate(self.dir)
        first = self.add(crate)
        self.assertEqual(first.returncode, 0, first.stderr)
        before = self.lines()
        self.assertEqual(len(before), 1)
        entry = json.loads(before[0])
        self.assertEqual(entry["name"], "demo")
        self.assertEqual(entry["vers"], "0.1.0")
        self.assertEqual(entry["features"], {})
        self.assertEqual(entry["features2"], {"serde": ["dep:serde"]})
        self.assertEqual(entry["v"], 2)
        dep = entry["deps"][0]
        self.assertEqual(dep["registry"], add_crate.CRATES_IO_INDEX)
        self.assertTrue(dep["optional"])

        again = self.add(crate)
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertIn("nothing to do", again.stdout)
        self.assertEqual(self.lines(), before)

        crate.unlink()
        changed = make_crate(self.dir, manifest=MANIFEST + "\n[features]\nextra = []\n")
        conflict = self.add(changed)
        self.assertNotEqual(conflict.returncode, 0)
        self.assertIn("different cksum", conflict.stderr)
        self.assertEqual(self.lines(), before)

    def test_own_registry_dep_is_null(self):
        self.assertIsNone(add_crate.dep_registry("sparse+https://trogonstack.github.io/cargo-registry/"))
        self.assertEqual(add_crate.dep_registry(None), add_crate.CRATES_IO_INDEX)
        self.assertEqual(add_crate.dep_registry("https://example.com/idx"), "https://example.com/idx")


if __name__ == "__main__":
    unittest.main()
