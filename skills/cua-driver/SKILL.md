---
name: cua-driver
description: Use to drive a native Mac app (Xcode, Messages, Notes, System Settings, any app with an accessibility tree) in the background, without moving the owner's cursor or stealing focus. Cua Driver (trycua/cua). Not for websites: use the browse skill.
---

# cua-driver: background control of Mac apps

Open source: github.com/trycua/cua (libs/cua-driver). It won the native-app part of Matt Van Horn's public test of 16 agent tools (Nov 2026): background mode, no focus steal, about 27 MB of RAM.

## Set up (once per Mac, needs the owner)
1. Read the installer first: `curl -fsSL https://cua.ai/driver/_install-rust.sh`. Run it with `--no-connect --no-test --no-modify-path`. `--no-connect` stops it editing the configs of Claude Code, Codex and Cursor. It puts `CuaDriver.app` in `/Applications` and a `cua-driver` binary in `~/.local/bin`.
2. `cua-driver telemetry disable` (it sends content-free product telemetry by default).
3. Permissions: `cua-driver permissions grant` opens a guide. The owner must turn on Accessibility (needs their fingerprint or password) and Screen Recording (add the app to the list: press +, choose `/Applications/CuaDriver.app`). Do not do this for them without their yes. `cua-driver permissions status` shows both.

## Use it
```bash
C=~/.local/bin/cua-driver
$C call list_apps
$C call launch_app '{"bundle_id":"com.apple.calculator"}'     # starts it behind your work, not in front
$C call list_windows '{"pid":123}'
$C call get_window_state '{"pid":123,"window_id":8717}' --screenshot-out-file /abs/shot.png
$C call run_script '{"script":"const app = await cua.getApp(\"Calculator\"); await app.click({role:\"button\",name:\"7\"}); return (await app.query({role:\"statictext\"})).map(r=>r.value);"}'
```
- Use `run_script` or `run_steps` for more than one action. Element tokens belong to one session and each separate `cua-driver call` is a new one, so a token from one call is stale in the next.
- `describe <tool>` shows a schema; `list-tools` lists every tool.
- Check the frontmost app before and after (`osascript -e 'tell application "System Events" to get name of first application process whose frontmost is true'`): it should not change.

## Rules
It can read the whole screen and press anything. No secrets in typed text, no money or deletion steps without the owner's yes, quit what you open. For websites use `browse`.
