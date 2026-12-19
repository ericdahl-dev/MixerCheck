#!/usr/bin/env python3
"""After the upload: set the build's "What to Test" and, for an internal-only tag, add the build to the internal
TestFlight group(s), through the App Store Connect API (same key as the upload, nothing else).

Adapted from ShowRecorder's scripts/testflight_notes.py, with one hard difference: MixerCheck is TestFlight only. This
script never submits a build for Beta App Review or App Review, and never adds external testers or groups, whatever the
tag says.
- A tag whose annotated message contains "[internal]" (TAG_MESSAGE): the build goes to every internal group that
  doesn't already get every build.
- Any other tag: What to Test only, and no group. Eric adds the build to a group by hand in App Store Connect.

Never fails the release: the upload already happened, so any problem is printed as a warning and the exit code stays 0.
Prints no secret.

Environment: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH, BUNDLE_ID, MARKETING_VERSION, BUILD_NUMBER, TAG (e.g. v0.1.0),
TAG_MESSAGE, and PLATFORM (IOS, the default, or MAC_OS: the iPhone and Mac builds of a tag share a version and number).
Notes text: docs/release-notes/<TAG>.md when it exists, else the titles of the commits on main since the previous tag,
else a fixed line.
"""
import os, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

LIMIT = 4000  # Apple's limit for "What to Test"
INTERNAL_MARK = "[internal]"
FALLBACK = "A new MixerCheck build. Please connect your mixer, press Run and send the results."


def git(*args: str) -> str:
    return subprocess.run(("git",) + args, capture_output=True, text=True).stdout.strip()


def notes(tag: str, root: str = ".") -> str:
    path = os.path.join(root, "docs", "release-notes", f"{tag}.md")
    if os.path.exists(path):
        text = open(path, encoding="utf-8").read().strip()
    else:
        previous = git("describe", "--tags", "--abbrev=0", "--match", "v[0-9]*", f"{tag}^")
        titles = git("log", "--first-parent", "--format=%s", f"{previous}..{tag}" if previous else tag).splitlines()
        titles = [t for t in titles if t.strip()]
        text = ("What changed:\n" + "\n".join(f"- {t}" for t in titles)) if previous and titles else FALLBACK
    return text[:LIMIT]


def internal_tag(message) -> bool:
    """Whether the tag is for internal testers: its message contains [internal], in any case."""
    return INTERNAL_MARK in (message or "").lower()


def distribute(api, app_id: str, build_id: str, internal: bool):
    """Internal-only tag: the internal group(s). Otherwise no group. Never an external group, never a review."""
    if not internal:
        print("Not marked [internal]: added to no group. Add it to a TestFlight group by hand in App Store Connect.")
        return
    groups = api.call("GET", f"/apps/{app_id}/betaGroups", query={"limit": 50})["data"]
    # Only groups Apple marks internal. A group that already gets every build gets this one too; Apple refuses adding it.
    for group in (g for g in groups if g["attributes"].get("isInternalGroup") is True
                  and not g["attributes"].get("hasAccessToAllBuilds")):
        api.call("POST", f"/betaGroups/{group['id']}/relationships/builds", body={"data": [{"type": "builds", "id": build_id}]})
        print(f"Added to the internal group {group['attributes']['name']}.")


def find_build(api, app_id: str, version: str, number: str, wait: float = 30):
    """The processed build, waiting up to 40 minutes for Apple to finish."""
    for _ in range(80):
        found = api.call("GET", "/builds", query={
            "filter[app]": app_id, "filter[version]": number, "filter[preReleaseVersion.version]": version,
            "filter[preReleaseVersion.platform]": os.environ.get("PLATFORM", "IOS"), "limit": 5})["data"]
        if found and found[0]["attributes"]["processingState"] == "VALID":
            return found[0]
        if found and found[0]["attributes"]["processingState"] in ("FAILED", "INVALID"):
            raise RuntimeError("Apple says the build is " + found[0]["attributes"]["processingState"])
        time.sleep(wait)
    raise RuntimeError("the build was not processed within 40 minutes")


def run(api, notes_text: str):
    app_id = api.call("GET", "/apps", query={"filter[bundleId]": os.environ["BUNDLE_ID"]})["data"][0]["id"]
    build = find_build(api, app_id, os.environ["MARKETING_VERSION"], os.environ["BUILD_NUMBER"])
    build_id = build["id"]
    print(f"Build {os.environ['MARKETING_VERSION']} ({os.environ['BUILD_NUMBER']}) is processed.")

    existing = api.call("GET", f"/builds/{build_id}/betaBuildLocalizations")["data"]
    en = next((l for l in existing if l["attributes"]["locale"] == "en-US"), None)
    if en:
        api.call("PATCH", f"/betaBuildLocalizations/{en['id']}", body={"data": {
            "type": "betaBuildLocalizations", "id": en["id"], "attributes": {"whatsNew": notes_text}}})
    else:
        api.call("POST", "/betaBuildLocalizations", body={"data": {
            "type": "betaBuildLocalizations", "attributes": {"locale": "en-US", "whatsNew": notes_text},
            "relationships": {"build": {"data": {"type": "builds", "id": build_id}}}}})
    print("What to Test is set.")

    distribute(api, app_id, build_id, internal_tag(os.environ.get("TAG_MESSAGE", "")))


def main():
    import ci_profile as asc  # same API helpers as the profile script
    run(asc, notes(os.environ["TAG"]))


if __name__ == "__main__":
    try:
        main()
    except (SystemExit, Exception) as error:  # asc.call exits on an HTTP error
        print(f"::warning::TestFlight notes and distribution were not finished: {error}")
