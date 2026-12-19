#!/usr/bin/env python3
"""Tests for check_pins.py: the ShowKit pin in project.yml, MCShowKitVersion and every Package.swift must agree.
Run: python3 scripts/test_check_pins.py"""
import os, sys, tempfile, unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_pins

PROJECT = """\
name: MixerCheck
packages:
  # A comment that mentions ShowKit: and exactVersion: 9.9.9 must not count.
  ShowKit:
    url: https://github.com/ericdahl-dev/ShowKit
    exactVersion: {exact}
targets:
  MixerCheck:
    info:
      properties:
        CFBundleDisplayName: MixerCheck
        MCShowKitVersion: {info}
"""

PACKAGE = """\
// swift-tools-version: 6.2
import PackageDescription
let package = Package(
    name: "MixerCheckKit",
    dependencies: [
        .package(url: "https://github.com/ericdahl-dev/ShowKit", {pin}),
    ],
    targets: []
)
"""


class Repo:
    """A throwaway repo folder with a project.yml and any Package.swift files."""

    def __init__(self, project, packages=None):
        self.dir = tempfile.TemporaryDirectory()
        self.root = self.dir.name
        with open(os.path.join(self.root, "project.yml"), "w") as f:
            f.write(project)
        for name, text in (packages or {}).items():
            folder = os.path.join(self.root, "Packages", name)
            os.makedirs(folder)
            with open(os.path.join(folder, "Package.swift"), "w") as f:
                f.write(text)

    def __enter__(self):
        return self.root

    def __exit__(self, *_):
        self.dir.cleanup()


class ProjectPinTests(unittest.TestCase):
    def test_reads_exact_version_and_info_key(self):
        text = PROJECT.format(exact="0.7.3", info="0.7.3")
        self.assertEqual(check_pins.project_pins(text), ("0.7.3", "0.7.3"))

    def test_quoted_values_are_read_without_quotes(self):
        text = PROJECT.format(exact='"0.7.3"', info='"0.7.3"')
        self.assertEqual(check_pins.project_pins(text), ("0.7.3", "0.7.3"))

    def test_missing_values_are_none(self):
        text = "packages:\n  ShowKit:\n    url: https://github.com/ericdahl-dev/ShowKit\n    from: 0.7.0\n"
        self.assertEqual(check_pins.project_pins(text), (None, None))


class PackagePinTests(unittest.TestCase):
    def test_exact_pin(self):
        self.assertEqual(check_pins.package_pins(PACKAGE.format(pin='exact: "0.7.3"')), ["0.7.3"])

    def test_git_suffix_and_spacing(self):
        text = '.package(url: "https://github.com/ericdahl-dev/ShowKit.git",exact:"0.8.0")'
        self.assertEqual(check_pins.package_pins(text), ["0.8.0"])

    def test_a_range_is_not_an_exact_pin(self):
        self.assertEqual(check_pins.package_pins(PACKAGE.format(pin='from: "0.7.3"')), [None])

    def test_no_showkit_dependency(self):
        self.assertEqual(check_pins.package_pins("let package = Package(name: \"X\")"), [])


class CheckTests(unittest.TestCase):
    def test_all_agree(self):
        with Repo(PROJECT.format(exact="0.7.3", info="0.7.3"),
                  {"MixerCheckKit": PACKAGE.format(pin='exact: "0.7.3"')}) as root:
            self.assertEqual(check_pins.check(root), [])

    def test_project_alone_agrees(self):
        with Repo(PROJECT.format(exact="0.7.3", info="0.7.3")) as root:
            self.assertEqual(check_pins.check(root), [])

    def test_info_key_differs(self):
        with Repo(PROJECT.format(exact="0.8.0", info="0.7.3")) as root:
            errors = check_pins.check(root)
            self.assertEqual(len(errors), 1)
            self.assertIn("MCShowKitVersion", errors[0])

    def test_package_differs(self):
        with Repo(PROJECT.format(exact="0.8.0", info="0.8.0"),
                  {"MixerCheckKit": PACKAGE.format(pin='exact: "0.7.3"')}) as root:
            errors = check_pins.check(root)
            self.assertEqual(len(errors), 1)
            self.assertIn("Packages/MixerCheckKit/Package.swift", errors[0])

    def test_package_not_exact(self):
        with Repo(PROJECT.format(exact="0.7.3", info="0.7.3"),
                  {"MixerCheckKit": PACKAGE.format(pin='from: "0.7.3"')}) as root:
            errors = check_pins.check(root)
            self.assertEqual(len(errors), 1)
            self.assertIn("exact", errors[0])

    def test_missing_exact_version(self):
        text = "packages:\n  ShowKit:\n    url: https://github.com/ericdahl-dev/ShowKit\n    from: 0.7.0\n"
        with Repo(text) as root:
            errors = check_pins.check(root)
            self.assertTrue(any("exactVersion" in e for e in errors))
            self.assertTrue(any("MCShowKitVersion" in e for e in errors))

    def test_the_real_repo_agrees(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.assertEqual(check_pins.check(root), [])


if __name__ == "__main__":
    unittest.main(verbosity=1)
