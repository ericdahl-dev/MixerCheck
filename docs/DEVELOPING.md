# Developing MixerCheck

## The project

- `project.yml` is the source of truth. Run `xcodegen generate` after changing it; the `.xcodeproj`, `App/Info.plist`
  and `App/MixerCheck.entitlements` are generated and not committed.
- One app target, `MixerCheck`, for iOS and macOS 26 (iPhone, iPad and Mac), Swift 6, bundle ID
  `dev.ericdahl.MixerCheck`.
- ShowKit is pinned to an exact version in three places that must agree: `exactVersion` in `project.yml`, the
  `MCShowKitVersion` Info.plist key (also in `project.yml`, read by the app for its report) and any `exact:` ShowKit pin
  in a `Package.swift`. To move to a new ShowKit, change all of them in one PR.

## Building from Linux

Apple builds run on GitHub's macOS runners. Push a branch, open a pull request and read the CI result.

## Checks before a pull request

- `python3 scripts/test_check_pins.py`, `python3 scripts/test_ci_profile.py` and `python3 scripts/test_testflight_notes.py`
  (standard library only, run on Linux too).
- `python3 scripts/check_pins.py`: the ShowKit pins agree.
- On a Mac: `scripts/preflight.sh` and `PLATFORM=macos scripts/preflight.sh` build an unsigned Release app and check
  what App Store Connect would reject. CI runs both.

## Releasing to TestFlight

MixerCheck is TestFlight only: it is never submitted to the App Store, and nothing in this repo submits a build for App
Review or Beta App Review, or adds external testers or groups. **Never push a tag without Eric's OK** (asked through
the showrecorder-ob2 session): a tag uploads a build.

The App Store Connect app record is `MixerCheck`, bundle ID `dev.ericdahl.MixerCheck`, Apple ID `0000000000`
(a placeholder until the record exists), team `5HR8E5CWR7`, with the iOS and macOS platforms.

Tag a version on `main` with an annotated tag. `[internal]` in its message sends the build to the internal TestFlight
group(s):

```sh
git tag -a v0.1.0 -m "v0.1.0 [internal]: the first build" && git push origin v0.1.0
```

The **Release** workflow (`.github/workflows/release.yml`) runs two jobs side by side, iOS and macOS (`fail-fast: false`,
so a failure in one never stops the other), on `xcode-27` runners. Each:

1. refuses a tag that isn't on `main`;
2. takes the marketing version from the tag (`v0.1.0` becomes `0.1.0`) and the build number from the run number and
   attempt (`57.1`), so re-running a tag uploads a new, higher build;
3. generates the project with `xcodegen`;
4. imports the Apple Distribution certificate (and on the Mac job the Mac Installer Distribution certificate) into a
   temporary keychain;
5. fetches or makes the App Store profile `MixerCheck CI App Store` or `MixerCheck CI Mac App Store` with
   `scripts/ci_profile.py` (a copy of ShowRecorder's);
6. archives, runs `scripts/preflight.sh` on the archive, exports it and uploads it to App Store Connect;
7. runs `scripts/testflight_notes.py`, which waits for Apple to process the build (up to 40 minutes) and sets its
   **What to Test** from `docs/release-notes/<tag>.md`, else the commit titles since the previous tag, else a fixed
   line. With `[internal]` in the tag's message it adds the build to every internal group that doesn't already get
   every build. Without it (or for a lightweight tag, or when the message can't be read) it adds the build to no
   group: add it by hand in App Store Connect. It never touches an external group and never submits for review. A
   failure here is a warning only; the upload has already happened;
8. always deletes the key, the keychain and the profiles.

The Mac job fails at its first step when the Mac Installer certificate secret is missing; the iOS job still uploads.

Repository secrets (names only; the values are the same as ShowRecorder's and SoundcheckPlayer's, in Infisical
project `showrecorder`, `prod`): `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8`, `DEVELOPMENT_TEAM`,
`DIST_CERT_P12_BASE64`, `DIST_CERT_PASSWORD`, `MAC_INSTALLER_CERT_P12_BASE64`, `MAC_INSTALLER_CERT_PASSWORD`. The
key must be an **Admin** App Store Connect key, because `ci_profile.py` creates profiles. Never print one.

Before the first tag, in App Store Connect and the developer account:

- register the bundle ID `dev.ericdahl.MixerCheck` (it is used for both iOS and macOS);
- create the app record `MixerCheck` with that bundle ID, add the macOS platform, and put its Apple ID above;
- create an internal TestFlight group with Eric's testers;
- add the eight secrets to this repo.

If an upload fails, open the run's **Archive**, **Check the archive** or **Upload to TestFlight** step; the logs are
also attached as the `release-logs-<platform>` artifact. ShowRecorder's `docs/DEVELOPING.md`, "Releasing to
TestFlight", has a table of common failures and fixes; the same causes apply here.
