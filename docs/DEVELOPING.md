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
