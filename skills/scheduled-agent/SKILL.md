---
name: scheduled-agent
description: >
  Use BEFORE writing any launchd plist or cron job, whenever the owner asks for something
  to run daily, weekly, every morning, on a schedule, or "automatically".
---

# Recurring work

## Traps first

1. **A bare `claude -p` can take over your live bot.** The Telegram plugin reads its state
   folder's `bot.pid` at startup and stops whoever holds the polling slot. The live session
   keeps running and goes deaf. Protect every unattended run, also one-off tests:
   - `--strict-mcp-config` loads no MCP servers. Simplest. It also removes connectors such
     as Gmail or Calendar.
   - Need those connectors? Set `TELEGRAM_STATE_DIR` to an empty folder, so the plugin
     exits before it touches anything.
   - Never set `SLACK_STATE_DIR` in a scheduled run. A second Slack listener takes a share
     of the live session's messages.
   After a test run, check that the live bot still answers.
2. **A hung run blocks every later run.** launchd will not start a job that is still
   running, and it says nothing. Use a watchdog (`scheduling/cron-wrapper.sh.template`).
3. **Redirect stdin** with `< /dev/null`.
4. **`launchctl unload` does not survive a reboot.** Also run `launchctl disable`. If
   `launchctl load` gives "Input/output error", run `xattr -c <plist>` and then
   `launchctl bootstrap gui/$(id -u) <plist>`.
5. **launchd cannot say "every second week".** Fire weekly and let the wrapper compare a
   date stamp file.

## Schedule an agent, not a script

If the job involves choosing what to look at, judging quality, using a source that needs a
browser, or getting better over time, schedule an agent session and give it scripts as
tools. A bare script runs green and quietly skips everything that needed judgement. A bare
script is right for plain hygiene (cleanup, backup) or one API call with no interpretation.

## The brief

The session has no memory of the chat that created it. Its prompt must say:

- which files to read first
- what the job is and what "done" looks like
- which tools it may use and what it must never do (send, post, pay, delete)
- to write back what it learned, and that reporting no learning beats inventing one
- to report every time, with the exact command. A silent job looks like a broken one.

## Before saying it works

- [ ] It cannot take over the live Telegram or Slack connection
- [ ] A watchdog exists
- [ ] It has been run once by hand, and the report arrived
- [ ] `launchctl list` shows it
- [ ] The live bot still answers

Setup steps: `scheduling/SETUP.md`.
