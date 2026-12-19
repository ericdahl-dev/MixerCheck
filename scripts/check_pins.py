#!/usr/bin/env python3
"""Checks that every ShowKit pin in the repo names the same exact version.

The pin lives in three kinds of place, and a ShowKit move changes all of them in one PR:
- project.yml: the ShowKit package's `exactVersion`
- project.yml: the `MCShowKitVersion` Info.plist key, which the app reads for its report
- every Packages/*/Package.swift that depends on ShowKit: `exact: "X.Y.Z"` (a range such as `from:` is an error)

Standard library only (no YAML parser on a bare runner). Prints each mismatch and exits 1, or prints the version.
Run: python3 scripts/check_pins.py [repo root]
"""
import glob, os, re, sys

SHOWKIT_PACKAGE = re.compile(r'\.package\(\s*url:\s*"https://github\.com/ericdahl-dev/ShowKit(?:\.git)?"\s*,\s*([^)]*)\)')
EXACT = re.compile(r'^exact:\s*"([^"]+)"\s*$')


def _value(line: str):
    """The value of a `key: value` YAML line, without quotes or a trailing comment."""
    value = line.split(":", 1)[1].split(" #", 1)[0].strip()
    return value.strip('"').strip("'") or None


def project_pins(text: str):
    """(exactVersion of the ShowKit package, MCShowKitVersion) from project.yml; None for one that is missing."""
    exact = info = None
    lines = text.splitlines()
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        if stripped == "ShowKit:":
            indent = len(line) - len(line.lstrip())
            for inner in lines[i + 1:]:
                if inner.strip() and not inner.strip().startswith("#"):
                    if len(inner) - len(inner.lstrip()) <= indent:
                        break
                    if inner.strip().startswith("exactVersion:"):
                        exact = _value(inner)
        elif stripped.startswith("MCShowKitVersion:"):
            info = _value(stripped)
    return exact, info


def package_pins(text: str):
    """Each ShowKit dependency's exact version in a Package.swift, or None for one that isn't exact."""
    pins = []
    for match in SHOWKIT_PACKAGE.finditer(text):
        exact = EXACT.match(match.group(1).strip())
        pins.append(exact.group(1) if exact else None)
    return pins


def check(root: str):
    """Every problem found, as a sentence. An empty list means every pin agrees."""
    errors = []
    with open(os.path.join(root, "project.yml"), encoding="utf-8") as f:
        exact, info = project_pins(f.read())
    if exact is None:
        errors.append("project.yml: the ShowKit package has no exactVersion")
    if info is None:
        errors.append("project.yml: no MCShowKitVersion Info.plist key")
    if exact and info and info != exact:
        errors.append(f"project.yml: MCShowKitVersion is {info}, but ShowKit's exactVersion is {exact}")
    for path in sorted(glob.glob(os.path.join(root, "Packages", "*", "Package.swift"))):
        name = os.path.relpath(path, root)
        with open(path, encoding="utf-8") as f:
            for pin in package_pins(f.read()):
                if pin is None:
                    errors.append(f"{name}: ShowKit isn't pinned with exact:")
                elif exact and pin != exact:
                    errors.append(f"{name}: ShowKit is pinned to {pin}, but project.yml's exactVersion is {exact}")
    return errors


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    errors = check(root)
    for error in errors:
        print(f"::error::{error}")
    if errors:
        sys.exit(1)
    with open(os.path.join(root, "project.yml"), encoding="utf-8") as f:
        print(f"ShowKit pins agree: {project_pins(f.read())[0]}")


if __name__ == "__main__":
    main()
