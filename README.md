# MixerCheck

A small iPhone, iPad and Mac app, distributed only through TestFlight, that checks whether ShowRecorder and
SoundcheckPlayer features work on a mixer. Someone who owns a mixer connects it, presses Run, and sends the results
to Eric. The plan and the decisions are in [ShowKit#71](https://github.com/ericdahl-dev/ShowKit/issues/71).

Every check is a tested function in [ShowKit](https://github.com/ericdahl-dev/ShowKit), so it tests the same code the
apps ship. This app is a thin shell around them, pinned to an exact ShowKit version.

## Status

The scaffold: the Run screen shows the device's facts and a Run button that isn't wired up yet. The checks arrive
with ShowKit 0.8.0.

## Building

The Xcode project is generated from `project.yml` with [XcodeGen](https://github.com/yonaskolb/XcodeGen) and isn't
committed:

```sh
brew install xcodegen
xcodegen generate
open MixerCheck.xcodeproj
```

See [docs/DEVELOPING.md](docs/DEVELOPING.md) for more.

The app icon is a generated placeholder (meter bars and a check mark), to be replaced by a designed one.
