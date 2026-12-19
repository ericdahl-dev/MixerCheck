#!/usr/bin/env python3
"""Tests for testflight_notes.py against a fake App Store Connect API. No network, no keys.

The rule under test: MixerCheck is TestFlight only. Whatever the tag says, the script never submits a build for
(Beta) App Review and never touches an external group. A tag marked [internal] goes to the internal groups; any other
tag gets its What to Test text and no group at all, so Eric picks the testers by hand.
Run: python3 scripts/test_testflight_notes.py"""
import os, sys, tempfile, unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import testflight_notes as notes


class FakeAPI:
    """App Store Connect in memory: one app, its beta groups, one build, and every call made."""

    def __init__(self, groups=None, state="VALID", localizations=None):
        self.calls = []
        self.groups = groups if groups is not None else [
            {"id": "team", "attributes": {"name": "Team", "isInternalGroup": True}},
            {"id": "ext", "attributes": {"name": "External", "isInternalGroup": False}},
        ]
        self.state = state
        self.localizations = localizations or []
        self.build_groups = {}
        self.whats_new = None

    def call(self, method, path, body=None, query=None):
        self.calls.append((method, path))
        if method == "GET" and path == "/apps":
            return {"data": [{"id": "app"}]}
        if method == "GET" and path == "/apps/app/betaGroups":
            return {"data": self.groups}
        if method == "GET" and path == "/builds":
            return {"data": [{"id": "b1", "attributes": {"processingState": self.state}}]}
        if method == "GET" and path == "/builds/b1/betaBuildLocalizations":
            return {"data": self.localizations}
        if method in ("POST", "PATCH") and "betaBuildLocalizations" in path:
            self.whats_new = body["data"]["attributes"]["whatsNew"]
            return {}
        if method == "POST" and path.startswith("/betaGroups/") and path.endswith("/relationships/builds"):
            group = path.split("/")[2]
            for item in body["data"]:
                self.build_groups.setdefault(item["id"], set()).add(group)
            return {}
        raise AssertionError(f"unexpected call {method} {path}")


def forbidden(api):
    """Calls the script must never make: a review submission, or anything aimed at an external group."""
    external = {g["id"] for g in api.groups if not g["attributes"].get("isInternalGroup")}
    return [c for c in api.calls
            if "betaAppReviewSubmissions" in c[1] or "appStoreVersionSubmissions" in c[1]
            or "reviewSubmissions" in c[1] or "betaTesters" in c[1]
            or any(c[1].startswith(f"/betaGroups/{g}") for g in external)]


class InternalTagTests(unittest.TestCase):
    def test_marker_in_the_tag_message(self):
        self.assertTrue(notes.internal_tag("v0.1.0 [internal]: the first build"))
        self.assertTrue(notes.internal_tag("[Internal] first build"))
        self.assertFalse(notes.internal_tag("v0.1.0: the first build"))
        self.assertFalse(notes.internal_tag(""))
        self.assertFalse(notes.internal_tag(None))


class DistributeTests(unittest.TestCase):
    def test_internal_tag_goes_to_the_internal_groups_only(self):
        api = FakeAPI()
        notes.distribute(api, "app", "b1", internal=True)
        self.assertEqual(api.build_groups, {"b1": {"team"}})
        self.assertEqual(forbidden(api), [])

    def test_unmarked_tag_goes_to_no_group(self):
        api = FakeAPI()
        notes.distribute(api, "app", "b1", internal=False)
        self.assertEqual(api.build_groups, {})
        self.assertEqual([c for c in api.calls if c[0] != "GET"], [])
        self.assertEqual(forbidden(api), [])

    def test_a_group_that_gets_every_build_is_left_alone(self):
        api = FakeAPI(groups=[
            {"id": "all", "attributes": {"name": "Everyone", "isInternalGroup": True, "hasAccessToAllBuilds": True}},
            {"id": "team", "attributes": {"name": "Team", "isInternalGroup": True}},
        ])
        notes.distribute(api, "app", "b1", internal=True)
        self.assertEqual(api.build_groups, {"b1": {"team"}})

    def test_a_group_without_the_internal_flag_is_treated_as_external(self):
        api = FakeAPI(groups=[{"id": "odd", "attributes": {"name": "Odd"}}])
        notes.distribute(api, "app", "b1", internal=True)
        self.assertEqual(api.build_groups, {})

    def test_the_script_has_no_review_submission_in_it(self):
        source = open(notes.__file__, encoding="utf-8").read()
        for endpoint in ("/betaAppReviewSubmissions", "/appStoreVersionSubmissions", "/reviewSubmissions", "/betaTesters"):
            self.assertNotIn(endpoint, source)


class RunTests(unittest.TestCase):
    """The whole script, both kinds of tag: What to Test is set, and nothing forbidden happens."""

    def setUp(self):
        self.env = dict(os.environ)
        os.environ.update({"BUNDLE_ID": "dev.ericdahl.MixerCheck", "MARKETING_VERSION": "0.1.0",
                           "BUILD_NUMBER": "7.1", "TAG": "v0.1.0", "PLATFORM": "IOS"})

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.env)

    def test_internal_tag(self):
        os.environ["TAG_MESSAGE"] = "v0.1.0 [internal]"
        api = FakeAPI()
        notes.run(api, notes_text="Try a Run.")
        self.assertEqual(api.whats_new, "Try a Run.")
        self.assertEqual(api.build_groups, {"b1": {"team"}})
        self.assertEqual(forbidden(api), [])

    def test_unmarked_tag(self):
        os.environ["TAG_MESSAGE"] = "v0.1.0"
        api = FakeAPI(localizations=[{"id": "loc", "attributes": {"locale": "en-US"}}])
        notes.run(api, notes_text="Try a Run.")
        self.assertEqual(api.whats_new, "Try a Run.")
        self.assertEqual(api.build_groups, {})
        self.assertEqual(forbidden(api), [])


class NotesTests(unittest.TestCase):
    def test_release_notes_file_wins_and_is_cut_to_apples_limit(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "docs", "release-notes"))
            with open(os.path.join(root, "docs", "release-notes", "v0.1.0.md"), "w") as f:
                f.write("x" * 5000)
            self.assertEqual(notes.notes("v0.1.0", root=root), "x" * notes.LIMIT)

    def test_fallback_names_mixercheck(self):
        self.assertIn("MixerCheck", notes.FALLBACK)
        self.assertNotIn("ShowRecorder build", notes.FALLBACK)


if __name__ == "__main__":
    unittest.main(verbosity=1)
