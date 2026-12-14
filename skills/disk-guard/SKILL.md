---
name: disk-guard
description: >
  Use when the Mac is low on disk space, when commands fail with "no space left on device",
  or when setting up an always-on Mac that runs browser automation or app builds.
---

# Disk guard

## Traps first

- **A full disk stops the agent from running any command.** The guard runs from launchd so
  it works anyway. To trigger it, create `~/.disk-guard-now` with a file-write tool.
- **At 0 bytes even that fails.** From Terminal run `rm -f ~/.disk-guard-ballast`.
  Deleting needs no free space.
- **A guard cannot fix a disk that is simply too full.** Act on the early warning and
  remove something big (old iOS runtimes, videos, emulator images).
- **Browser automation leaks profiles**, about 200MB per run. A batch of posts can fill a
  disk in an hour.

## What it deletes

browser-use temp profiles no running Chrome uses, Chrome code-signing clones older than an
hour, Chrome crash blobs (Chrome closed), unused npx downloads, Xcode simulator caches,
Gradle transforms (all Gradle caches only when critical), and its own ballast file. It
never touches documents, projects, model caches such as `~/.cache`, or chat history.

## Install

1. Read the script. Then see what it would do: `DRY_RUN=1 bash skills/disk-guard/disk-guard.sh`
2. Get the owner's yes. This job deletes files unattended.
3. Fill in `com.USER.disk-guard.plist.template`, copy it to `~/Library/LaunchAgents/`, then
   `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.<user>.disk-guard.plist`
4. Check `~/Library/Logs/disk-guard.log`.
