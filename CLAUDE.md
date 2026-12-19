# MixerCheck: notes for agents

MixerCheck is a small iPhone, iPad and Mac app, distributed only through TestFlight, that runs diagnostics on a mixer
and reports whether ShowRecorder and SoundcheckPlayer features would work on it. The plan is ShowKit#71. Every check
is a tested function in ShowKit; this app is a thin shell, pinned to an exact ShowKit version.

## Rules

- Use American spelling everywhere: code comments, docs, commit messages, PRs and issues.
- Commits carry AI credit: an `Assisted-by: Claude Code:<model>` or `Co-Authored-By: Claude …` trailer.
- TestFlight only. The app is never submitted to the App Store, and nothing here submits a build for App Review or
  adds external testers or groups.
- Never push a tag. A `v*` tag uploads a TestFlight build, and needs Eric's OK through the showrecorder-ob2 session.
- Never print or commit a secret. This repo is public, and so are its Actions logs. Secrets are used by name only.
- The ShowKit pin (`project.yml` `exactVersion`, `MCShowKitVersion`, any `Package.swift` `exact:`) moves in one PR,
  all together; CI checks they match. Shared code changes go to ShowKit first, as a ShowKit PR and release.
- Read-only by default: any write to a mixer is opt-in, shown first, and restored.
- TDD wherever there is logic: write the failing test first.
- Small stacked PRs as one GitHub stack (`gh stack`). Run the Reality Checker before every merge (after a fix, only on
  what changed). Land a stack with `gh stack merge --yes --squash`, a single PR with `gh pr merge --auto --squash`.
- CI uses GitHub's standard runners only (`xcode-27`, `ubuntu-latest`), which are free on a public repo. Never use
  larger runners.
- Eric tests on real devices. Say plainly when something was checked only by CI, in the Simulator or by tests.
